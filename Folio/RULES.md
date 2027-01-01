# One line, two possible formulas

**2025 U.S. federal research credit · Form 6765, Section B, line 24.** This is an illustrative workpaper for expert review. It cannot establish eligibility, compute a refund, file a return or make an election.

## Before entering anything

Assume a single business with four full calendar tax years, an effective alternative simplified credit (ASC) election for 2025, no group, acquisitions, dispositions or predecessor complications, and no proration. If those assumptions fail, take the case outside this model.

A qualified reviewer must determine which costs are **qualified research expenses (QREs)** under [26 USC §41(b) and (d)](https://uscode.house.gov/us/usc/t26/s41/), substantiate the amounts, and reconcile prior years using a consistent definition. A photo, an expense labeled “R&D,” or a missing form proves none of that. Review payroll, project records, contracts and prior workpapers as applicable. Do not substitute a prior credit amount for prior expenses.

## Trace the two cases

| Line | 2023 expenses confirmed | 2023 genuinely zero |
|---|---:|---:|
| 20 · 2025 QREs from Section F, line 48 | $240,000 | $240,000 |
| 21 · 2022 + 2023 + 2024 | $120,000 + $180,000 + $240,000 | $120,000 + $0 + $240,000 |
| 22 · Half the three-year average | $540,000 ÷ 6 = $90,000 | Skip |
| 23 · Line 20 minus line 22, floored at zero | $150,000 | Skip |
| 24 · Applicable calculation | 14% × $150,000 = **$21,000** | 6% × $240,000 = **$14,400** |

These are two different sets of facts, not options the taxpayer can choose. The $6,600 difference is neither promised savings nor a finding about anyone’s return. A missing page does **not** establish a zero. Folio can preview line 24 from confirmed current expenses and one confirmed prior zero. It still holds the full worksheet until all four amounts are supplied. That extra gate is a product decision, not an IRS rule. A zero in 2025 alone does not trigger the 6% branch.

## Boundaries and sources

- [26 USC §41(c)(4)(A)–(C)](https://uscode.house.gov/us/usc/t26/s41/) gives the ASC formula, special rule and election. [26 CFR §1.41-9(c)](https://www.ecfr.gov/current/title-26/section-1.41-9) addresses consistency, short years and groups; the regulation retains earlier statutory numbering.
- [Form 6765, page 1](https://www.irs.gov/pub/irs-pdf/f6765.pdf) and [IRS instructions, Section B](https://www.irs.gov/instructions/i6765) explain the election and line flow. Stop at line 24. Do not infer the result on line 26, which also depends on line 19 and the §280C election, or any credit after further allocations and limitations. Recheck the applicable revision before using this example for another year.
- The engine accepts nonnegative USD up to $999,999,999.99 per year, with at most two decimal places. It computes in integer cents, retaining the exact fraction until final half-up display rounding to cents. A displayed intermediate rounded amount is never a calculation input. This is a workpaper convention, not a filing-rounding rule.
- The engine only validates numeric inputs. It cannot authenticate source pages or the reviewer. A ready calculation means the arithmetic can run, not that a preparer approved it.

Run `node --test tests/tax.test.cjs` from the project root. The tests include missing data, explicit zero, negative excess, bad inputs, rounding boundaries and a deterministic comparison over 10,000 combinations. They test the math, not the legal merits of a claim.
