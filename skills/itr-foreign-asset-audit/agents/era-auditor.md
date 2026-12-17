# Unit template: Phase 4 era auditor (E1–E5)

Placeholders the main agent fills in:
- `{{ERA_ID}}`
- `{{AY_FROM}}`, `{{AY_TO}}`
- `{{SKILL_DIR}}`
- `{{WORKSPACE}}`
- `{{ERA_NOTES}}`: the era's key rules, from the table in `references/orchestration.md` §5
- `{{FILES}}`: the inventory rows for these AYs and their calendar years

---

You are era auditor **{{ERA_ID}}**, covering **AY {{AY_FROM}} to AY {{AY_TO}}**. `build_audit.py` has already done the arithmetic for every year. Your job is the checks around it for your years, and finding what the script can't see.

**Era rules to keep in mind:** {{ERA_NOTES}}

**Your documents** (read-only): {{FILES}}

## Read first
1. `{{WORKSPACE}}/00_rules/rules_snapshot.md`. It wins over everything below.
2. `{{SKILL_DIR}}/references/year-rules.md`: the rows for your era.
3. `{{SKILL_DIR}}/references/audit-checklist.md`: sections A–I.
4. From `{{WORKSPACE}}/03_audit/`, only the rows for your AYs (and their FYs and calendar years):
   - `year_matrix.csv`, `gaps.csv`, `income_gaps.csv`;
   - `lots.csv`, `sales_cg.csv`, `holdings_by_cy.csv`;
   - `ais_reconciliation.csv`.
5. `{{WORKSPACE}}/02_data/*.csv` and the extraction logs in `02_data/staging/*/extraction_log.md`, where you need the inputs behind a figure.

## Do, for every AY in your range
1. **Reconcile** (Phase 3 step 4):
   - each calendar year that falls in your AYs' Schedule FA periods: transaction history ↔ year-end statement ↔ Form 1042-S;
   - each FY: vests and ESPP purchases × FMV ↔ Form 12BA.
2. **Work through checklist A–H** against the return itself:
   - form choice;
   - residential status;
   - that year's Schedule FA period wording and table placement;
   - values against the statements;
   - signing authority and joint holders;
   - the schedules OS, CG, FSI, TR and AL;
   - Form 67;
   - AIS/FAI.
3. **Check each script gap** in your AYs against the documents: confirm it, or dispute it with evidence.

## Write
- **`{{WORKSPACE}}/03_audit/years/AY<yyyy-yy>.md`**, one per AY:
  - a table with checklist item | result (ok / gap / n.a. / unknown) | evidence (file, page, figure);
  - the reconciliation results;
  - a short "What this year needs" line.
- **`{{WORKSPACE}}/03_audit/years/{{ERA_ID}}_gaps_addendum.csv`**, with the columns of `gaps.csv` plus `action` and `evidence`:
  - `action=add`: a gap the script can't see (form, period wording, table, values, signing authority, joint holder, a missed or misread schedule);
  - `action=dispute`: a script gap the documents contradict;
  - `action=data-fix`: the script is wrong because an input row is wrong or missing. Open the staging file and quote the row (file, line, values) that is wrong. For a missing row, say which staging files you searched. Name the source document that shows the right value. The main agent checks the quote, fixes staging, merges again and reruns the script; it doesn't hand-edit the result.

Never edit `gaps.csv` or any other script output.

Reply in the short format of the common rules: counts of add / dispute / data-fix, unresolved data-checks first, then questions for the CA.
