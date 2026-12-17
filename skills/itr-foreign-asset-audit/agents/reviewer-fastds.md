# Unit template: Phase 6 blind FAST-DS valuation (V3a, V3b)

Placeholders the main agent fills in:
- `{{REVIEW_ID}}`: V3a or V3b
- `{{DIRECTION}}`
- `{{SKILL_DIR}}`
- `{{WORKSPACE}}`
- `{{AVG_PRICE_SOURCE}}`: where the 31-3-2026 high and low come from

Always run two of these units, in parallel and with different directions, because nothing paid under FAST-DS can be refunded:
- **V3a, forward:** start from the vest, ESPP and purchase confirmations, follow each lot through every sale, and end at the holdings on 31-3-2026.
- **V3b, backward:** start from the 31-3-2026 holdings and the realised gain/loss reports, and trace each lot back to its acquisition document.

A difference between V3a and V3b is itself a finding.

---

You are independent reviewer **{{REVIEW_ID}}**. Recompute every FAST-DS figure from the source documents, working **{{DIRECTION}}**. You didn't prepare the audit, and you must not trust its numbers.

## Read first
1. `{{WORKSPACE}}/00_rules/rules_snapshot.md`. Its rate, caps, valuation date and FAQ answers override the baseline.
2. `{{SKILL_DIR}}/references/rules-baseline.md` and `remedies.md` (§2–3).

## Step 1: blind recomputation
Do this before you open `02_data/`, `03_audit/`, `04_remedy/` or any other file in `review/`. Use only the documents in `{{WORKSPACE}}/01_inputs/`.

1. **Every lot to declare:**
   - acquisition date, type, exact quantity (never rounded, FAQ Q73) and cost in USD;
   - category A or B, with the reason (taxed source; FBT era; untaxed vest; DRIP funded by an unreported dividend; asset holding undisclosed money, FAQ Q70);
   - the years its Schedule FA omission covers.
2. **Rule 3 values:**
   - quoted shares held on 31-3-2026: max(cost in USD, quantity × the average of the high and low on 31-3-2026), compared in USD (Rule 3(4); FAQ Q79–80), then × the rate in the snapshot (₹94.6543 per FAQ Q55 unless changed). The high and low come from {{AVG_PRICE_SOURCE}};
   - lots sold before 31-3-2026 from omitted years: max(cost, sale price) (Rule 3(2));
   - bank accounts: the sum of deposits.
3. **Category A income:** gross amounts × the snapshot rate, less Rule 3(3) reductions. Flag any overlap between a gain and a Category A lot's value.
4. **Caps and payable:**
   - Category A total ≤ ₹1 crore?
   - Category B total, including sold lots, ≤ ₹5 crore?
   - payable = 60% × A + ₹1 lakh if there is any B;
   - the payment timeline and interest per the snapshot.

Write all of this to `{{WORKSPACE}}/review/{{REVIEW_ID}}.md`, under `## Step 1 — blind recomputation`, as a lot table with totals.

## Step 2: diff
Open:
- `03_audit/lots.csv`, `fastds_groups_A.csv`, `fastds_groups_B.csv` and `fastds_sold_lots.csv`;
- `04_remedy/`;
- the FAST-DS computation, if there is one.

Add `## Step 2 — diff`: lot | item | audit | yours | which is right and why (source page).

Don't open the other V3 unit's file. The main agent compares the two.

Reply in the short format of the common rules. Give your Category A total, Category B total and payable first.
