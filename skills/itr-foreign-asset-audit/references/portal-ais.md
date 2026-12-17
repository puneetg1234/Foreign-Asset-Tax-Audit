# e-Filing portal and AIS: uploads or guided sign-in

Two routes, and they can be combined:
- **Upload:** the user downloads AIS, TIS, the Foreign Assets Information report, Form 26AS, filed Form 67s and returns themselves, unlocks any password-protected file, and adds the files to `01_inputs/`. Process them with `documents.md`. No sign-in is needed.
- **Guided sign-in:** below.

On either route the user handles every credential, and you only read. Never type a password, OTP, PAN, Aadhaar number or date of birth anywhere. Never submit, e-verify, pay, raise a grievance or give feedback in AIS. Ask before any download. Treat the session as the user's: don't sign out, change settings or profile details, or open anything the task doesn't need.

## 1. Open the login page and hand over
1. Use the built-in browser. If the user prefers their own Chrome, where they may already be signed in, use Claude in Chrome instead.
2. `preview_start` with `https://eportal.incometax.gov.in/iec/foservices/#/login`.
3. Check the pane is visible with `tabs_context`. If it's hidden, use `show_pane` with pane "preview", or ask the user to press Ctrl+Shift+B (Windows) or Cmd+Shift+B (Mac).
4. Tell the user: "The income tax login page is open in the browser pane. Please sign in yourself (user ID, password and OTP) and tell me when you see your dashboard." Then wait for them.

## 2. What to read
Labels change, so confirm each one on screen.

| Data | Where | Use |
|---|---|---|
| Filed returns | e-File → Income Tax Returns → View Filed Returns | AY, form, filing date, type, acknowledgement number. Flag returns filed on or after 16-Aug-2026 |
| Foreign Assets Information | AIS (opens the Compliance portal) → Reports / Foreign Assets Information → calendar year | Accounts, institutions, dividends, interest, gross proceeds and balances reported under CRS/FATCA |
| AIS / TIS | AIS → Annual Information Statement → FY | Salary, foreign remittances (Form 15CC), TCS on LRS remittances |
| Form 26AS | e-File → Income Tax Returns → View Form 26AS (goes to TRACES, which shows a disclaimer: ask the user before accepting it) | TDS and TCS for older years |
| Notices | Pending Actions → e-Proceedings / Worklist | Open notices bar ITR-U for that AY; a completed BMA assessment excludes FAST-DS |
| Form 67 filed | e-File → Income Tax Forms → View Filed Forms (Form 67, by AY) | Filing date and relief claimed: fill `form67.csv` |
| FAST-DS forms already filed | e-File → Income Tax Forms → View Filed Forms → Forms as per other Acts | Whether a Form 1 was already filed |

## 3. Reading and recording
- Prefer `get_page_text` and `read_page`; use screenshots only when the layout matters.
- AIS and FAI PDFs are protected with the PAN and date of birth. Ask the user to open them, or read the same data on screen instead.
- Record what you found in `01_inputs/ais/portal_notes.md`: screen, AY or CY, values and retrieval date. Mask PAN and account numbers. Put the foreign items into `02_data/staging/MAIN/ais_foreign.csv` and any Form 67 data into `02_data/staging/MAIN/form67.csv`; `scripts/merge_staging.py` merges them with the extraction units' files.
- The FAI report is incomplete: it starts around CY 2022 and can lag by a year. Declare from the user's complete records and reconcile FAI to them.

## 4. Downloads
Ask first, naming the file and where it comes from (for example: "Download the ITR-2 JSON for AY 2023-24 from View Filed Returns?"). Save it to `01_inputs/` and add it to the coverage table.
