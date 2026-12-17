# Fictional end-to-end example

Everything in `sample-data/` is made up: the employer, prices, FX rates, return figures, Form 67 and AIS data. It exercises the scripts on a resident who has held RSUs/ESPP since FY 2007-08. The docstring of `make_sample_data.py` lists what each item is meant to test: an FBT-era vest, an untaxed vest, a reinvested unreported dividend, 36- vs 24-month sales, a return filed after 16-Aug-2026, a 2026 vest, a late Form 67, and AIS/FAI items that don't match the records.

Run from the skill folder:
```
python examples/make_sample_data.py
python scripts/build_audit.py --data examples/sample-data --out examples/out/03_audit --avg-price 330
python scripts/remedy_compare.py --gaps examples/out/03_audit/income_gaps.csv --out examples/out/04_remedy --filing-date 2026-12-20
python scripts/quoted_share_fmv.py --high 335 --low 325 --groups examples/out/03_audit/fastds_groups_B.csv
python scripts/fastds_payable.py --cat-a 858940 --cat-b-value 3740738 --form1-date 2026-12-20
```

Expected highlights (23 gaps in `gaps.csv`):
- **Schedule FA gaps** in AY 2012-13 to 2015-16, 2020-21 to 2023-24, 2025-26 and 2026-27. The last goes to a revised return, because that return was filed after 16-Aug-2026.
- **Perquisite gap** for FY 2020-21. Its shares (L07) become Category A at 60%, the largest cost in the example.
- **DRIP lot L06** is Category A, and Rule 3(3) cuts the dividend that funded it to the withheld-tax portion.
- **Form 67:**
  - AY 2018-19 claimed FTC without Form 67;
  - the AY 2025-26 Form 67 was filed after the end of the AY.
- **AIS checks** (data-check gaps; details in `ais_reconciliation.csv`):
  - FAI shows a CY 2023 dividend the records don't have;
  - the FAI balance for CY 2024 is above the holdings' value;
  - AIS shows an FY 2023-24 remittance with no matching purchase.
  - CY 2022 matches the records.
- **FAST-DS estimate:** Category A ≈ ₹8.59 lakh and Category B ≈ ₹37.41 lakh, so payable ≈ ₹6.15 lakh at a USD 330 average price.
- **Remedy comparison:**
  - ITR-U beats Category A for the AY 2023-24 dividend, thanks to foreign tax credit;
  - FAST-DS beats ITR-U for the AY 2022-23 short-term gain (70% additional tax, no credit).

## Fan-out: staging and merge
`--staging` also splits the dataset into the per-unit folders that parallel extraction units would write (`examples/out/staging/X-BROKER`, `X-DEPT`, `X-FX`, `X-ITR-1`, `X-ITR-2`). It includes one exact duplicate and one deliberate conflict:
```
python examples/make_sample_data.py --staging
python scripts/merge_staging.py --staging examples/out/staging --out examples/out/02_data
diff -r --strip-trailing-cr -x merge_conflicts.csv examples/sample-data examples/out/02_data
python scripts/build_audit.py --data examples/out/02_data --out examples/out/03_audit_merged --avg-price 330
```
Expected:
- **The merge exits with status 2.** The residency duplicate for FY 2015-16 is dropped. `merge_conflicts.csv` lists exactly one conflict: Form 12BA for FY 2013-14, ₹1,50,275 from X-ITR-1 (kept) vs ₹1,62,775 from X-ITR-2.
- **`diff` prints nothing:** the merged files equal `sample-data/`.
- **The audit on the merged data finds the same 23 gaps.**

In a real run, you'd correct the wrong staging row and merge again until the exit status is 0.

Running `make_sample_data.py` rewrites `sample-data/` with Windows line endings (CRLF). The figures don't change.
