# Reading a sample without uploading it to an OCR service

Use synthetic fixtures only. The in-browser suggestion engine runs on the device. It is deliberately **not** a general tax-return extractor. The optional relay has separate transport and retention boundaries. No tax documents by ordinary text message.

## Rebuild and check

From this directory on Linux (Bash, curl, tar, GNU coreutils, Node.js 20+):

```sh
bash vendor.sh                       # when dist/vendor is absent
(cd dist/vendor && sha256sum -c ../../vendor.sha256)
node --test tests/*.test.cjs
node tests/ocr-smoke.cjs             # needs vision/examples and dist/sample.jpg
```

Only the rebuild needs internet access. The script downloads fixed releases from npm and GitHub, verifies both tarballs before extracting selected files, and checks every output against vendor.sha256 before copying it into dist/vendor. Browser runtime: [Tesseract.js 6.0.1](https://github.com/naptha/tesseract.js/tree/v6.0.1), [Tesseract.js Core 6.0.0](https://github.com/naptha/tesseract.js-core) (portable LSTM WebAssembly), and [English tessdata_fast 4.1.0](https://github.com/tesseract-ocr/tessdata_fast/tree/4.1.0), Apache-2.0. Licenses and notices accompany the files. No npm lifecycle scripts are run.

Serve the assets from the same origin as the page, including the binary eng.traineddata, with worker scripts and WebAssembly enabled. Opening the HTML directly from disk can disable workers. A missing asset, timeout or unsupported browser leaves manual entry available. The recognizer starts on demand with caching disabled, makes no third-party API requests and terminates after each attempt. This does not erase a user's original photos, a screenshot or copies held elsewhere by the application or OS.

## Decision rule

Read only the labeled Form 6765 **synthetic extract**. Match the selected tax year, not the revision date. Require one matching Section B header and exactly one total row (fixture line 28 for 2022–23, 20 for 2024–25), with a grouped amount and two decimal places. Reject ambiguous or missing rows. Require word confidence ≥75 on these lines and ≥90 on the year and amount. These thresholds are screening heuristics, not calibrated probabilities. A high-confidence digit can still be wrong. A suggestion never confirms a year, qualifies an expense or approves a workpaper.

The smoke test runs the bundled model and WebAssembly core against four generated JPEGs, a missing amount, a duplicate target row, and the UI's sample (a copy of 2023). These are fixtures, not seven independent observations. This test does not measure accuracy on photographs of IRS forms, test browser canvas conversion or exercise the SMS relay.

If the example images were omitted from a source-only checkout, install Pillow and DejaVu Sans (Linux), then run `(cd vision && python3 fixtures.py)` and `cp vision/examples/2023.jpg dist/sample.jpg`. Rendering differences across font and imaging versions may affect the recognition results.
