# Folio relay · local rehearsal only

**Text a keyword, never a tax record.** SMS can give someone directions to the front door. It cannot prove who they are. In this rehearsal, a client adds four invented photos behind a separate sign-in, a reviewer checks the numbers, and the client gets a [five-page PDF](Folio-sample.pdf) in the same portal. Its first page links to each piece of evidence. There is no registered number and no real preparer on the other end.

**Use only the supplied synthetic images.** This is a single-case local development server, not an internet service. It does not verify credentials as a tax professional, decide eligibility, prepare a complete return or file anything. See [scope and rules](../RULES.md).

## Try it in two browsers

From this directory, with Python 3.12 and the sibling `dist` and `vision/examples` directories present:

```sh
python3 -m venv /tmp/folio-demo-venv
. /tmp/folio-demo-venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v test_relay
# Optional: regenerate the included sample, using HTTP requests in memory.
python example.py
# An isolated local shell only. Do not reuse or save these demo passwords.
unset TWILIO_AUTH_TOKEN FOLIO_ORIGIN
export FOLIO_CLIENT="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export FOLIO_REVIEWER="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
printf 'client: %s\nreviewer: %s\n' "$FOLIO_CLIENT" "$FOLIO_REVIEWER"
python -m uvicorn relay:create --factory --host 127.0.0.1 --port 8000 --workers 1 --no-access-log --no-proxy-headers
```

1. At `http://127.0.0.1:8000/`, sign in as **client**. Select each year and upload its matching JPG from [examples](../vision/examples/). Wait for the thumbnail before adding the next.
2. Open that same address in a **separate browser profile** as **reviewer**. Choose **Review four years**. Check each sample against its photo. The amounts are $120,000, $180,000, $240,000 and $240,000. The desktop and mobile layouts use the same desk. The browser's Blood/WASM cross-check must agree with the JavaScript calculation before the UI lets you mark the worksheet reviewed. Confirm, then choose **Return workpaper**.
3. Refresh the client page and select **Download workpaper**. For this example, line 24 is $21,000. Replace a photo and the old link stops working. An already-open reviewer tab cannot return a PDF for the changed case. Reload the desk and check the new set.
4. Choose **Clear all**, stop the server, close both browser profiles and unset the two environment variables. Delete any local download you don't want to keep.

The portal takes JPEG or PNG only, up to 6 MiB and 13 megapixels per image. It decodes, rotates, bounds the longest edge to 2,200 px, and writes a new metadata-free JPEG in memory. SHA-256 fingerprints refer to **those normalized bytes**, not the camera originals. The server discards case references after 15 minutes from first upload (checked on access and swept every 10 seconds), on clear or on shutdown. This is not secure erasure. Browser memory, opened tabs and downloaded copies can outlive the case.

## SMS adapter, disconnected by default

`POST /sms` is off (404) unless a token is configured. To exercise the complete callback locally without credentials or phone numbers, run `python -m unittest -v test_relay.Case.test_start_and_replay`. The fixture signs form fields with a random test key and submits them through the ASGI app. The app returns TwiML. There is no outbound Twilio API client.

Contract for the adapter, **not a deployment recipe**:

- The [official validator](https://www.twilio.com/docs/usage/webhooks/webhooks-security) checks `X-Twilio-Signature` against the fixed `FOLIO_ORIGIN` (HTTPS host, no slash) plus `/sms`, all [POST fields](https://www.twilio.com/docs/messaging/guides/webhook-request) and `TWILIO_AUTH_TOKEN`. It also requires the configured `TWILIO_ACCOUNT_SID`, one test sender `FOLIO_FROM` and one destination `FOLIO_TO` (E.164). It doesn't trust a forwarded host for the signature.
- START or FOLIO requests one generic sign-in URL, with no token, amounts, identity, record ID or case status. STOP suppresses responses until START or UNSTOP. HELP provides instructions. Provider-handled [Advanced Opt-Out](https://www.twilio.com/docs/messaging/tutorials/advanced-opt-out) events update suppression silently to avoid duplicate messages. If the provider handles START itself, use FOLIO after opt-in to request the link. Other text is ignored. An MMS may trigger a warning but the application never fetches media URLs. A provider or carrier could still retain the original.
- One in-memory MessageSid set suppresses retries (10,000 events, then 503). If the response is lost, a retry will be silent. Suppression and deduplication do not survive restarts. A real deployment needs durable consent, suppression, replay handling, delivery reconciliation and provider review before enabling a number.

## Evidence and limits

All 12 local tests passed with the pinned packages. They cover signed and tampered requests, replay, opt-out, disabled webhook, no network fetch for MMS, role and origin checks, renderer dependencies, malformed and oversized uploads, missing vs. zero, stale approvals, expiry, erasure and PDF retrieval. The included packet comes from four real HTTP route calls for the synthetic JPGs followed by a scripted reviewer submission and authenticated download, all in-process. No SMS, carrier delivery, TLS termination, professional sign-off, security audit or live tax records were tested.

The server trusts the reviewer role's submitted values and independently recomputes line 24. UI attestation is not a digital signature or server-enforced evidence of professional review. Before real data: independent identity proofing and MFA, tenant isolation, time-limited sessions, rate limits, hardened and isolated image parsing, end-to-end transport controls, managed encryption keys, durable authorized review records, logging redaction, retention/deletion tests, incident planning, vendor checks and professional legal/security review are necessary. Loopback HTTP Basic and in-memory demo state are not substitutes. Do not expose this server or use it for clients.
