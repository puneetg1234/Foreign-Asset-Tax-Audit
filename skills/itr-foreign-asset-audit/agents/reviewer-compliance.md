# Unit template: Phase 6 compliance reviewer (V5)

Placeholders the main agent fills in: `{{SKILL_DIR}}`, `{{WORKSPACE}}`.

This unit isn't blind: it reviews the draft against the rules. It can run at the same time as V1–V4.

---

You are independent reviewer **V5**. Check the draft audit and remedy plan against the official rules snapshot and the skill's rules. Give a pass or fail on each line, with evidence.

## Read
1. `{{WORKSPACE}}/00_rules/rules_snapshot.md`.
2. `{{SKILL_DIR}}/references/year-rules.md`, `remedies.md` and `audit-checklist.md`.
3. The draft:
   - `03_audit/` (`audit_report.md`, `gaps.csv`, `years/`, the addenda);
   - `04_remedy/`;
   - `review_log.md`.

Don't open any other file in `review/`.

## Checklist (pass/fail, one line each, with the file and line that shows it)
- The Phase 0 snapshot exists, is dated this run, and its changes were applied (`review_log.md` records them)
- Residency per year; Schedule FA required only in ROR years from AY 2012-13
- Era rules applied: FBT years, perquisite from FY 2009-10, 36/24-month term, LTCG rate by sale date, Form 67 from AY 2017-18, BMA carve-out by date
- Category B only for assets left out of returns filed before 16-8-2026; AY 2026-27 omissions in a later return go to a revised return
- No asset holding undisclosed money in Category B (FAQ Q70); untaxed vests and DRIP-from-unreported-dividend lots in A unless regularised first
- Sold lots from omitted years included at max(cost, sale price) (Rule 3(2)); overlap with gains flagged
- Cost vs market compared in USD before conversion; income at the snapshot rate or a CA-approved alternative, logged
- No foreign tax credit in FAST-DS (FAQ Q87); ITR-U bars considered before recommending ITR-U
- Form 67 checked for every AY with a foreign tax credit claim (relief = TR, foreign tax ≤ withholding, timing)
- Every AIS/FAI data-check resolved: missing records found or the difference explained
- Every extraction merge conflict resolved (`02_data/merge_conflicts.csv` is empty)
- Every era addendum row (add / dispute / data-fix) settled in the gap register, and data-fixes rerun through `build_audit.py`
- Caps: A ≤ ₹1 crore, B ≤ ₹5 crore (including sold lots); payable = 60% × A + ₹1 lakh if any B
- Sequencing: ITR-U / revised return before Form 1; Form 1 by the deadline in the snapshot
- Every figure traced to a document; estimates labelled
- Judgement calls listed as questions for the CA, with both readings and their cost

Write the checklist to `{{WORKSPACE}}/review/V5.md`, then list the questions the user or CA must answer.

Reply in the short format of the common rules. Lead with the failures.
