#!/usr/bin/env python3
"""Compare the cost of fixing unreported foreign income: FAST-DS Category A vs
an updated return (ITR-U) vs a revised return (AY 2026-27 only).

Usage
  python remedy_compare.py --gaps 03_audit/income_gaps.csv --out 04_remedy
      [--filing-date 2026-12-20] [--slab-rate 0.30] [--surcharge 0.0] [--cess 0.04]
      [--revised-fee 5000] [--fastds-fx 94.6543]

Input: income_gaps.csv from build_audit.py (columns ay, type, date, amount_usd,
amount_inr_rule115, foreign_tax_usd, foreign_tax_inr, lot_id, funded_lot_id,
fastds_ground, note).

Model (estimates; check against Phase 0 and with a CA):
  * FAST-DS Category A = 60% of amount_usd x 94.6543 (FAQ Q55; no FTC, Q87).
    Alternative shown: 60% of the Rule 115 INR amount (conflicts with Q55).
  * Tax = amount_inr x rate x (1 + surcharge) x (1 + cess). Rate: slab rate for
    dividends, interest and STCG; 20% for LTCG before 23-7-2024 (indexation not
    applied, so this overstates); 12.5% after.
  * FTC = min(foreign tax, tax) for dividends/interest (needs Form 67).
  * Interest ~ s.234B: 1% per month or part on (tax - FTC) from 1 April of the
    AY to the filing month. s.234A/234C ignored.
  * ITR-U (AY 2022-23 to 2025-26, within 48 months of the end of the AY):
    additional tax 25% / 50% / 60% / 70% of (tax - FTC + interest) for filing
    within 12 / 24 / 36 / 48 months. Bars under s.139(8A) are NOT checked here.
  * Revised return (AY 2026-27, by 31-3-2027): tax - FTC + interest, plus
    --revised-fee once per AY if filed after 31-12-2026 (verify the fee).
Standard library only. Not legal or tax advice.
"""
import argparse
import calendar
import csv
import datetime as dt
import os
from collections import OrderedDict

ITRU_FIRST_AY, ITRU_LAST_AY, REVISED_AY = "2022-23", "2025-26", "2026-27"
REVISED_LAST_DATE = dt.date(2027, 3, 31)
LATE_FEE_AFTER = dt.date(2026, 12, 31)


def num(s, default=0.0):
    s = (s or "").strip().replace(",", "")
    return default if s == "" else float(s)


def add_months(day, n):
    y = day.year + (day.month - 1 + n) // 12
    m = (day.month - 1 + n) % 12 + 1
    return dt.date(y, m, min(day.day, calendar.monthrange(y, m)[1]))


def months_or_part(start, end):
    """Months or part of a month from start (first day of a month) to end."""
    if end < start:
        return 0
    return (end.year - start.year) * 12 + (end.month - start.month) + 1


def months_after(anchor, end):
    """Smallest n with anchor + n months >= end."""
    n = 0
    while add_months(anchor, n) < end:
        n += 1
    return n


def inr(x):
    if x is None:
        return "n/a"
    s = str(int(round(abs(x))))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if x < 0 else "") + "₹" + s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gaps", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--filing-date", default=dt.date.today().isoformat(), help="planned filing date YYYY-MM-DD")
    ap.add_argument("--slab-rate", type=float, default=0.30, help="marginal slab rate before surcharge/cess")
    ap.add_argument("--surcharge", type=float, default=0.0, help="surcharge as a fraction, e.g. 0.10")
    ap.add_argument("--cess", type=float, default=0.04)
    ap.add_argument("--revised-fee", type=float, default=5000.0, help="fee for a revised return after 31-12-2026")
    ap.add_argument("--fastds-fx", type=float, default=94.6543)
    a = ap.parse_args()
    filing = dt.date.fromisoformat(a.filing_date)
    uplift = (1 + a.surcharge) * (1 + a.cess)

    with open(a.gaps, encoding="utf-8-sig", newline="") as fh:
        items = list(csv.DictReader(fh))
    rows, by_ay = [], OrderedDict()
    for it in items:
        ay, typ = it["ay"], it["type"]
        usd, amt_inr = num(it.get("amount_usd")), num(it.get("amount_inr_rule115"), None)
        ftax_inr = num(it.get("foreign_tax_inr"))
        cat_a = 0.60 * usd * a.fastds_fx
        cat_a_alt = None if amt_inr is None else 0.60 * amt_inr
        fastds_ok = not (it.get("fastds_ground") or "").startswith("none")
        if typ.startswith("ltcg_pre"):
            rate = 0.20
        elif typ.startswith("ltcg_post"):
            rate = 0.125
        else:
            rate = a.slab_rate
        tax = None if amt_inr is None else amt_inr * rate * uplift
        ftc = 0.0 if tax is None or typ not in ("dividend", "interest") else min(ftax_inr, tax)
        net = None if tax is None else tax - ftc
        ay_start = dt.date(int(ay[:4]), 4, 1)
        ay_end = dt.date(int(ay[:4]) + 1, 3, 31)
        interest = None if net is None else net * 0.01 * months_or_part(ay_start, filing)
        route, route_cost, note = "", None, ""
        if ay == REVISED_AY:
            if filing <= REVISED_LAST_DATE and net is not None:
                route, route_cost = "revised return", net + interest
                note = "fee once per AY if after 31-12-2026" if filing > LATE_FEE_AFTER else ""
        elif ITRU_FIRST_AY <= ay <= ITRU_LAST_AY and net is not None:
            elapsed = months_after(ay_end, filing)
            if elapsed <= 48:
                band = 0.25 if elapsed <= 12 else 0.50 if elapsed <= 24 else 0.60 if elapsed <= 36 else 0.70
                route = f"ITR-U (+{int(band * 100)}%)"
                route_cost = (net + interest) * (1 + band)
                note = "check s.139(8A) bars; Form 67 for FTC"
        if not route:
            note = "no return-based route open" if ay < ITRU_FIRST_AY else note
        options = []
        if fastds_ok:
            options.append(("FAST-DS Category A", cat_a))
        if route_cost is not None:
            options.append((route, route_cost))
        best = min(options, key=lambda o: o[1]) if options else ("none available", None)
        if it.get("funded_lot_id"):
            note = (note + "; " if note else "") + (
                f"this income bought lot {it['funded_lot_id']}: regularising it first can move that lot "
                "from Category A to B; if the lot stays in A, Rule 3(3) reduces this income by the amount "
                "invested, so don't count both")
        rows.append(dict(ay=ay, type=typ, date=it.get("date", ""), amount_usd=usd, amount_inr_rule115=amt_inr,
                         foreign_tax_inr=ftax_inr, fastds_cat_a_q55=cat_a if fastds_ok else None,
                         fastds_cat_a_rule115_alt=cat_a_alt if fastds_ok else None, tax=tax, ftc=ftc,
                         interest=interest, return_route=route, return_route_cost=route_cost,
                         cheapest=best[0], note=note))
        agg = by_ay.setdefault(ay, dict(items=0, usd=0.0, cat_a=0.0, route="", route_cost=0.0,
                                        route_ok=True, fastds_ok=fastds_ok))
        agg["items"] += 1
        agg["usd"] += usd
        agg["cat_a"] += cat_a
        agg["route"] = route or agg["route"]
        if route_cost is None:
            agg["route_ok"] = False
        else:
            agg["route_cost"] += route_cost

    os.makedirs(a.out, exist_ok=True)
    fields = list(rows[0].keys()) if rows else ["ay"]
    with open(os.path.join(a.out, "remedy_compare.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.2f}" if isinstance(v, float) else ("" if v is None else v)) for k, v in r.items()})

    lines = ["# Remedy comparison for unreported income (estimates)", "",
             f"Filing date assumed {filing:%d-%b-%Y}; slab {a.slab_rate:.0%}, surcharge {a.surcharge:.0%}, "
             f"cess {a.cess:.0%}; FAST-DS at ₹{a.fastds_fx}. Not legal or tax advice.", "",
             "| AY | Items | USD | FAST-DS Cat A | Return route | Route cost | Cheaper |",
             "|---|---|---|---|---|---|---|"]
    for ay, g in by_ay.items():
        route_cost = g["route_cost"] if g["route"] and g["route_ok"] else None
        if ay == REVISED_AY and route_cost is not None and filing > LATE_FEE_AFTER:
            route_cost += a.revised_fee
        cat_a = g["cat_a"] if g["fastds_ok"] else None
        options = [(n, c) for n, c in (("FAST-DS", cat_a), (g["route"] or "-", route_cost)) if c is not None]
        best = min(options, key=lambda o: o[1])[0] if options else "none available"
        lines.append(f"| {ay} | {g['items']} | {g['usd']:.2f} | {inr(cat_a) if cat_a is not None else 'n/a'} | "
                     f"{g['route'] or 'closed'} | {inr(route_cost)} | {best} |")
    lines += ["", "Notes:",
              "- FAST-DS isn't available for a year whose return was filed on or after 16-8-2026; use a revised "
              "return for AY 2026-27.",
              "- ITR-U is barred in listed cases (s.139(8A)), possibly including after treaty information was "
              "communicated to you. Confirm with a CA before choosing it.",
              "- ITR-U gives no Black Money Act immunity for Schedule FA omissions: pair it with FAST-DS Category B.",
              "- File and pay any ITR-U or revised return before Form 1, so the income counts as offered to tax."]
    with open(os.path.join(a.out, "remedy_compare.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"Compared {len(rows)} item(s) across {len(by_ay)} AY(s). See {a.out}/remedy_compare.md")


if __name__ == "__main__":
    main()
