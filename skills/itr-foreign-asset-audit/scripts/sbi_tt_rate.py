#!/usr/bin/env python3
"""Look up SBI TT buying rates (USD/INR) for Rule 115 conversions in returns.

Rule 115 dates (re-confirm in Phase 0):
  --rule month-before (default): dividends and capital gains — last day of the
      month before the month of receipt / transfer
  --rule fy-end: other-sources interest — last day of the previous year (31 March)
When no rate was published on that day, the nearest earlier rate (up to 15
days back) is used and reported.

Rate source: a CSV with a date column (DATE/date) and a TT buying column
(TT BUY/tt_buy/usd_inr). Without --csv, the public archive of SBI's published
reference rates is downloaded:
  https://raw.githubusercontent.com/sahilgupta/sbi-fx-ratekeeper/main/csv_files/SBI_REFERENCE_RATES_USD.csv
It only goes back a few years. For older years, pass your own CSV (SBI's
archive, a CA's rate table, or RBI reference rates as a labelled proxy) and
record the source in fx_rates.csv.

FAST-DS values don't use these rates: FAST-DS converts at Rs 94.6543 per USD
(CBDT FAQ Q55).

Usage
  python sbi_tt_rate.py 2024-06-13 2025-03-13
  python sbi_tt_rate.py --rule fy-end 2023-12-29
  python sbi_tt_rate.py --csv rates.csv --in items.csv --out items_inr.csv
      (items.csv needs date and amount_usd columns; other columns are kept)
"""
import argparse
import csv
import datetime as dt
import io
import sys
import urllib.request

PUBLIC_CSV = ("https://raw.githubusercontent.com/sahilgupta/sbi-fx-ratekeeper/main/"
              "csv_files/SBI_REFERENCE_RATES_USD.csv")
DATE_COLUMNS = ("DATE", "Date", "date")
RATE_COLUMNS = ("TT BUY", "TT_BUY", "tt_buy", "usd_inr")
MAX_LOOKBACK_DAYS = 15


def parse_table(text):
    table = {}
    for row in csv.DictReader(io.StringIO(text)):
        raw_date = next((row[c] for c in DATE_COLUMNS if row.get(c)), "")
        raw_rate = next((row[c] for c in RATE_COLUMNS if row.get(c)), "")
        try:
            day = dt.date.fromisoformat(raw_date.strip()[:10])
            rate = float(raw_rate)
        except ValueError:
            continue
        if rate > 0:
            table[day] = rate
    return table


def load_table(path):
    if path:
        with open(path, encoding="utf-8-sig") as fh:
            text = fh.read()
    else:
        with urllib.request.urlopen(PUBLIC_CSV, timeout=30) as resp:
            text = resp.read().decode("utf-8")
    table = parse_table(text)
    if not table:
        sys.exit("No rates found: the CSV needs a date column and a TT buying column.")
    return table


def rule_date(day, rule):
    if rule == "fy-end":
        start = day.year if day.month >= 4 else day.year - 1
        return dt.date(start + 1, 3, 31)
    return day.replace(day=1) - dt.timedelta(days=1)


def rate_for(table, wanted):
    for back in range(MAX_LOOKBACK_DAYS + 1):
        day = wanted - dt.timedelta(days=back)
        if day in table:
            return day, table[day]
    return None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dates", nargs="*", help="income or transfer dates, YYYY-MM-DD")
    ap.add_argument("--rule", choices=["month-before", "fy-end"], default="month-before")
    ap.add_argument("--csv", help="local rate table instead of the public archive")
    ap.add_argument("--in", dest="items", help="CSV of items with date and amount_usd")
    ap.add_argument("--out", help="where to write the items with rates and INR amounts")
    a = ap.parse_args()
    table = load_table(a.csv)
    first, last = min(table), max(table)
    print(f"Rate table covers {first} to {last} ({len(table)} days)", file=sys.stderr)

    if a.items:
        with open(a.items, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        for row in rows:
            wanted = rule_date(dt.date.fromisoformat(row["date"][:10]), a.rule)
            used, rate = rate_for(table, wanted)
            row["rule_date"] = wanted.isoformat()
            row["rate_date_used"] = used.isoformat() if used else ""
            row["sbi_tt_buy"] = rate if rate else ""
            row["amount_inr"] = round(float(row["amount_usd"]) * rate, 2) if rate else ""
        sink = open(a.out, "w", encoding="utf-8", newline="") if a.out else sys.stdout
        writer = csv.DictWriter(sink, fieldnames=list(rows[0].keys()) if rows else ["date"])
        writer.writeheader()
        writer.writerows(rows)
        if a.out:
            sink.close()
        return

    for text in a.dates:
        wanted = rule_date(dt.date.fromisoformat(text), a.rule)
        used, rate = rate_for(table, wanted)
        if rate is None:
            print(f"{text}: no rate within {MAX_LOOKBACK_DAYS} days before {wanted} (table {first}..{last})")
        else:
            note = "" if used == wanted else f" (none published on {wanted}; used {used})"
            print(f"{text}: rule date {wanted}, SBI TT buying {rate}{note}")


if __name__ == "__main__":
    main()
