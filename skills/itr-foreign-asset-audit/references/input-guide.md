# Inputs: documents and data files

## 1. Documents to collect
The user may upload anything relevant; `documents.md` says how to recognise and use each type. The core set:

| Document | Years | Where to get it | Used for |
|---|---|---|---|
| Full ITR (PDF, JSON or XML) and acknowledgement (ITR-V) | Every AY filed | e-filing portal → View Filed Returns (recent years); the user's or CA's records (older years) | What was reported; filing date |
| Revised and updated returns | Any | Same | Latest position for the AY |
| Form 16 (Parts A and B) and **Form 12BA** | Every FY | Employer payroll or HR portal | Perquisites taxed (RSU/ESPP) |
| Vest/release confirmations | Every vest | Broker (Morgan Stanley / E*TRADE, Fidelity, Schwab, etc.) or the employer's stock-plan team | Lots: date, shares, FMV, sell-to-cover |
| ESPP purchase confirmations | Every purchase | Broker | Lots: date, shares, FMV, price paid |
| Transaction and dividend history | All years | Broker (online search often covers only 5–7 years; request older statements) | Dividends, withholding, reinvestment, sales |
| December or annual statements | Every calendar year | Broker | Year-end holdings; reconciliation |
| Holdings as at 31-Mar-2026 | Once | Broker | FAST-DS quantities |
| Form 1042-S | Every calendar year | Broker tax centre | Gross dividends and US tax withheld |
| Realised gain/loss reports | Years with sales | Broker | Lot matching, proceeds, cost |
| AIS, TIS, Form 26AS, AIS Foreign Assets Information | FY 2020-21+ (AIS), older (26AS), CY 2022+ (FAI) | Uploaded by the user (downloads are password-protected: the user unlocks them), or read on the portal after the user signs in | Cross-check what the department holds |
| Form 67 (printout, PDF or JSON) and its acknowledgement | Every AY with a foreign tax credit claim (required from AY 2017-18) | Uploaded by the user, or e-filing portal → View Filed Forms | FTC claims, timing, foreign tax vs withholding |
| Intimations u/s 143(1), notices, department emails | Any | User | Processed figures, FTC allowed, ITR-U bars |
| Anything else foreign | Any | User | Bank accounts, LRS investments, gifts, inheritances, joint holdings |

Keep originals untouched in `01_inputs/`. Password-protected PDFs: the user opens them, or saves unlocked copies.

## 2. Reading the documents
- **JSON/XML files** (returns, AIS, Form 67): `python scripts/itr_extract.py <file> --out 02_data/staging/<UNIT>/raw/` writes every value with its path, plus a summary of the foreign-related parts. Key names change between years and forms, so read the summary and map the fields yourself.
- **PDF returns and statements:** use the Read tool, page by page (it renders text and images). Scanned pages: read them visually and label the figures "transcribed".
- Every figure you type into a CSV gets a `source` (document and page).

## 3. Data files (`02_data/`, headers in `templates/`)
Write them in `02_data/staging/<UNIT>/` (your own rows in `staging/MAIN/`). Then build `02_data/` with `python scripts/merge_staging.py --staging 02_data/staging --out 02_data`, which also lists any figure two sources disagree on (`references/orchestration.md` §4).

Dates are YYYY-MM-DD; amounts are plain numbers (no currency signs or commas). Leave a field blank when unknown, not zero.

| File | Columns | Notes |
|---|---|---|
| `residency.csv` | fy, status, source | status: ROR, RNOR or NR. Missing years fall back to the ITR's status, then to ROR (flagged) |
| `acquisitions.csv` | lot_id, acq_date, type, shares, fmv_usd, price_paid_usd, cost_usd_override, cost_inr_override, source | type: RSU, ESPP, ESOP, DRIP or BUY. shares = gross shares acquired (before sell-to-cover). fmv_usd = FMV per share on the vest/purchase date. price_paid_usd = price paid per share (0 for RSU). Overrides: cost per share in USD, or total INR cost from Form 12BA |
| `sales.csv` | sale_id, sale_date, lot_id, shares, proceeds_usd, fees_usd, sale_type, source | proceeds_usd = gross proceeds of this sale. Blank lot_id → FIFO. sale_type: sell_to_cover, voluntary, other |
| `dividends.csv` | pay_date, gross_usd, tax_withheld_usd, reinvest_lot_id, source | reinvest_lot_id = the DRIP lot this dividend bought (blank if paid in cash) |
| `interest.csv` | date, gross_usd, tax_withheld_usd, source | Cash or money-market sweep interest |
| `perquisites.csv` | fy, esop_perq_inr, source | Form 12BA total for ESOP/RSU/ESPP for the FY. Leave a year out entirely if you don't have its 12BA |
| `fx_rates.csv` | date, usd_inr, basis, source | One row per date. The script uses the nearest earlier date within 40 days. basis: SBI_TT_BUY, RBI_REF, or ESTIMATE |
| `prices_cy.csv` | cy, closing_price_usd, peak_price_usd, source | Optional: enables Schedule FA value checks and the ₹20 lakh carve-out test |
| `itr_reported.csv` | ay, filed_on, return_type, form, residential_status, schedule_fa_filled, fa_period, fa_reported_closing_inr, fa_reported_peak_inr, os_foreign_dividend_inr, os_foreign_interest_inr, cg_foreign_stcg_inr, cg_foreign_ltcg_inr, fsi_total_inr, tr_ftc_claimed_inr, form67_filed, notes | One row per AY. schedule_fa_filled: Y (broker account and shares reported), PARTIAL, N or NA. fa_period: CY, FY or AP, as stated in that year's heading (blank = CY). Amounts: what the return shows; blank = not shown. return_type: original, revised, updated, none |
| `itr_fa_entries.csv` | ay, table, description, country, acq_date, initial_value_inr, peak_value_inr, closing_value_inr, gross_income_inr, gross_proceeds_inr | Optional detail of each Schedule FA entry |
| `form67.csv` | ay, filed_on, ack_no, country, foreign_income_inr, foreign_tax_inr, relief_claimed_inr, source | One row per country line of each Form 67. A row for an AY counts as "Form 67 filed" (it overrides form67_filed in itr_reported.csv). The earliest filed_on is used for the timing check |
| `ais_foreign.csv` | source, period_type, period, info_type, institution, account_last4, amount, currency, source_doc | source: FAI, AIS, TIS or 26AS. FAI rows: period_type CY, period e.g. 2023, info_type dividend / interest / gross_proceeds / balance, currency as reported (USD or INR). AIS/26AS rows: period_type FY, period e.g. 2023-24, info_type foreign_remittance or tcs_lrs, currency INR. Only the last 4 digits of any account number |
| `inventory.csv` (in `01_inputs/`) | file, doc_type, period, protected, extracted, notes | Every uploaded file, for the coverage table |

## 4. Tips for this profile
- **One lot per vest or purchase.** If the broker shows a vest net of shares withheld for tax, record the gross shares as the acquisition and the withheld or sold shares as a `sell_to_cover` sale on the same day.
- **Old years.** If transaction history is gone, rebuild the lots from vest confirmations or Form 12BA (shares × FMV) and the December statements, and mark them `ESTIMATE` in the source.
- **DRIP.** Each reinvestment is its own lot (type DRIP), linked from `dividends.csv` through reinvest_lot_id.
- **Stock splits.** Restate earlier lots in post-split shares and per-share prices, and note the split in the source.
- **Reconciliation.** Sum of lots − sales at each 31 December must equal the December statement's holding. Fix the data before auditing.
