# Did it read the right number?

A crop may show both $180,000 and $540,000. Only the first belongs to the year in question. A second trap: **2022** is a tax year in this exercise even though the printed **revision is 2020**.

![Illustrative Section B extract, tax year 2023](examples/2023.jpg)

## Run locally

From this directory on Linux: g++ with C++17, make, Python 3, Tesseract with English trained data on PATH. Tests additionally use Pillow and DejaVu Sans at the Debian fonts path in fixtures.py. Only use the trusted training JPEGs; never run the decoder on untrusted uploads or real returns.

```sh
make
./scan.sh examples/2023.jpg
./scan.sh examples/conflict.jpg  # expected exit 2; no amount
# Compare the printed year and amount yourself; confirmation takes integer cents:
./scan.sh examples/2023.jpg --confirm 2023 18000000
make check
```

Python supplies the **same in-memory bytes** to Tesseract twice (single block vs sparse text). The C++ gate reconstructs rows geometrically, requires a single labelled total in the expected form revision, checks the grouped currency format and minimum scores, and requires both amounts and years to match. The two boxes must overlap with intersection over union ≥ 0.75. OCR scores are heuristics, not probabilities. Both passes use one model; shared errors remain possible. The output is a **suggestion**, never a tax determination. Confirmation means only that two caller-supplied values matched; no credential check, authorization or signature. This local path is separate from the browser and relay.

The 2023 example returned line 28, 18000000 cents, box [1092,348,290,42] (x, y, width, height in pixels, origin top left). Boxes may vary across Tesseract versions.

## Scope and checks

These deliberately simplified synthetic training extracts require an explicit year and SYNTHETIC EXTRACT marker. No native IRS form layout support. The visible marker is a test constraint, not a privacy control. Section B reference rows: [December 2020](https://www.irs.gov/pub/irs-prior/f6765--2020.pdf) and [December 2023](https://www.irs.gov/pub/irs-prior/f6765--2023.pdf) use line 28; [December 2024](https://www.irs.gov/pub/irs-prior/f6765--2024.pdf) uses line 20. The exercise uses those layouts for 2022, 2023 and 2024–25 respectively. Real historical amounts require expert review and consistent definitions.

On Tesseract 5.5.0, **5/5** expected values including explicit zero reached review. **7/7** invalid crops were withheld: blank, conflicting totals, wrong line, two years, revision only, wrong form, and duplicate total. Matching confirmation succeeded; a mismatched zero failed. These are regression fixtures, not a camera or accuracy study. The final three checks inject changes to the amount, bounding box and score between passes.
