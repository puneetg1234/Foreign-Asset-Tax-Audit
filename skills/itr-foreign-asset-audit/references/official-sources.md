# Official sources and the Phase 0 refresh

The baseline date is at the top of `rules-baseline.md`. In Phase 0, find and read everything official published after that date before auditing anything.

## 1. Sources to check every run
| # | Source | Where | What to look for |
|---|---|---|---|
| O1 | CBDT FAST-DS FAQs Q1–50 (13-Aug-2026) | https://www.incometaxindia.gov.in/documents/81799/15520974/FAST-DS-FAQs.pdf | Reissued document; changed answers |
| O2 | CBDT Supplementary FAQs Q51–93 (20-Nov-2026) | https://www.incometaxindia.gov.in/documents/d/guest/supplementary-faqs-fast-ds-pdf | Any further set (Q94 onward) |
| O3 | FAST-DS Rules 2026, Notification 114/2026 (G.S.R. 732(E), 14-Aug-2026) | https://www.incometaxindia.gov.in/documents/d/guest/notification-no-114-2026-pdf | Amending notifications: last date, valuation, Forms 1–4 |
| O4 | Finance Act 2026, Chapter IV (ss.130–144) and its Black Money Act amendments (ss.42, 43, 49, 50) | incometaxindia.gov.in → Acts; India Code | Definitions (s.131), grounds (s.132), Table (s.133), exclusions (s.140) |
| O5 | CBDT notifications, circulars and press releases | incometaxindia.gov.in → Communications | FAST-DS deadline extension, new FAQs, FX or valuation clarifications |
| O6 | e-Filing portal: FADS 2026 help, Form 1 and Form 3 user manuals, ITNS 289 FAQs | https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/foreign-assets-small-taxpayers-disclosure-scheme-2026 | Portal steps, payment heads, known issues |
| O7 | ITR forms and instructions for each audited AY | incometax.gov.in → Downloads (recent years); incometaxindia.gov.in → Forms (archive) | Schedule FA period wording and tables, FSI/TR, AL threshold, who may use which form |
| O8 | Income-tax Act 1961 / 2025 provisions used in remedies | incometaxindia.gov.in → Acts and Rules | s.139(5) revised return; s.139(8A) ITR-U and its bars; s.140B additional tax; s.149 time limits; Rule 115; Rule 128 (Form 67) |
| O9 | Cost Inflation Index notifications | incometaxindia.gov.in → Notifications | CII values (only needed for indexed cost or pre-2024 LTCG) |
| O10 | AIS Foreign Assets Information user guide | Compliance portal (after the user signs in) | Report layout and the calendar years covered |

Treat news sites, blogs and forum posts as leads only. Confirm every change in an official document before relying on it.

## 2. Searching
Use WebSearch in standard mode; switch to extended if results look thin or stale. Never put the user's name, PAN or other personal details in a query. Suggested queries:
- `FAST-DS 2026 CBDT notification` · `FAST-DS last date extended` · `Foreign Assets of Small Taxpayers Disclosure Scheme FAQ`
- `site:incometaxindia.gov.in FAST-DS` · `site:incometax.gov.in FADS 2026`
- `Black Money Act section 43 amendment 2026` · `section 139(8A) updated return amendment` · `Rule 115 SBI TT buying rate`
- For a given year: `ITR-2 AY 2016-17 instructions Schedule FA`

## 3. Reading official PDFs
incometaxindia.gov.in answers automated fetchers with HTTP 403, but the built-in browser can open the PDFs. Its PDF viewer hides the text from `get_page_text` and `read_page`, so extract the text inside the page:
1. Open a tab on the PDF's own origin, for example the PDF itself: `preview_start` with its URL, or `navigate` an existing tab.
2. Read `scripts/browser_pdf_text.js` and pass its whole text to `javascript_tool`, followed by a call, for example:
   ```
   <contents of browser_pdf_text.js>
   const r = await window.__readOfficialPdf('<pdf url>');
   window.__t = r.text;
   ({pages: r.pages, length: r.text.length, head: r.text.slice(0, 20000)})
   ```
3. Read the rest in chunks: `window.__t.slice(20000, 40000)`, and so on.
4. The fetch only works for URLs on the same origin as the open tab. incometaxindia.gov.in and incometax.gov.in are different origins.
5. If the text comes out empty or garbled (a scanned PDF), fall back to screenshots and zoom.

Save an extract of each document you read to `00_rules/`, with its URL and retrieval time.

## 4. What the snapshot must contain
`00_rules/rules_snapshot.md`:
- Date and time of the check, and the baseline date it was compared with.
- A table of sources: title, URL, document date, retrieved at, read in full (yes/no).
- **Changes found**: each with its official source and how it changes the audit.
- **Confirmed unchanged**: Form 1 last date; valuation date; USD rate for FAST-DS; Category A cap and rate; Category B cap and fee; payment timeline and interest; exclusions; number of FAQs; revised-return and ITR-U windows; BMA carve-outs.
- **Unverified**: anything you couldn't check, and why.
