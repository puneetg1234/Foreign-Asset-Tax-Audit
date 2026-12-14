# Exposure, remedies and costs

## 1. Is the gap still exposed?
| Gap | Under the Income-tax Act | Under the Black Money Act (BMA) |
|---|---|---|
| Income not offered (dividends, interest, gains, perquisites) | Reassessment only within the s.149 time limits that apply to that AY. From 1-Sep-2024: 3 years 3 months, or 5 years 3 months if escaped income ≥ ₹50 lakh; older AYs follow transitional rules **(verify)** | Undisclosed **foreign** income is charged from AY 2016-17 (BMA s.3). A CA must confirm the time limits for BMA notices |
| Asset funded by undisclosed income (untaxed vest, DRIP from unreported dividends) | — | **Undisclosed asset**: charged in the year it comes to the AO's notice, at its value then. Effectively no time bar |
| Schedule FA omission (asset from taxed income) | No tax effect; a defect in the return | s.43 penalty of ₹10 lakh for the year's return from AY 2016-17 (AY 2015-16 debated). None if that year's carve-out applies: ₹5 lakh, bank accounts only, before 1-Oct-2024; ₹20 lakh, non-immovable assets, after. Prosecution under ss.49–50 |

A gap that is time-barred under the Income-tax Act and outside the BMA may need no action. Say so, with the reasoning, and let the CA confirm.

## 2. Remedies
| Remedy | Covers | Cost | Limits |
|---|---|---|---|
| FAST-DS Category B | Assets from taxed income (or acquired while NR/RNOR) missing from Schedule FA, in any year | ₹1 lakh once, for all assets and years | Aggregate ≤ ₹5 crore, counting lots sold before 31-3-2026 at the higher of cost and sale price; Form 1 by 31-Dec-2026 |
| FAST-DS Category A | Undisclosed foreign income, and assets holding any undisclosed money | 60% of income and asset values; no FTC; USD at ₹94.6543 | Aggregate ≤ ₹1 crore |
| Revised return, AY 2026-27 | Any omission in FY 2025-26 | Tax at normal rates with FTC (Form 67) + interest (+ fee after 31-Dec-2026, verify) | By 31-Mar-2027. FAQ Q68: sufficient BMA compliance for that year |
| ITR-U (s.139(8A)) | Income omissions in AY 2022-23 to 2025-26 | Tax + interest + additional tax (25/50/60/70% of tax + interest); FTC with Form 67 | Can't reduce tax or increase a refund. Barred in listed cases (verify the current list), e.g. search or survey; assessment or reassessment pending or completed for that AY; prosecution started; or **information received under a tax treaty (s.90/90A) that has been communicated to the taxpayer**. Check whether AIS Foreign Assets Information or a FAST-DS email counts as such a communication. No BMA immunity for the Schedule FA lapse |
| No action | Time-barred and outside the BMA, or covered by a carve-out | — | State the residual risk in the report |

## 3. Decision rules for this profile
1. **Category B covers every omitted asset for one ₹1 lakh fee.** Once you're declaring one asset, declare them all (no extra fee) while the ₹5 crore cap holds.
2. **Income first, then assets.** For unreported dividends or gains in AY 2022-23 to 2025-26, ITR-U with FTC is usually cheaper than 60%. Once that income is offered to tax, shares bought with it (DRIP) can move from Category A to B. File and pay the ITR-U before Form 1.
3. **AY 2026-27 gaps:** prefer the revised return.
4. **Unreported income in AY 2021-22 and earlier:** FAST-DS Category A is the only remedy. Weigh 60% against the actual exposure (BMA from AY 2016-17; Income-tax Act time limits). Assets bought with that income are Category A whatever year the income belongs to.
5. **Untaxed vests** (perquisite never taxed, in a resident year from FY 2009-10): the shares are Category A at FMV. If the year is still open, regularising the perquisite first may move them to B. CA to confirm.
6. **FBT-era and pre-2007 allotments:** Category B is the likely reading (source explained; taxed through FBT, or exempt by law then). Record it as a judgement.
7. **The ₹5 crore cap:** Category B total = lots held on 31-3-2026 at max(cost, market) + lots sold before then (from omitted years) at max(cost, sale price), all in USD × 94.6543, less any Rule 3(3) reductions. If the total is near or over the cap, two questions with large consequences go to the CA: must sold lots be included, and does Rule 3(3) reduce lots whose sale proceeds went into Indian assets? Never drop assets quietly to get under the cap (Rule 4 Ill. 3).
8. **Overlap:** a gain on selling a Category A lot is inside that lot's Rule 3(2) value. `build_audit.py` reports the overlap; the CA decides whether to declare both.
9. Every route needs records to support it, and nothing paid under FAST-DS is refundable.

## 4. Cost formulas
- **Category A:** 0.60 × Σ(USD amount × 94.6543), per the FAQ Q55 reading. The alternative (income at Rule 115 rates) is lower for older years but conflicts with the FAQ: use it only with a CA's sign-off, and log it.
- **Category B:** ₹1,00,000 if any asset is declared.
- **ITR-U, per item:**
  - tax = amount × rate (slab rate with surcharge and cess, or the capital-gains rate);
  - FTC = min(foreign tax, tax), with Form 67;
  - interest ≈ 1% per month or part on (tax − FTC), from 1 April of the AY to filing (s.234B; s.234A/234C may add);
  - additional tax = rate band × (tax − FTC + interest).
- **Revised return (AY 2026-27):** tax − FTC + interest + any fee.

`scripts/remedy_compare.py` implements these. Check its assumptions against Phase 0.

## 5. Sequencing (deadline 31-Dec-2026)
1. Phase 0: confirm the deadline and parameters.
2. Where chosen, ITR-U or revised return for income: pay the tax, then file.
3. Form 1 with everything else (Categories A and B together).
4. Form 2 → pay by the due date → Form 3 → Form 4.
5. Every future return: Schedule FA, FSI, TR and Form 67.
