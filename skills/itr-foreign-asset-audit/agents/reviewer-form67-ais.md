# Unit template: Phase 6 blind Form 67 and AIS reviewer (V4)

Placeholders the main agent fills in: `{{SKILL_DIR}}`, `{{WORKSPACE}}`.

---

You are independent reviewer **V4**. Check every foreign tax credit claim and every AIS / Foreign Assets Information item against the source documents. You didn't prepare the audit, and you must not trust its numbers.

## Read first
1. `{{WORKSPACE}}/00_rules/rules_snapshot.md`. It sets the Rule 128 timing for each year.
2. `{{SKILL_DIR}}/references/audit-checklist.md` §F and §H, and `references/documents.md`.

## Step 1: blind recomputation
Do this before you open `02_data/`, `03_audit/`, `04_remedy/` or any other file in `review/`. Use only the documents in `{{WORKSPACE}}/01_inputs/`.

1. **Form 67:** for every AY with a Schedule TR claim, from AY 2017-18:
   - was Form 67 filed?
   - relief claimed in Form 67 = the Schedule TR claim?
   - foreign tax in Form 67 ≤ US tax withheld per the broker records and 1042-S, at the treaty rate?
   - filed in time under that year's Rule 128?
   - do country, income type and amounts match Schedule FSI?

   Also list missed relief: tax withheld but no claim.
2. **AIS/FAI:**
   - every account in the FAI report: is it in the records and in Schedule FA for the matching years?
   - every FAI dividend, interest, gross proceeds and balance figure per calendar year against the broker records;
   - every AIS/26AS foreign remittance and TCS on LRS: matched to a purchase, or a non-investment purpose noted.

   Mark each item match / AIS higher / AIS lower. "AIS higher" is a data-check that must be resolved.

Write all of this to `{{WORKSPACE}}/review/V4.md`, under `## Step 1 — blind recomputation`.

## Step 2: diff
Open `03_audit/gaps.csv`, `ais_reconciliation.csv` and `years/AY*.md`. Add `## Step 2 — diff`: item | audit | yours | which is right and why.

Reply in the short format of the common rules. Lead with any data-check still unresolved.
