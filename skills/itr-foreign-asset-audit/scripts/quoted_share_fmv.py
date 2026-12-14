#!/usr/bin/env python3
"""Rule 3(1)(c) value of quoted shares for FAST-DS 2026.

For each group of shares:
    FMV (USD) = max(cost in USD, quantity x average of the day's high and low on 31-3-2026)
    FMV (INR) = FMV (USD) x 94.6543   (RBI reference rate of 30-3-2026; none was
                                       published on 31-3-2026 — CBDT FAQ Q55)
Cost and market value are compared in USD and only then converted (Rule 3(4);
the FAQ examples Q79-Q80 do the same). A historical INR cost compared with
today's INR market value would understate the FMV of any lot trading below
its vest price.

Take the high and low from the exchange's own historical data for 31-3-2026
(or the nearest earlier trading day, FAQ Q25) and keep that page as evidence.

Usage
  python quoted_share_fmv.py --high 335.10 --low 325.40 --groups fastds_groups_B.csv

groups CSV columns: label, quantity, cost_usd  (build_audit.py writes these files)
  Fractional quantities are fine (FAQ Q73).
"""
import argparse
import csv
import sys

USD_INR = 94.6543


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--high", type=float, required=True, help="day's high on 31-3-2026, USD")
    ap.add_argument("--low", type=float, required=True, help="day's low on 31-3-2026, USD")
    ap.add_argument("--groups", required=True, help="CSV with label, quantity, cost_usd")
    ap.add_argument("--fx", type=float, default=USD_INR, help="USD to INR rate (default 94.6543)")
    a = ap.parse_args()
    if a.low > a.high:
        sys.exit("--low is above --high")
    average = (a.high + a.low) / 2

    with open(a.groups, encoding="utf-8-sig", newline="") as fh:
        groups = list(csv.DictReader(fh))
    if not groups:
        sys.exit("The groups file is empty")
    if "cost_usd" not in groups[0]:
        sys.exit("The groups file needs a cost_usd column (compare cost and market in USD).")

    print(f"Average of high and low: USD {average:.4f}; conversion {a.fx}\n")
    print(f"{'group':<22}{'quantity':>12}{'market USD':>14}{'cost USD':>14}{'FMV USD':>14}{'FMV INR':>16}  basis")
    total_inr = 0.0
    for g in groups:
        quantity = float(g["quantity"])
        market = quantity * average
        cost = float(g["cost_usd"])
        fmv_usd = max(market, cost)
        fmv_inr = fmv_usd * a.fx
        total_inr += fmv_inr
        basis = "market" if market >= cost else "cost"
        print(f"{g['label']:<22}{quantity:>12.4f}{market:>14.2f}{cost:>14.2f}{fmv_usd:>14.2f}{round(fmv_inr):>16}  {basis}")
    print(f"\nTotal FMV under Rule 3: Rs {round(total_inr)}")


if __name__ == "__main__":
    main()
