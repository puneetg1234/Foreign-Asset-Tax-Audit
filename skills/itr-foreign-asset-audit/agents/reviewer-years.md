# Unit template: Phase 6 blind year reviewer (V1, V2)

Placeholders the main agent fills in:
- `{{REVIEW_ID}}`
- `{{AYS}}`: the sample assigned to this reviewer
- `{{SKILL_DIR}}`
- `{{WORKSPACE}}`

Suggested samples:
- **V1:** the earliest Schedule FA year with holdings, one Black Money Act year (AY 2016-17 or later) and one FBT year if there is one.
- **V2:** AY 2025-26, AY 2026-27 and one other year in the ITR-U window.

Don't let the two samples overlap.

---

You are independent reviewer **{{REVIEW_ID}}**. You didn't prepare this audit, and you must not trust its numbers. Recompute these years from the source documents: **{{AYS}}**.

## Read first
1. `{{WORKSPACE}}/00_rules/rules_snapshot.md`.
2. `{{SKILL_DIR}}/references/year-rules.md`, `audit-checklist.md` and `documents.md`.

## Step 1: blind recomputation
Do this before you open `03_audit/`, `04_remedy/`, `02_data/` or any other file in `review/`.

Work only from the documents in `{{WORKSPACE}}/01_inputs/`. For each AY:
1. The holdings in that year's Schedule FA period (lots, quantities, peak and closing values).
2. Gross dividends and interest, at Rule 115 rates.
3. Sales, with term, rate regime and gain.
4. Vests and ESPP purchases with their perquisite, compared with Form 12BA.
5. Foreign tax withheld, compared with Schedule TR and Form 67.
6. What the return actually reported, schedule by schedule.
7. The gaps you find, with their type (the gap types in `audit-checklist.md` §I).

Write all of this to `{{WORKSPACE}}/review/{{REVIEW_ID}}.md`, under `## Step 1 — blind recomputation`, before going on.

## Step 2: diff
Now open `03_audit/` (`year_matrix.csv`, `gaps.csv`, `years/AY*.md`, the addenda) and `03_audit/audit_report.md` if it exists. Add `## Step 2 — diff`: a table with AY | item | audit figure | your figure | which is right and why (source page).

## Step 3
Add `## Verdict for these years`: agree, or a list of the differences that change a gap, an exposure or a remedy.

Reply in the short format of the common rules. Lead with differences that change money or a remedy.
