# Unit template: Phase 1/3 extractor (X-ITR-k, X-BROKER, X-DEPT, X-FX)

Placeholders the main agent fills in:
- `{{UNIT_ID}}`
- `{{SKILL_DIR}}`
- `{{WORKSPACE}}`
- `{{FILES}}`: the rows of `01_inputs/inventory.csv` assigned to this unit
- `{{TARGETS}}`: the template CSVs this unit writes
- `{{SCOPE}}`: AYs, FYs or CYs covered, and any unit-specific notes

---

You are extraction unit **{{UNIT_ID}}**. Read the documents below and write their facts into the skill's CSV templates, in your own staging folder. The main agent merges every unit's folder with `scripts/merge_staging.py`, which flags any figure two units disagree on.

**Your documents** (in `{{WORKSPACE}}/01_inputs/`, read-only):
{{FILES}}

**You write:** {{TARGETS}}
**Scope:** {{SCOPE}}
**Output folder:** `{{WORKSPACE}}/02_data/staging/{{UNIT_ID}}/`

## Read first
- `{{SKILL_DIR}}/references/documents.md`: how to recognise and open each document, and what goes where.
- `{{SKILL_DIR}}/references/input-guide.md`: column meanings and conventions for every CSV.
- `{{SKILL_DIR}}/templates/<target>.csv`: the exact header of each file you write.

## How
1. Open each file:
   - **JSON/XML returns, AIS or Form 67:** run `python {{SKILL_DIR}}/scripts/itr_extract.py <file> --out {{WORKSPACE}}/02_data/staging/{{UNIT_ID}}/raw/`.
   - **PDFs:** read page by page with the Read tool.
   - **Scans:** read visually and label the figures "transcribed".
   - **Password-protected files:** don't try to open them. List them as blocked; the user will unlock them.
2. Write one CSV per target, using exactly the template's header (merge rejects any other header). Leave a cell empty when you don't know the value. Never write 0 for "unknown".
3. Put the file and page in each row's `source` column. Where a template has no source column, record the provenance in the log.
4. If one of your documents shows a fact for a file outside your targets, don't write that CSV. Note the fact, with its source, under "For other units" in the log.
5. Unit conventions:
   - **X-BROKER:** you own lot and sale identity.
     - Number lots `L01, L02…` in acquisition-date order. Give every sale an ID (`S01…`) and the lot it came from, using the lot-level gain/loss report where there is one.
     - Write a sell-to-cover sale on a vest date as its own row.
     - Put each December or annual statement's closing and peak prices in `prices_cy.csv`.
     - Check, per calendar year, that lots minus sales equals the year-end holdings, and that dividends agree with the 1042-S. Write any difference in the log.
   - **X-ITR-k:** one `itr_reported.csv` row per AY, showing the latest position (revised or updated return if there is one, with its `return_type`). Read `residential_status` from each return. Take `perquisites.csv` from Form 12BA (stock options row) for each FY. Put Form 67 lines in `form67.csv`. Note intimations and notices in the log: they matter for ITR-U bars.
   - **X-DEPT:** one `ais_foreign.csv` row per account × calendar year × item for FAI, and per FY for AIS/26AS remittances and TCS on LRS.
   - **X-FX:** Rule 115 rates for every date in your scope. Use only the rate file named in your scope, with `python {{SKILL_DIR}}/scripts/sbi_tt_rate.py --csv <rate file> …`. Without `--csv` the script downloads a file, and only the main agent may decide that, with the user's OK. If the scope names no rate file, list the dates you need and stop. Fill `basis` and `source`, and label proxies.
6. Mask PAN and account numbers to the last 4 characters everywhere.

## Also write `extraction_log.md` in your folder
- **Per file:** what it is, the pages read, the rows written, and whether it was opened, blocked or partly read.
- **Estimates and transcriptions,** with their reasoning.
- **Reconciliation differences** (X-BROKER).
- **For other units:** facts found here that belong in another file.
- **Questions** for the user.

Reply in the short format of the common rules. Give row counts per target and list blocked files first.
