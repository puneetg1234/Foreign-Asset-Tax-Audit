# Year-by-year rules for this profile (FY 2007-08 → FY 2025-26)

Profile: resident employee in India; RSUs/ESPP of a US-listed employer at a US broker; US dividends; ITR-2 each year.

Re-confirm every row in Phase 0 against the official text for that year (Finance Acts, ITR forms and instructions). Rows marked **verify** come from secondary knowledge and are the first things to check. Record what you confirmed in `00_rules/rules_snapshot.md`.

## 1. Timeline
| From | Change | What it means for the audit |
|---|---|---|
| Before FY 2007-08 | ESOP/ESPP benefits under schemes that met the government guidelines generally weren't taxed as a perquisite on allotment; the gain was taxed on sale **(verify for the employer's plan)** | Shares from these allotments have an explained source, but no income was "offered to tax" for them. Category B is the likely fit; record it as a CA judgement |
| FY 2007-08 and FY 2008-09 (AY 2008-09, 2009-10) | **Fringe Benefit Tax** on shares allotted under ESOP/ESPP/RSU plans, payable by the employer; not a perquisite in the employee's hands **(verify, including any FBT recovered from the employee and the cost for capital gains)** | These vests and purchases won't be in Form 12BA. The source is explained (an employer grant subjected to FBT), so Category B is the likely fit; record it as a CA judgement |
| FY 2009-10 (AY 2010-11) | FBT abolished. ESOP/RSU/ESPP benefit taxed as a **perquisite** under s.17(2)(vi): FMV on the vest/allotment date minus the amount paid; employer TDS; shown in Form 12BA | Every vest and every ESPP purchase must appear in Form 12BA. Cost for capital gains = that FMV (s.49(2AA)) |
| Always | Foreign dividends taxable at slab rates. The US withholds 25% under the India–US DTAA (Article 10) with a W-8BEN, else 30% | Check Schedule OS every year. Foreign tax credit (FTC) is capped at the lower of the foreign tax (at the treaty rate) and the Indian tax on that income |
| AY 2012-13 (FY 2011-12) | **Schedule FA** for residents (ROR). A resident with foreign assets must file a return even below the taxable limit. ITR-1 and ITR-4 can't be used with foreign assets or income **(verify the form wording)** | From here, every foreign holding must appear in Schedule FA. For earlier years, only income reporting can be audited |
| AY 2012-13 onward | Schedule FSI (foreign-source income) and Schedule TR (tax relief) in ITR-2 **(verify the first year)** | FTC claims and foreign income by country |
| 1-Jul-2015 | **Black Money Act** (BMA) in force: tax on undisclosed foreign income and assets from AY 2016-17; s.43 penalty of ₹10 lakh on a resident (other than RNOR) who leaves foreign assets or income out of the return; prosecution under s.50 | Schedule FA omissions from AY 2016-17 are exposed. AY 2015-16 returns (filed after 1-Jul-2015) are debated; flag them. Earlier years carry no BMA penalty for omissions, but undisclosed assets are taxed whenever found |
| FY 2016-17 (AY 2017-18) | Unlisted shares, which include foreign shares, become long-term after **24 months** (36 months before) | Check the term of every sale by its date |
| 1-Apr-2017 (AY 2017-18) | Rule 128: **Form 67** needed to claim foreign tax credit | FTC claimed without Form 67 can be denied (often litigated) |
| About AY 2020-21 / 2021-22 | Schedule FA rebuilt into CRS-style tables (A1 depository accounts, A2 custodial accounts, A3 equity and debt interest, A4 cash-value insurance, then B–G); reporting period stated as the **calendar year ending 31 December** **(verify the first year from the form headings)** | Use the period stated in that year's Schedule FA heading. For US accounts, the earlier "accounting period" was already the calendar year |
| FY 2020-21 | Annual Information Statement (AIS) introduced | Use AIS from FY 2020-21; Form 26AS before that |
| 1-Apr-2022 | Updated return (ITR-U) under s.139(8A), with additional tax under s.140B | — |
| 1-Apr-2022 | Rule 128(9): Form 67 may be filed until the end of the AY (if the return was filed in time under s.139(1)/(4)), and with an updated return up to the date of filing it. Before: by the due date of the return; tribunals often treated late filing as a curable lapse **(verify the notification and effective date)** | Timing check in `build_audit.py`: end of AY from AY 2022-23, the return's filing date as a proxy before that |
| 23-Jul-2024 | LTCG on foreign (unlisted) shares taxed at 12.5% without indexation; before, 20% with indexation | The rate depends on the sale date |
| 1-Sep-2024 | Reassessment time limits: 3 years 3 months from the end of the AY; 5 years 3 months if escaped income ≥ ₹50 lakh **(verify, including transitional rules for older AYs)** | Income gaps in older years may be time-barred under the Income-tax Act. That doesn't help with undisclosed assets under the BMA |
| 1-Oct-2024 | BMA s.42/43 carve-out: no penalty where the aggregate value of foreign assets other than immovable property is ≤ ₹20 lakh. Before this: only bank accounts with an aggregate balance ≤ ₹5 lakh. Finance Act 2026 extended the carve-out to prosecution (ss.49–50) from 1-Oct-2024 **(verify the enacted text)** | Use the threshold that applies to the year. Shareholdings got no carve-out before 1-Oct-2024 |
| 1-Apr-2025 | ITR-U window extended to 48 months; additional tax 25% (within 12 months of the end of the AY), 50% (24), 60% (36), 70% (48) of tax + interest | Open in Dec-2026: AY 2022-23 (until 31-Mar-2027) to AY 2025-26 |
| FY 2025-26 (AY 2026-27) | Last year under the Income-tax Act 1961. Revised return allowed until 31-Mar-2027, with a fee after 31-Dec-2026 **(verify)** | The FAQ Q68 route for gaps confined to this year |
| 1-Apr-2026 | Income-tax Act 2025 in force (tax year 2026-27 onward) | Future returns; schedule names may change |
| 16-Aug-2026 → 31-Dec-2026 | FAST-DS window | A return filed on or after 16-Aug-2026 isn't a FAST-DS ground for that year |

## 2. Residency (s.6)
- Only a resident and ordinarily resident (ROR) fills Schedule FA; RNOR and NR don't. BMA s.43 applies to a resident other than not ordinarily resident.
- Read the status from each ITR. If any year isn't ROR, work it out from days in India under s.6 (including the 2020 changes) and recheck that year's rules.
- Assets acquired while NR or RNOR had to be reported from the first ROR year (FAST-DS Q63).

## 3. Exchange rates
| Purpose | Rate |
|---|---|
| Dividends in the return | Rule 115: SBI TT buying rate on the last day of the month before the month the dividend is declared, distributed or paid |
| Capital gains in the return | Rule 115: SBI TT buying rate on the last day of the month before the month of transfer (for sale proceeds) |
| Other-sources interest | Rule 115: SBI TT buying rate on the last day of the previous year **(verify)** |
| RSU/ESPP perquisite | As in the employer's Form 12BA (usually the rate on the vest or purchase date) |
| Schedule FA values | Per that year's ITR instructions (SBI TT buying rate on the relevant date) |
| FAST-DS (assets and income) | ₹94.6543 per USD (FAQ Q55) |

`scripts/sbi_tt_rate.py` reads a public dataset of SBI rates that doesn't reach back to 2007. For older years, record the source you used (SBI archive, a CA's rate table, or the RBI reference rate as a labelled proxy).

## 4. RSU and ESPP specifics
- Perquisite = FMV on the vest date (RSU) or purchase date (ESPP) minus the amount paid. Count gross vested shares, including any sold or withheld for tax.
- **Sell-to-cover** creates a sale on the vest date, with a tiny gain or loss. Those shares were still held during that calendar year, so they belong in that year's Schedule FA.
- ESPP purchases are funded from salary already taxed; the discount is the perquisite.
- **Dividend reinvestment (DRIP)** creates new lots funded by dividends. Whether those dividends were taxed decides the lot's FAST-DS category.
- Unvested RSUs aren't yet acquired. They're generally not reported in Schedule FA and not declared under FAST-DS (check for newer guidance in Phase 0).
- Brokerage cash and money-market sweep balances are part of the foreign custodial account.
