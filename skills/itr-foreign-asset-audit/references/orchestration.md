# Fan-out: running the audit with parallel units

Four phases split into independent **units**: Phase 0 (rules refresh), Phases 1/3 (extraction), Phase 4 (era audit) and Phase 6 (review). Each unit is a prompt template in `agents/`. Where a subagent tool exists (Agent / Task in Claude Code), the main agent runs the units as parallel subagents. Where it doesn't (Claude apps), the main agent runs the same units one after another. The output files are the same either way, so every later step works unchanged.

## 1. The contract
- **The main agent is the orchestrator.** Only the main agent:
  - talks to the user and asks questions;
  - drives the built-in browser (portal sign-in, `browser_pdf_text.js`);
  - writes the canonical files: `00_rules/rules_snapshot.md`, `02_data/*.csv` (through `merge_staging.py`), `03_audit/gap_register.csv`, `03_audit/audit_report.md`, `review/panel_summary.md` and `review_log.md`;
  - makes every decision.
- **Units own their outputs.** Each unit reads only the inputs its prompt lists and writes only inside its own path. No two units write the same file.
- **Units never act on the user's behalf.** No browser, sign-in, filing, payment, download or questions to the user (`agents/_common.md`).
- **Privacy partition.** Phase 0 units never get the workspace beyond `00_rules/`. They never see a user document, so nothing personal can reach a search.
- **Short replies.** A unit replies in 15 lines or fewer. The detail stays in its files, which keeps the main context small.

## 2. Running a unit
1. Read `agents/_common.md` and the unit's template. Every file in `agents/` has notes for you above its first `---` line and the prompt text below it. The prompt is the text below the line in `_common.md`, then a line `---`, then the text below the line in the template, with every `{{PLACEHOLDER}}` filled in. Give absolute paths.
2. **With a subagent tool:**
   - spawn a general-purpose agent with that prompt, in the background where the tool allows it;
   - start every unit of a wave together, at most 5 at a time;
   - while they run, carry on with work that doesn't depend on them (Phase 1 intake with the user, browser extraction);
   - wait for the whole wave before its join step.
3. **Without a subagent tool:** do the units yourself, one at a time. Follow each template as written, write the same files, and keep only the unit's short reply in your working notes. For Phase 6, blindness can't hold in one context. Run V1–V4 in a fresh session (or the root `agents/itr-audit-reviewer.md` in Claude Code), and say so in the report.
4. **Retries and blocks:**
   - If a unit fails or returns nothing, run it once more.
   - If a reply lists a blocker (a locked file, an unreachable source), deal with it in the main context, or ask the user, before the join.
   - To follow up with a unit, send it a message (SendMessage) where that's available. Otherwise start a fresh unit with its earlier output file as an extra input.
5. Log each wave in `review_log.md`: the units run, their output paths, their blockers.

## 3. Phase 0: rules refresh (template `rules-researcher.md`)
| Unit | `{{SOURCES}}` (official-sources.md §1) | `{{ALSO_CONFIRM}}` |
|---|---|---|
| R1 FAST-DS core | O1, O2, O3: FAQs Q1–50, supplementary FAQs Q51–93 and any further set, Rules 114/2026 and amending notifications | Valuation date; USD rate (FAQ Q55); Category A cap and rate; Category B cap and fee; Rule 3 valuation; exclusions; FAQ count |
| R2 Deadlines and portal | O5, O6: CBDT notifications, circulars, press releases; FADS help, Form 1 and Form 3 manuals, ITNS 289 | Form 1 last date; payment timeline and interest; portal steps and known issues |
| R3 Remedy law | O4, O8, O9: Finance Act 2026 Ch. IV and its BMA amendments; s.139(5), s.139(8A) and its bars, s.140B, s.149; Rules 115 and 128; CII | Revised-return and ITR-U windows; ITR-U bars; s.149 limits; BMA carve-outs; Rule 128 timing |
| R4–R6 ITR instructions | O7, one unit per era the audit covers: R4 AY 2008-09 to 2015-16, R5 AY 2016-17 to 2021-22, R6 AY 2022-23 to 2026-27 | The `year-rules.md` rows marked **verify** for those AYs; Schedule FA period wording and tables; FSI/TR first year; AL threshold |

**Waves:**
1. **Start at once, before intake if you can:**
   - spawn R2, R3 and the R4–R6 units for the AY range the user gave (all three if you don't know it yet);
   - meanwhile, extract O1–O3 with the browser into `00_rules/extracts/O1.txt`, `O2.txt`, `O3.txt`, each headed with its URL and retrieval time;
   - spawn R1 once those extracts exist.

   Phase 1 intake with the user can run during this wave.
2. **Browser follow-up:** collect the "Needs browser read" tables from `00_rules/parts/R*.md`. Extract those documents into `00_rules/extracts/`, then follow up with the unit that listed each one, so it reads the extract and updates its part.
3. **Join:**
   - merge the parts into `00_rules/rules_snapshot.md` in the format of `official-sources.md` §4: one sources table, then the changes found, confirmed unchanged and unverified items from every part;
   - log every change in `review_log.md` and tell the user;
   - mark each unverified parameter in the snapshot.

The gate is unchanged: no Phase 3 normalisation or Phase 4 audit work starts until the snapshot exists.

## 4. Phases 1/3: extraction (template `extractor.md`, script `scripts/merge_staging.py`)
1. **Intake stays in the main agent:**
   - identify each file (`documents.md`) and write `01_inputs/inventory.csv`;
   - build the coverage table;
   - ask the user for what's missing and to unlock protected files.
2. **Split the inventory into units:**
   | Unit | Documents | `{{TARGETS}}` |
   |---|---|---|
   | X-ITR-1 … X-ITR-k | Returns, acknowledgements, intimations, notices, Form 16/12BA, Form 67: 3–4 AYs per unit | `itr_reported.csv`, `itr_fa_entries.csv`, `perquisites.csv`, `form67.csv`, `residency.csv` |
   | X-BROKER (always one) | Vest and ESPP confirmations, transaction, dividend and sale history, gain/loss reports, year-end statements, 1042-S, holdings at 31-3-2026 | `acquisitions.csv`, `sales.csv`, `dividends.csv`, `interest.csv`, `prices_cy.csv` |
   | X-DEPT | AIS, TIS, FAI, 26AS, LRS records | `ais_foreign.csv` |
   | X-FX | Dates from the other units (run it after them, or alongside them if the dates are known from the inventory), and the rate file to use: one the user supplied, or the public archive once the user has agreed to download it into `02_data/staging/MAIN/` | `fx_rates.csv` |

   X-BROKER is never split, because lot and sale IDs must be consistent across all years. With a very long history, it may run the dividends and the year-end statements as a second unit that writes only `dividends.csv`, `interest.csv` and `prices_cy.csv`.
3. **Each unit writes** to `02_data/staging/<UNIT_ID>/`. Anything the main agent fills in itself goes in `02_data/staging/MAIN/`.
4. **Join:** run `python scripts/merge_staging.py --staging 02_data/staging --out 02_data`:
   - **exit 2:** conflicts, listed in `02_data/merge_conflicts.csv`. Resolve each one from the source page (or ask the user), correct or delete the wrong row in its staging file, and merge again;
   - **exit 1:** a header error. Fix the file and merge again.

   Phase 4 starts only after a clean merge (exit 0). Never hand-edit the merged CSVs: they are rebuilt on every merge.
5. Read each unit's `extraction_log.md`:
   - copy "For other units" facts into the right staging folder (usually `MAIN/`);
   - copy estimates and transcriptions into `review_log.md`.

## 5. Phase 4: era audit (template `era-auditor.md`)
First run `build_audit.py` once on the merged data. Then spawn one auditor per era that has a return or a holding:
| Unit | AYs | `{{ERA_NOTES}}` |
|---|---|---|
| E1 | 2008-09 to 2011-12 | FBT years FY 2007-08 and 2008-09 (no 12BA perquisite expected); perquisite from FY 2009-10; no Schedule FA, so audit income reporting only; 36-month term |
| E2 | 2012-13 to 2015-16 | Schedule FA from AY 2012-13 (period wording per year); before the Black Money Act (AY 2015-16 debated); 36-month term; FSI/TR from their first year |
| E3 | 2016-17 to 2021-22 | BMA s.43 exposure; ₹5 lakh bank-only carve-out; Form 67 from AY 2017-18; 24-month term from FY 2016-17; Schedule FA rebuilt into CRS tables around AY 2020-21 / 2021-22; AIS from FY 2020-21 |
| E4 | 2022-23 to 2025-26 | ITR-U window and its bars; Form 67 by the end of the AY (Rule 128 from 1-4-2022); LTCG 12.5% for transfers from 23-Jul-2024; ₹20 lakh carve-out from 1-Oct-2024; FAI from about CY 2022 |
| E5 | 2026-27 | Revised return until 31-Mar-2027; a return filed on or after 16-Aug-2026 is outside FAST-DS ground (b); a vest after 31-3-2026 is outside this AY |

Fewer than 6 AYs in all: run one auditor for everything. An era with 7 or more active AYs may be split in two.

**Join:**
1. **data-fix rows:** correct the staging row, merge again, rerun `build_audit.py`, then rerun only the eras whose figures changed.
2. **dispute rows:** settle each one from the evidence, and log the decision in `review_log.md`.
3. Write `03_audit/gap_register.csv`: `gaps.csv` plus the accepted `add` rows, less the upheld disputes, with an `origin` column (script / E1…E5).
4. Resolve every data-check before Phase 5.

Phase 5 (exposure, remedies, caps, sequencing) stays in the main agent: it is one decision over the whole portfolio.

## 6. Phase 6: review panel (templates `reviewer-*.md`)
Write `03_audit/audit_report.md` and the Phase 5 outputs first. Then spawn the panel in one wave:
| Unit | Template | Scope | Blind |
|---|---|---|---|
| V1 | `reviewer-years.md` | Earliest Schedule FA year, one BMA year, one FBT year if any | yes |
| V2 | `reviewer-years.md` | AY 2025-26, 2026-27 and one other ITR-U-window year (no overlap with V1) | yes |
| V3a | `reviewer-fastds.md` | Every FAST-DS figure, working forward from acquisitions | yes |
| V3b | `reviewer-fastds.md` | Every FAST-DS figure, working backward from 31-3-2026 holdings | yes |
| V4 | `reviewer-form67-ais.md` | Every Form 67 and AIS/FAI item | yes |
| V5 | `reviewer-compliance.md` | Draft against the snapshot and the skill's rules | no |

If FAST-DS isn't being considered, drop V3a and V3b. In the Triage path, run only V3a, V3b and V5.

**Join:** write `review/panel_summary.md` with:
1. Each unit's verdict, in one line.
2. **V3a vs V3b:** Category A total, Category B total and payable from each. If they disagree, find which is right from the documents before anything else.
3. A combined diff table: item | audit | reviewer(s) | resolution | source. Every row is resolved.
4. V5's failures and how each was fixed.
5. Verdict: **ready** or **not ready**. It's "ready" only when every diff row is resolved and V5 has no open failure.

Record the resolutions in `review_log.md`. Rerun any unit whose input changed materially.

## 7. Triage path
When the deadline is close:
- run R2, plus R1 limited to FAQ and deadline changes;
- run X-BROKER and an X-ITR unit for only the years Form 1 needs;
- skip the era audit;
- run V3a, V3b and V5.

Finish the rest after Form 1 is filed.

## 8. Workspace folders added by fan-out
```
00_rules/parts/        R1…R6 outputs        00_rules/extracts/   browser-read PDF text
02_data/staging/<UNIT>/ extraction units    02_data/merge_conflicts.csv
03_audit/years/        AY notes + era addenda   03_audit/gap_register.csv
review/                V1…V5 outputs + panel_summary.md
```
