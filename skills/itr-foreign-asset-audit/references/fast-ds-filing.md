# FAST-DS filing: Form 1 package, portal, payment, Forms 2–4

Use only after Phase 5, once the user has chosen FAST-DS. The portal details below are as reported by users in Oct–Nov 2026. Re-check every label on screen.

Safety: the user signs in, attaches files, e-verifies and pays. Ask before filling each part of Form 1 with their data. Stop at Preview.

## 1. What goes in Form 1
- **Part B, type of declaration (tick all that apply):**
  1. undisclosed asset outside India (Category A);
  2. undisclosed foreign income (Category A);
  3. asset acquired while non-resident or RNOR, not declared (Category B);
  4. asset acquired from income offered to tax, not declared in the Schedule (Category B).
- **Annexures:** A1 bank account · A2 immovable property · A3 jewellery/bullion · A4 artistic work · A5 shares and securities · A6 other · I1 income (types 1–2 only).
- **Scope of Category B:** only assets left out of a return **furnished before 16-Aug-2026**. Exclude:
  - lots first reportable in a return not yet due (with the calendar-year rule, lots acquired 1-Jan-2026 to 31-Mar-2026 belong in the AY 2027-28 Schedule FA);
  - omissions only in a return filed on or after 16-Aug-2026 (for AY 2026-27, fix those with a revised return instead).
- **One row per asset, reported once:** give the earliest previous year of acquisition and the FMV on 31-3-2026 (Q93). For shares, group lots by previous year of acquisition and category.
- **Sold lots** (Rule 3(2)): value = higher of cost and sale price; valuation date = sale date.
- **Income rows (I1):** one per previous year × income type (dividend, interest, short-term gain, long-term gain), country, residential status, INR amount.

## 2. Computation basis (state it in the statement)
- **Shares:** higher of cost in USD and quantity × average of the day's high and low on 31-3-2026 in USD, then × ₹94.6543 (Rule 3(1)(c), Rule 3(4), FAQ Q55). Use `scripts/quoted_share_fmv.py` with cost_usd.
- **Income:** gross amounts (no foreign tax credit, Q87) in USD × ₹94.6543 (FAQ Q55 applies the rate to "asset/income"). If a CA prefers Rule 115 rates for income, record the reasoning and the extra risk in the review log; the 20% tolerance doesn't cover income.
- **Fractional shares:** exact quantity (Q73). If the portal field rejects decimals, don't round down. Round up and state the exact quantity in the description, or ask the e-filing helpdesk; record what you did.
- **Rule 3(3):** reduce income by any amount reinvested in a declared asset, and an old asset by proceeds reinvested in a new one.

## 3. Computation statement (PDF, uploaded in both ZIPs)
Sections:
1. Declarant (name; PAN masked except for the copy that's uploaded); residential status by year; foreign accounts.
2. Background: employer, plans, years, and why each item is declared (ground under s.132; s.140 exclusions don't apply).
3. Summary table: Part B type, category, item, amount; cap tests.
4. Amount payable: 60% × Category A + ₹1 lakh fee.
5. Basis of computation: as in §2, with rule and FAQ references.
6. Annexures: A, income items; B, shares held on 31-3-2026 by group; C, lots sold before 31-3-2026; D, documents relied on, with the ZIP each is in.
7. Declaration, place and date.

No internal notes or review comments go in the uploaded statement.

## 4. Evidence pack (each upload is a PDF or ZIP of 5 MB or less)
| # | File | In |
|---|---|---|
| 01 | Computation statement | Income ZIP, asset ZIP |
| 02 | Holding statement at 31-3-2026 and year-end statements | Asset ZIP |
| 03 | Vest, ESPP and DRIP confirmations; transaction summaries | Asset ZIP (and the income ZIP for dividends) |
| 04 | Form 12BA / Form 16 for each vest year (shows the perquisite was taxed: Category B) | Asset ZIP |
| 05 | Form 1042-S and dividend history | Income ZIP |
| 06 | AIS Foreign Assets Information | Income ZIP |
| 07 | 31-3-2026 high/low price evidence and the USD rate source, with retrieval date | Asset ZIP |
| 08 | Sale confirmations for lots sold before 31-3-2026 | Asset ZIP |

`scripts/compress_pdf.py` merges and compresses PDFs: with pymupdf if it loads (Windows Application Control can block it), otherwise with pypdf, which can't shrink scanned images. If a file is still too large, ask the user to print it to PDF at a lower quality, or split it.

## 5. Form 1 on the portal (as observed; re-check)
- Path: e-File → Income Tax Forms → File Income Tax Forms → tab "Forms as per other Acts" → "Foreign Assets of Small Taxpayers Disclosure Scheme 2026 (Form 1 of FADS 2026)" → File Now → Online, Original → Continue → Let's Get Started.
- Drafts save per section. The portal allows one session at a time.
- Part A is pre-filled. Part B has four checkboxes; changing them can delete annexure data.
- Annexures: answer Yes/No for each, then + Add Details per row. "Aggregate value as per Rule 3" adds up automatically.
- Dates are picked with the calendar control (typing is blocked), up to 31-Mar-2026. Multi-date groups: 31-Dec of the acquisition year, with "various dates" in the description.
- Text fields reject `< > &`.
- Attachments: "Attach supporting documents" (I1) and "Attach valuation report" (A5, mandatory). The user attaches the files.
- Parts C and D are read-only: check 4(iii) ≤ ₹1 crore, 4(vi) ≤ ₹5 crore, item 5 = 60% of 4(iii), item 6 = ₹1 lakh or nil, item 7 = total.
- Verification: place → Save → **Preview**. Stop here. The user re-reads it and e-verifies (Aadhaar OTP, EVC or DSC).
- Afterwards, the acknowledgement and filed form are under View Filed Forms → Forms as per other Acts.

## 6. After filing
- **Form 2** arrives within 1 month from the end of the filing month. Check every row against the computation. Raise a grievance for apparent errors, but the payment clock keeps running (Q91). No further Form 1 after Form 2 (Q84).
- **Payment deadlines:** `python scripts/fastds_payable.py --form2-date YYYY-MM-DD --payable <amount>`. Pay within 2 months from the end of the month Form 2 is received; up to 2 more months at 1% per month or part; then the declaration is void.
- **Paying (the user pays):** e-Pay Tax → Income-tax Act, 1961 → New Payment → "Foreign Assets of Small Taxpayers Disclosure Scheme, 2026 (ITNS 289)". AY 2026-27; minor head 116 for individuals (as observed; verify on screen). Split the amount into (a) Tax (Category A amount), (b) Fee (₹1 lakh) and (c) Interest. A wrong minor head can't be corrected. Keep the BSR code, challan number, date and amount, and never pay twice; check Payment History first.
- **Form 3** (once only, after full payment shows on the portal): Part B is pre-filled from Form 2, and Part C lists the challans, whose total must match. Opening it before paying shows "Outstanding Amount Mismatch", which is expected.
- **Form 4** (certificate of validity and immunity) follows. Archive Forms 1–4, challans, the computation and the ZIPs permanently.
- **From now on,** every return carries Schedule FA, the foreign income, FSI, TR and Form 67.
