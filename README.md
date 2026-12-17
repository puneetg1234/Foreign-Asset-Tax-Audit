# Foreign Asset Tax Audit: a Claude skill for auditing past ITRs


A Claude skill, `itr-foreign-asset-audit`, officially published at [finfire](https://finfire.org/ai-skills/foreign-asset-tax-audit), audits an Indian resident's past income-tax returns **year by year** for foreign-asset disclosure and foreign-income compliance. It's built for employees who hold US employer equity (RSUs, ESPP, US dividends, share sales), going back as far as FY 2007-08. It then sizes the exposure and compares fixes: FAST-DS 2026 Category A/B, a revised return, or an updated return (ITR-U).



> **FAST-DS Form 1 deadline: 31-Dec-2026** (unless the skill's Phase 0 refresh finds an extension).

> **Not legal or tax advice.** The skill produces working papers from official texts and the user's documents. Judgement calls go to a Chartered Accountant. Nothing paid under FAST-DS is refundable.

## What it does
1. **Phase 0, every run: refreshes the official rules.** It checks CBDT notifications, circulars, press releases, FAQs, the FAST-DS Rules and portal pages for anything newer than its baseline. It reads the official PDFs in full, using an in-browser extractor because incometaxindia.gov.in blocks automated fetchers, and writes a dated rules snapshot.
2. **Takes any relevant document the user uploads:** every ITR (PDF/JSON/XML), Form 16/12BA, **Form 67**, **AIS / TIS / Form 26AS and the AIS Foreign Assets Information report**, broker vest, ESPP, dividend and sale records, year-end statements, 1042-S, notices and intimations. `references/documents.md` says how to recognise and use each.
3. **Or reads the portal:** it opens the e-filing login in the browser, **the user signs in themselves**, and it reads AIS, filed returns, Form 67s and notices on screen.
4. **Audits each AY:** what Schedule FA, OS, CG, FSI and TR should have shown vs what was filed. It applies the rules of each era: FBT years, perquisite taxation, Schedule FA from AY 2012-13, Black Money Act from AY 2016-17, Form 67, 36/24-month terms, LTCG rates and carve-outs. It checks each Form 67 against the return and the withholding, and reconciles AIS/FAI with the user's records.
5. **Classifies and costs the fixes:** FAST-DS lot by lot (Category A or B, Rule 3 valuation, caps including sold lots), ITR-U vs Category A per income item, revised return for AY 2026-27, and the order to do them in.
6. **Writes the report and runs an independent review panel.** Parallel blind reviewers recompute sample years, every FAST-DS figure (twice, independently) and every Form 67 and AIS item. A compliance reviewer checks the draft against the rules. If FAST-DS is chosen, the skill then prepares the package and stops before anything is filed or paid.

**Fan-out.** Where Claude can run subagents (Claude Code), the rules refresh, document extraction, per-era audit and review run as parallel units:
- one main agent talks to the user, drives the browser, merges results and decides;
- each unit writes only its own files;
- `scripts/merge_staging.py` combines the extracted data and lists every figure two documents disagree on.

Where there are no subagents (Claude apps), the same units run one after another. See `references/orchestration.md`.

## Layout
```
skills/itr-foreign-asset-audit/      the skill
  SKILL.md                           workflow: Phase 0-7, triage path, hard rules
  references/                        official baseline, year-by-year rules, document registry,
                                     checklist, remedies, input guide, portal/AIS, FAST-DS filing,
                                     orchestration (fan-out units, waves, joins, fallback)
  agents/                            unit prompt templates: rules researcher, extractor,
                                     era auditor, review panel (years, FAST-DS, Form 67/AIS,
                                     compliance) + shared rules
  scripts/                           browser_pdf_text.js, itr_extract.py, merge_staging.py, build_audit.py,
                                     remedy_compare.py, quoted_share_fmv.py, fastds_payable.py,
                                     sbi_tt_rate.py, compress_pdf.py
  templates/                         empty CSVs with the expected headers
  examples/                          fictional dataset + generator; see examples/README.md
agents/itr-audit-reviewer.md         single-agent alternative to the review panel
.gitignore                           keeps audit workspaces and personal documents out of git
LICENSE                              MIT
```

## Install
- **Claude Code:** copy `skills/itr-foreign-asset-audit` to `~/.claude/skills/`. The fan-out unit templates are inside the skill, so nothing else is needed. Optionally, copy `agents/itr-audit-reviewer.md` to `~/.claude/agents/` for a single-agent review.
- **Claude apps:** zip `skills/itr-foreign-asset-audit` and upload it under Settings → Capabilities → Skills.

Then ask, for example: *"Audit my past ITRs for foreign assets — I've had RSUs and ESPP since 2008."*

**Never commit real tax data.** Keep each audit workspace (`fa-audit/`) outside this repository. `.gitignore` blocks the usual workspace folders and document types as a safety net.

Scripts need Python 3 only (standard library). Optional: `pypdf` for raw PDF text dumps and as the fallback in `compress_pdf.py`; `pymupdf` for image compression there (Windows Application Control may block it).

## Key rules the skill applies
All checked against the full text of the FAST-DS Rules (Notification 114/2026) and CBDT FAQs Q1–93:
| Topic | Rule applied |
|---|---|
| USD rate for FAST-DS assets and income | ₹94.6543 (FAQ Q55 applies it to "asset/income"). Rule 115 SBI rates for income only as a CA-approved alternative |
| Cost vs market for shares | Compared in USD, then converted (Rule 3(4); FAQ Q79–80), so lots trading below their vest price aren't understated |
| Lots sold before 31-3-2026 | Higher of cost and sale price (Rule 3(2)). They count towards the ₹5 crore Category B cap |
| Black Money Act carve-out | ₹5 lakh, bank accounts only, before 1-Oct-2024; ₹20 lakh, non-immovable assets, after |
| Capital-gains term | Long-term after 36 months for sales up to FY 2015-16, after 24 months from FY 2016-17 |
| Form 67 timing | By the return's due date before 1-Apr-2022; by the end of the AY after (verified in Phase 0) |
| Fractional shares | Exact quantity (Q73); never rounded down |
| ITR-U | Compared with Category A per item; the s.139(8A) bars and the order (ITR-U before Form 1) are checked |

## Official sources
- [FAST-DS Rules 2026 (Notification 114/2026)](https://www.incometaxindia.gov.in/documents/d/guest/notification-no-114-2026-pdf)
- [CBDT FAQs Q1–50](https://www.incometaxindia.gov.in/documents/81799/15520974/FAST-DS-FAQs.pdf) · [Supplementary FAQs Q51–93](https://www.incometaxindia.gov.in/documents/d/guest/supplementary-faqs-fast-ds-pdf)
- [e-Filing portal: FADS 2026 help](https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/foreign-assets-small-taxpayers-disclosure-scheme-2026)

## Status
Version 0.2 (17-Dec-2026): parallel fan-out of Phases 0, 1/3, 4 and 6, and `merge_staging.py`. Version 0.1: 14-Dec-2026. The scripts are tested end to end on the fictional dataset only. Before relying on it, test it on real returns and have a CA review the year-rules table: every row marked "verify" in `references/year-rules.md` must be confirmed against official text.

## License
MIT. See [LICENSE](LICENSE). The licence covers the code and documentation in this repository. It isn't tax advice, and it doesn't cover the official CBDT documents the skill reads.

## Other related skills for FAST-DS 
https://github.com/bhavykhatri/fast-ds-2026-skill  -> (this skill was used as a starting baseline which was further modified and enhanced by us).
