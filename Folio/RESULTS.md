# How many prior years does the first estimate need?

**Synthetic experiment, not client data.** Start with confirmed 2025 QREs of $240,000. Independently assign each of 2022, 2023 and 2024 one of $0, $120,000, $180,000 or $240,000. Count all 64 ordered triples equally. Each record means one confirmed annual amount, not necessarily one document. Each round means one request and reply, not elapsed time.

| Prior history | Cases | Request all three (records / rounds) | One at a time (records / rounds) | Conditional batch (records / rounds) |
|---|---:|---:|---:|---:|
| At least one confirmed zero | 37 | 111 / 37 | 67 / 67 | 37 / 37 |
| All positive | 27 | 81 / 27 | 81 / 81 | 81 / 27 |
| Total | 64 | 192 / 64 | 148 / 148 | 118 / 64 |

- Batch: obtain all three prior years at once.
- Sequential: request 2022 first, then 2023, then 2024, stopping at the first confirmed zero. This needs 44 fewer records (22.9%) but 84 **more** rounds. In 16 cases it takes one round, in 12 it takes two and in 36 it takes three.
- Conditional: ask once for a substantiated zero year if the respondent already knows one, otherwise all three. Idealized best case: 74 fewer records (38.5%) with no extra round. If the respondent does not know, default to the full batch. Investigating whether a year qualifies could itself take longer than supplying all three.

All first estimates agreed with the complete worksheet for these 64 inputs. This checks shortcut equivalence, not tax eligibility, OCR accuracy, actual zero prevalence or hours saved. The results apply **only** to the first estimate. Completing review in Folio still needs all years. Never treat an absent page or missing credit claim as evidence of zero expenses.

Reproduce: `node --test tests/preview.test.cjs`. See [the calculation and assumptions](RULES.md).
