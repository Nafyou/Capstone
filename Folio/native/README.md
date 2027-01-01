# Can three calculators spot a lost page?

Folio's [browser calculator](../dist/tax.js) holds final review while a prior year is missing. The [synthetic example](../RULES.md) becomes $14,400 if 2023 is confirmed zero and $21,000 if it is confirmed at $180,000. No annual amount is inferred from a missing document.

## Reproduce

From this directory, run `sh verify.sh`. Tested on Linux with Node 24.24, Rust 1.85.1 (`rustc`, no crates), [Blood](https://blood-lang.org/) 0.0.30, Clang 19 and wasm-ld 19 on PATH. Build products go to a temporary directory. First-time Blood builds may take a few minutes. No tax files or network services are involved.

- **JavaScript** parses dollar amounts and uses BigInt to defer rounding.
- **Rust** represents fractional cents as pairs of 128-bit integers. It averages prior expenses, halves that fraction, subtracts with a floor at zero and applies the rate.
- **Blood** uses a quotient and remainder to split the baseline, then counts 300 ticks per cent. The WebAssembly module has no imports. Its annual inputs are bounded, so 64-bit operations suffice.
- **Node** compares the production UI calculator's arithmetic to both test implementations on the same synthetic inputs. A mismatch prints the four values in cents and fails the run. Only Blood runs alongside JavaScript in the browser; Rust is an offline reference.

The two native interfaces take four integer amounts in cents (2022, 2023, 2024, 2025). The inclusive range is 0 to 99,999,999,999 each. The input sentinel −1 means missing. Every other out-of-range amount is invalid. Outputs are rate in percent and line 24 in cents; both are −1 when missing and −2 when invalid. Invalid takes precedence. Rounding is to the nearest cent, half up, once at the end.

## Browser cross-check

[check.js](../dist/check.js) embeds the import-free Blood module. No plugin, server or compiler is needed by a reviewer. Content Security Policy must permit WebAssembly compilation (e.g. `script-src 'self' 'wasm-unsafe-eval'`); do not enable unrestricted `unsafe-eval`. `FolioCheck.agrees(input, result)` returns true when the status, rate and line 24 match, false on mismatch, and null if the module is unavailable. Agreement on missing or invalid is **not** clearance: review also requires a ready calculation and the UI's evidence checks.

Running `sh verify.sh` checks the embedded copy against a fresh build, exercises the actual browser wrapper on every tuple, and simulates changed amounts, a changed rate, invalid text and unavailable WebAssembly. To refresh the shipped module intentionally after a source or toolchain change, run `sh verify.sh --write`, then inspect the diff. A compiler change can affect binary identity without changing results.

## Test report

[Recorded run](results.json): **33,087 distinct tuples, zero disagreements** on status, rate and line 24. There were 18,911 complete inputs, 3,440 incomplete inputs and 10,736 invalid inputs. The suite combines a Cartesian boundary grid, fixed examples, small-cent sweeps, and seeded larger amounts. This is a reproducible stress test, not a representative sample of filings.

| Deliberate error | Incorrect outcomes on this suite |
|---|---:|
| Treat any missing entry as zero | 3,440 calculations incorrectly released |
| Always apply the 14% branch to a confirmed prior zero | 3,912 different amounts |
| Round the baseline to cents before subtraction | 258 different amounts |
| Truncate fractional cents instead of rounding | 5,891 different amounts |

These are isolated negative controls. Counts overlap. Agreement cannot validate a shared legal assumption, establish eligibility, prove a document is authentic, assess OCR or evaluate a competing product. See [scope and sources](../RULES.md) and [IRS Form 6765](https://www.irs.gov/pub/irs-pdf/f6765.pdf), Section B.
