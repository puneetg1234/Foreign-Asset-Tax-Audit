# Per-year audit checklist

Run this for every AY from the first year with any US holding up to AY 2026-27. `build_audit.py` does the arithmetic; these are the checks around it. Record each item's result in the year matrix (ok / gap / n.a. / unknown) with its evidence: document, page and figure.

## A. Return basics
1. A return exists for the AY (acknowledgement): original, revised or updated, and its filing date. A filing date on or after 16-Aug-2026 matters for FAST-DS ground (b).
2. Form: ITR-2 (or ITR-3). Filing ITR-1 or ITR-4 while holding foreign assets or income is a gap in itself.
3. Residential status: ROR? Schedule FA and BMA s.43 apply only to ROR years.

## B. Schedule FA (AY 2012-13 onward, ROR years)
1. **Period:** read the heading (calendar year ending 31 December, previous year, or accounting period) and compare the holdings for that period.
2. **Completeness:** every asset held at any time in the period appears: the brokerage (custodial) account; each holding of employer shares (vested RSU, ESPP and DRIP lots); cash or money-market balances; any foreign bank account; accounts with signing authority.
3. **Table:** the right table for that year's form (for example A2 custodial account, A3 equity interest). A wrong table is misreporting, low severity.
4. **Values:** initial value (cost), peak value in the period, closing value, gross income credited and gross sale proceeds, converted at the rate the instructions prescribe. They should be plausible against the broker statements.
5. **Income link:** the income columns say where the income was offered (schedule and amount), and that matches Schedule OS/CG.
6. **Short holdings:** lots bought and sold within the period (sell-to-cover) were still held at some time in it.

## C. Salary perquisites (RSU/ESPP)
1. From FY 2009-10, every vest and ESPP purchase in the FY is in Form 12BA. Compare shares × FMV − amount paid with the 12BA total, allowing for FX conventions.
2. FY 2007-08 and FY 2008-09 are FBT years: note it; no 12BA perquisite is expected.
3. Shares from an untaxed vest (a resident year from FY 2009-10) were funded by income never offered to tax. They're Category A candidates unless the perquisite is regularised first.

## D. Dividends and interest
1. Gross US dividends for the FY, at Rule 115 rates, are in Schedule OS (and in FSI from its first year). Cross-check the broker history and Form 1042-S.
2. Money-market or cash-sweep interest, likewise.
3. Reinvested dividends: note the lot each one bought and whether the dividend was offered to tax.

## E. Capital gains
1. Every sale in the FY (sell-to-cover, voluntary, ESPP) is in Schedule CG (and FSI).
2. Cost: perquisite FMV (s.49(2AA)); FBT-era cost under the rules then in force **(verify)**; price paid for bought lots.
3. Term: long-term after 36 months for sales up to FY 2015-16, after 24 months from FY 2016-17.
4. Rate: STCG at slab; LTCG at 20% with indexation for transfers before 23-Jul-2024, 12.5% without indexation on or after.
5. Losses set off or carried forward correctly (informational).

## F. Foreign tax credit and Form 67
1. The Schedule TR claim is no more than the US tax withheld at the treaty rate, and no more than the Indian tax on that income.
2. Form 67 was filed for AY 2017-18 onward. If the user uploaded it, `build_audit.py` checks it from `form67.csv`:
   - relief claimed in Form 67 = the Schedule TR claim;
   - foreign tax in Form 67 ≤ US tax withheld per the broker records and 1042-S;
   - filed in time: from 1-Apr-2022, by the end of the AY when the return was filed in time; before that, by the return's due date (verify each in Phase 0).
3. Form 67's country, income type and amounts match Schedule FSI.
4. Tax was withheld but no FTC was claimed: missed relief (informational; recoverable only through a revised return for AY 2026-27).
5. FTC claimed on income that isn't in the return, or Form 67 filed with no relief in the return: misreporting.

## G. Other schedules
1. Schedule AL, where that year's return required it: foreign assets included at cost.
2. No foreign item is mislabelled as exempt income.

## H. AIS and Foreign Assets Information
1. Every account in the FAI report is in the records and in Schedule FA for the matching years.
2. `ais_reconciliation.csv`: FAI dividends, interest, gross proceeds and balances per calendar year vs the records. "AIS higher" means something may be missing from the records (another account, a missed payment or holding): resolve it before relying on the audit. "AIS lower" is common because FAI is incomplete.
3. AIS/26AS foreign remittances and TCS on LRS per FY: each one either matches a BUY lot or has a non-investment purpose noted (gift, education, travel).
4. Anything else AIS shows that the returns don't (salary TDS, interest, dividends): note it, and check whether it changes a finding.

## I. Gap types
| Gap type | Meaning | Typical remedy |
|---|---|---|
| FA-omission | Held, not in Schedule FA | FAST-DS Category B (A if the asset holds undisclosed money); AY 2026-27: revised return |
| Income-omission | Dividend, interest or gain not offered | ITR-U (AY 2022-23 to 2025-26) or revised return (AY 2026-27) where allowed and cheaper; otherwise FAST-DS Category A; for old years, check whether anything is still exposed |
| Perquisite-gap | Vest or ESPP benefit not taxed | Indian salary, not foreign income: regularise via ITR-U or revised return if the year is open; otherwise the shares go in FAST-DS Category A (CA to confirm) |
| Misreporting | Wrong values, table, period, term or rate | Usually informational; correct it going forward; revise if AY 2026-27 |
| Missed-relief | FTC not claimed, losses not carried forward | Informational unless AY 2026-27 |
| Data-check | AIS/FAI shows more than the records, or a remittance has no matching purchase | Find the missing documents or explain the difference before relying on the audit |
| Informational | No tax or disclosure effect | Note only |
