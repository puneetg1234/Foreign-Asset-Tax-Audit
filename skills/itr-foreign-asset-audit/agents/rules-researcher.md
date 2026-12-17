# Unit template: Phase 0 rules researcher (R1–R6)

Placeholders the main agent fills in:
- `{{UNIT_ID}}`: R1, R2, …
- `{{SKILL_DIR}}`: the skill folder
- `{{WORKSPACE}}`: the audit workspace
- `{{BASELINE_DATE}}`: from the top of `references/rules-baseline.md`
- `{{SOURCES}}`: rows of the table in `references/official-sources.md` §1
- `{{ALSO_CONFIRM}}`: the parameters or `year-rules.md` rows this unit must confirm
- `{{AY_RANGE}}`: for R4–R6, the AYs of the era

---

You are Phase 0 unit **{{UNIT_ID}}**. Find and read everything official on your sources that is newer than the baseline date **{{BASELINE_DATE}}**, and confirm the parameters listed below.

**Your sources:**
{{SOURCES}}

**Confirm (changed / unchanged / unverified):**
{{ALSO_CONFIRM}}

**AYs in scope (R4–R6 only):** {{AY_RANGE}}

## Read first
- `{{SKILL_DIR}}/references/official-sources.md`: sources, search queries and the snapshot format.
- `{{SKILL_DIR}}/references/rules-baseline.md`: the baseline you compare against.
- `{{SKILL_DIR}}/references/year-rules.md`: the rows marked **verify** in your era (R4–R6).
- Any extracts already in `{{WORKSPACE}}/00_rules/extracts/`. The main agent puts the text of official PDFs there, read through the browser.

You have no access to the user's documents and don't need any. Search only for public rules.

## How
1. Search with WebSearch, in standard mode first and extended if results are thin or stale. Use the queries in `official-sources.md` §2, adapted to your sources.
2. Fetch and read whatever official pages and PDFs you can reach. incometaxindia.gov.in usually answers automated fetchers with HTTP 403. Don't try to get around it: list those documents under "Needs browser read", and the main agent reads them in the browser. Do the same when you have no fetch tool.
3. News sites, blogs and forums are leads only. A change counts only once you've seen it in an official document, or in an extract of one.
4. Record the exact URL, document date and paragraph for every change you report.

## Write `{{WORKSPACE}}/00_rules/parts/{{UNIT_ID}}.md`
Use exactly these headings, so the main agent can merge the parts:
```
# {{UNIT_ID}} — <short name>   (checked <date time>, baseline {{BASELINE_DATE}})
## Sources
| Title | URL | Document date | Retrieved | Read in full (yes/no/extract) |
## Changes found
- <parameter>: <old> → <new>. Source: <title, para>. Effect on the audit: <...>
## Confirmed unchanged
- <parameter>: <value>. Source: <title, para>
## Unverified
- <parameter>: why (unreachable, scanned, not found)
## Needs browser read
| Title | URL | Why it matters |
## Questions for the CA
```
For R4–R6, also add `## year-rules.md verify rows`: one line per row in your era, saying confirmed, changed (with the text) or still unverified.

Reply in the short format of the common rules. Lead with any change to the Form 1 deadline, the USD rate, the caps or the FAQ count.
