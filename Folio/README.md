# Folio

**One more document. Then you can get back to your day.**

Folio shows a client what’s already on file and what’s still needed. A specialist can check the evidence and calculation separately. A missing page must not be mistaken for a zero. In this practice case, confirmed expenses of $180,000 versus $0 change the estimate by $6,600.

[**Open a reviewed sample PDF →**](relay/Folio-sample.pdf)

## Try it

**Use synthetic records only.** From the project folder, run the following and open [localhost](http://127.0.0.1:8765/). No account or build step. Serving just the demo folder lets the scanner load its files. On a source-only checkout, run `bash vendor.sh` on Linux before the first scan; it restores the [pinned OCR assets](OCR.md).

```sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory dist
```

1. In the client view, find the one missing 2023 document. Try the sample instead of searching for your own records.
2. Open the specialist view. Check the **$180,000** sample against its source, mark the case reviewed and save the practice workpaper.
3. Change the evidence to the confirmed **$0** sample. The amount changes and the app clears the previous review. Saved files won’t update.
4. Try **Quick estimate**. One confirmed prior zero settles the formula, even if the other two years are missing. You can preview the number but can’t mark it reviewed.

| 2023 evidence | What the reviewer can show | 2025 Form 6765, line 24 |
|---|---|---:|
| Missing | Neither calculation is supported yet | — |
| $180,000 | 14% × [$240,000 − ($120,000 + $180,000 + $240,000) ÷ 6] | $21,000 |
| Confirmed $0 | 6% × $240,000 | $14,400 |

These are **different facts**, not two options a taxpayer can pick between. The difference is not a refund, savings estimate or finding about any vendor.

## Where the photos go

The browser demo simulates a text exchange. Pick a sample image, then check any suggested amount against the photo or enter it yourself. The photo stays on the device and is included in the saved HTML workpaper. Treat the download as a copy of the evidence.

The separate [relay](relay/) prototype takes a different route: text **START**, sign in separately, add sample photos in the portal and retrieve the reviewed PDF there. Do not text documents. There is no live number in this demo.

## Look under the hood

- [Tax rules](RULES.md) · 2025 U.S. alternative simplified credit, lines 20–24 only. An expert has already determined which expenses qualify. No tax advice or filing.
- [Review experiment](FIELD.md) · how to test this against a careful human with a spreadsheet.
- [Browser OCR](OCR.md) and [local image reader](vision/) · propose a value from a synthetic extract. Neither signs off.
- [TypeScript citation gate](adapter/) · checks proposed model output against a pinned page, version, complete row and recomputed amount. Uses fixtures, not a live model.
- [Independent checks](native/) · Blood WebAssembly cross-checks the calculation live; Rust supplies an offline reference. All three implementations agreed on 33,087 synthetic inputs.

Run `node --test tests/*.test.cjs` for the [rule checks and preview experiment](RESULTS.md). The browser runs without the relay, command-line reader or native tools. Reproduce the bundled OCR run with `node tests/ocr-smoke.cjs` after restoring assets.
