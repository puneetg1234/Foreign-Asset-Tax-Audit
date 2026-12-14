#!/usr/bin/env python3
"""Year-by-year audit of foreign-asset disclosure and foreign-income reporting
for an Indian resident who holds US employer equity (RSU, ESPP, ESOP, DRIP or
bought shares) at a US broker.

Usage
  python build_audit.py --data 02_data --out 03_audit [--avg-price 330.00]
      [--tol 0.10] [--abs-tol 1000]

Inputs (CSV files in --data; headers in templates/, meanings in
references/input-guide.md): acquisitions.csv (required), sales.csv,
dividends.csv, interest.csv, perquisites.csv, residency.csv, fx_rates.csv,
prices_cy.csv, itr_reported.csv, itr_fa_entries.csv, form67.csv (Form 67
statements), ais_foreign.csv (AIS / TIS / Foreign Assets Information / 26AS).

Outputs (in --out):
  year_matrix.csv        one row per AY: expected vs reported, gaps
  gaps.csv               one row per gap with evidence and remedy candidates
  ais_reconciliation.csv what AIS/FAI reports vs the user's records
  lots.csv               every lot: funding, perquisite status, years held,
                         Schedule FA omissions, FAST-DS category hint
  sales_cg.csv           every sale piece: term, gain (INR at Rule 115 rates)
  holdings_by_cy.csv     shares per calendar year (start, in, out, max, end)
  income_gaps.csv        unreported income items, for remedy_compare.py
  fastds_groups_A.csv / fastds_groups_B.csv
                         lots held on 31-3-2026 that need declaring, grouped by
                         previous year of acquisition (quoted_share_fmv.py input)
  fastds_sold_lots.csv   lots sold before 31-3-2026 that need declaring (Rule 3(2))
  audit_summary.md       condensed tables to start the report from

--avg-price is the average of the day's high and low on 31-3-2026 in USD
(Rule 3(1)(c)); with it the script also values the FAST-DS declaration.

Standard library only. Working papers for review by the user and a Chartered
Accountant; not legal or tax advice.
"""
import argparse
import bisect
import calendar
import csv
import datetime as dt
import os
import sys
from collections import OrderedDict, defaultdict

VALUATION_DATE = dt.date(2026, 3, 31)
COMMENCEMENT = dt.date(2026, 8, 16)
FASTDS_USD_INR = 94.6543          # FAQ Q55: RBI reference rate of 30-3-2026
FBT_FYS = {"2007-08", "2008-09"}  # Fringe Benefit Tax on ESOP allotments
PERQ_FIRST_FY = "2009-10"         # perquisite taxation u/s 17(2)(vi)
FA_FIRST_AY = "2012-13"           # Schedule FA
BMA_DEBATED_AY = "2015-16"        # returns filed after BMA came into force
BMA_FIRST_AY = "2016-17"
FORM67_FIRST_AY = "2017-18"
FORM67_END_OF_AY_FIRST_AY = "2022-23"   # Rule 128(9) as amended from 1-4-2022 (verify)
CG24_FIRST_FY = "2016-17"         # unlisted shares long-term after 24 months
LTCG_RATE_CHANGE = dt.date(2024, 7, 23)
CARVEOUT20_FIRST_AY = "2025-26"   # BMA s.42/43 Rs 20 lakh carve-out from 1-10-2024
ITRU_FIRST_OPEN_AY = "2022-23"    # 48-month window, as at Dec-2026
LAST_AY = "2026-27"
CAT_A_CAP = 1_00_00_000
CAT_B_CAP = 5_00_00_000
CAT_B_FEE = 1_00_000
EQUITY_COMP = {"RSU", "ESPP", "ESOP"}
LOT_TYPES = EQUITY_COMP | {"DRIP", "BUY"}
EPS = 1e-9


# ---------------------------------------------------------------- helpers
def die(msg):
    sys.exit(f"build_audit: {msg}")


def pdate(s, what="date"):
    s = (s or "").strip()
    if not s:
        return None
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        die(f"bad {what} '{s}' (use YYYY-MM-DD)")


def num(s, default=0.0):
    s = (s or "").strip().replace(",", "")
    if s == "":
        return default
    try:
        return float(s)
    except ValueError:
        die(f"bad number '{s}'")


def fy_of(day):
    start = day.year if day.month >= 4 else day.year - 1
    return f"{start}-{str(start + 1)[-2:]}"


def fy_start(fy):
    return int(fy[:4])


def ay_of_fy(fy):
    s = fy_start(fy) + 1
    return f"{s}-{str(s + 1)[-2:]}"


def fy_of_ay(ay):
    s = int(ay[:4]) - 1
    return f"{s}-{str(s + 1)[-2:]}"


def next_label(label):
    s = int(label[:4]) + 1
    return f"{s}-{str(s + 1)[-2:]}"


def add_months(day, n):
    y = day.year + (day.month - 1 + n) // 12
    m = (day.month - 1 + n) % 12 + 1
    return dt.date(y, m, min(day.day, calendar.monthrange(y, m)[1]))


def month_end_before(day):
    return day.replace(day=1) - dt.timedelta(days=1)


def mul(*xs):
    out = 1.0
    for x in xs:
        if x is None:
            return None
        out *= x
    return out


def ssum(xs):
    """Sum that returns None if any element is None."""
    total = 0.0
    for x in xs:
        if x is None:
            return None
        total += x
    return total


def read_csv(path, required=False):
    if not os.path.exists(path):
        if required:
            die(f"missing {path}")
        return []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        lines = [ln for ln in fh if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines:
        return []
    return [{(k or "").strip(): (v or "").strip() for k, v in r.items()}
            for r in csv.DictReader(lines)]


def cell(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "Y" if v else "N"
    if isinstance(v, float):
        return f"{v:.2f}"
    if isinstance(v, dt.date):
        return v.isoformat()
    if isinstance(v, (list, tuple, set)):
        return "; ".join(str(x) for x in v)
    return str(v)


def write_csv(path, rows, fields):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: cell(r.get(k)) for k in fields})


def inr(x):
    if x is None:
        return "n/a"
    neg = x < 0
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
    return ("-" if neg else "") + "₹" + s


class FX:
    """USD/INR rates; lookups take the nearest earlier date within max_gap days."""

    def __init__(self, rows):
        pts = []
        for r in rows:
            day, rate = pdate(r.get("date"), "fx date"), num(r.get("usd_inr"), None)
            if day and rate:
                pts.append((day, rate))
        pts.sort()
        self.days = [p[0] for p in pts]
        self.rates = [p[1] for p in pts]
        self.missing = set()

    def at(self, day, max_gap=40):
        if day is None:
            return None
        i = bisect.bisect_right(self.days, day) - 1
        if i < 0 or (day - self.days[i]).days > max_gap:
            self.missing.add(day.isoformat())
            return None
        return self.rates[i]

    def rule115_month_before(self, day):      # dividends, capital gains
        return self.at(month_end_before(day))

    def fy_end(self, fy):                      # other-sources interest (verify)
        return self.at(dt.date(fy_start(fy) + 1, 3, 31))


# ---------------------------------------------------------------- loading
def load(data):
    p = lambda n: os.path.join(data, n)  # noqa: E731
    return {
        "residency": read_csv(p("residency.csv")),
        "acq": read_csv(p("acquisitions.csv"), required=True),
        "sales": read_csv(p("sales.csv")),
        "div": read_csv(p("dividends.csv")),
        "int": read_csv(p("interest.csv")),
        "perq": read_csv(p("perquisites.csv")),
        "fx": read_csv(p("fx_rates.csv")),
        "prices": read_csv(p("prices_cy.csv")),
        "itr": read_csv(p("itr_reported.csv")),
        "fa": read_csv(p("itr_fa_entries.csv")),
        "form67": read_csv(p("form67.csv")),
        "ais": read_csv(p("ais_foreign.csv")),
    }


def build_lots(rows, fx):
    lots = OrderedDict()
    for r in sorted(rows, key=lambda r: pdate(r.get("acq_date"), "acq_date") or dt.date.max):
        lid = r.get("lot_id") or f"L{len(lots) + 1:03d}"
        if lid in lots:
            die(f"duplicate lot_id {lid}")
        typ = (r.get("type") or "").upper()
        if typ not in LOT_TYPES:
            die(f"lot {lid}: type must be one of {sorted(LOT_TYPES)}")
        acq = pdate(r.get("acq_date"), "acq_date")
        if acq is None:
            die(f"lot {lid}: acq_date missing")
        shares = num(r.get("shares"))
        if shares <= 0:
            die(f"lot {lid}: shares must be > 0")
        fmv = num(r.get("fmv_usd"))
        paid = num(r.get("price_paid_usd"))
        cost_ps = num(r.get("cost_usd_override"), None)
        if cost_ps is None:
            cost_ps = fmv if typ in EQUITY_COMP else (paid or fmv)
        rate = fx.at(acq)
        perq_usd = shares * max(fmv - paid, 0.0) if typ in EQUITY_COMP else 0.0
        cost_inr = num(r.get("cost_inr_override"), None)
        if cost_inr is None:
            cost_inr = mul(shares, cost_ps, rate)
        lots[lid] = dict(
            lot_id=lid, type=typ, acq_date=acq, acq_fy=fy_of(acq), shares=shares,
            fmv_usd=fmv, price_paid_usd=paid, cost_usd_ps=cost_ps, cost_usd=shares * cost_ps,
            cost_inr=cost_inr, perq_usd=perq_usd, perq_inr=mul(perq_usd, rate),
            remaining=shares, pieces=[], source=r.get("source", ""))
    return lots


def make_piece(sid, sday, lot, qty, gross, fees, stype, fx):
    months = 36 if fy_of(sday) < CG24_FIRST_FY else 24
    long_term = sday > add_months(lot["acq_date"], months)
    if long_term:
        term = "LTCG-20%-indexed" if sday < LTCG_RATE_CHANGE else "LTCG-12.5%"
    else:
        term = "STCG-slab"
    rate = fx.rule115_month_before(sday)
    proceeds_inr = mul(gross - fees, rate)
    cost_inr = None if lot["cost_inr"] is None else lot["cost_inr"] * qty / lot["shares"]
    gain_inr = None if (proceeds_inr is None or cost_inr is None) else proceeds_inr - cost_inr
    fy = fy_of(sday)
    return dict(
        sale_id=sid, sale_date=sday, fy=fy, ay=ay_of_fy(fy), lot_id=lot["lot_id"],
        lot_type=lot["type"], acq_date=lot["acq_date"], shares=qty, gross_usd=gross,
        fees_usd=fees, net_usd=gross - fees, cost_usd=qty * lot["cost_usd_ps"],
        gain_usd=gross - fees - qty * lot["cost_usd_ps"], holding_rule_months=months,
        term=term, rule115_rate=rate, proceeds_inr=proceeds_inr, cost_inr=cost_inr,
        gain_inr=gain_inr, sale_type=stype)


def allocate_sales(rows, lots, fx, warnings):
    pieces = []
    for r in sorted(rows, key=lambda r: pdate(r.get("sale_date"), "sale_date") or dt.date.max):
        sid = r.get("sale_id") or f"S{len(pieces) + 1:03d}"
        sday = pdate(r.get("sale_date"), "sale_date")
        qty = num(r.get("shares"))
        gross = num(r.get("proceeds_usd"))
        fees = num(r.get("fees_usd"))
        if sday is None or qty <= 0:
            die(f"sale {sid}: needs sale_date and shares > 0")
        lid = r.get("lot_id")
        if lid:
            if lid not in lots:
                die(f"sale {sid}: unknown lot_id {lid}")
            targets = [lots[lid]]
        else:
            targets = [l for l in lots.values() if l["acq_date"] <= sday]   # FIFO
        left = qty
        for lot in targets:
            if left <= EPS:
                break
            if lot["acq_date"] > sday:
                die(f"sale {sid} on {sday} is before lot {lot['lot_id']} was acquired")
            take = min(lot["remaining"], left)
            if take <= EPS:
                continue
            share = take / qty
            pc = make_piece(sid, sday, lot, take, gross * share, fees * share,
                            r.get("sale_type", ""), fx)
            lot["remaining"] -= take
            lot["pieces"].append(pc)
            pieces.append(pc)
            left -= take
        if left > 1e-6:
            warnings.append(f"Sale {sid} on {sday}: {left:g} shares not matched to any lot. "
                            "Check acquisitions.csv.")
    return pieces


def holdings_between(lots, start, end):
    """Shares at start, acquired, sold, max and end within [start, end], and lots held."""
    events, held, at_start = [], set(), 0.0
    for lot in lots.values():
        if lot["acq_date"] > end:
            continue
        if lot["acq_date"] < start:
            q0 = lot["shares"] - sum(p["shares"] for p in lot["pieces"] if p["sale_date"] < start)
            at_start += q0
            if q0 > EPS:
                held.add(lot["lot_id"])
        else:
            events.append((lot["acq_date"], 0, lot["shares"]))
            held.add(lot["lot_id"])
        for p in lot["pieces"]:
            if start <= p["sale_date"] <= end:
                events.append((p["sale_date"], 1, -p["shares"]))
    events.sort()                                  # acquisitions before sales on a day
    cur = mx = at_start
    acquired = sold = 0.0
    for _, _, q in events:
        cur += q
        if q > 0:
            acquired += q
        else:
            sold -= q
        mx = max(mx, cur)
    return dict(start=at_start, acquired=acquired, sold=sold, end=cur, max=mx,
                lots=sorted(held))


def norm_status(s):
    s = (s or "").strip().upper().replace(" ", "")
    if s in ("ROR", "RES", "RESIDENT", "R"):
        return "ROR"
    if s in ("RNOR", "NOR", "RESIDENTBUTNOTORDINARILYRESIDENT"):
        return "RNOR"
    if s in ("NR", "NRI", "NONRESIDENT", "NON-RESIDENT"):
        return "NR"
    return ""


def fa_period(ay, kind):
    fy = fy_of_ay(ay)
    s = fy_start(fy)
    if kind == "FY":
        return dt.date(s, 4, 1), dt.date(s + 1, 3, 31), f"FY {fy}"
    return dt.date(s, 1, 1), dt.date(s, 12, 31), f"CY {s}"


def is_gap(expected, reported, tol, abs_tol):
    if expected is None or expected <= abs_tol:
        return False
    return (expected - (reported or 0.0)) > max(abs_tol, tol * expected)


def bma_status(ay):
    if ay < BMA_DEBATED_AY:
        return "pre-BMA (no s.43 penalty)"
    if ay == BMA_DEBATED_AY:
        return "BMA debated (return filed after 1-7-2015)"
    return "BMA s.43 exposure"


def ground_for(itr):
    if not itr:
        return "unknown (no return data)"
    rt = (itr.get("return_type") or "").lower()
    if rt == "none":
        return "a (no return)"
    filed = pdate(itr.get("filed_on"), "filed_on")
    if filed is None:
        return "unknown (no filing date)"
    return "b (filed before 16-8-2026)" if filed < COMMENCEMENT else "none (filed on/after 16-8-2026)"


AIS_USD_FLOOR = 10.0      # ignore differences below USD 10 ...
AIS_INR_FLOOR = 1000.0    # ... or Rs 1,000


def reconcile_ais(rows, lots, pieces, divs, ints, cy_rows, prices, fx, tol):
    """Compare what AIS / TIS / FAI / 26AS report with the user's records.

    Returns (reconciliation rows, {ay: [(item, detail)]} for data-check gaps, accounts listed).
    FAI items are per calendar year (dividend, interest, gross_proceeds, balance) and are
    tied to the AY whose Schedule FA covers that calendar year. Remittance and TCS items
    are per FY and are compared with BUY lots acquired in that FY.
    """
    by_cy = defaultdict(lambda: defaultdict(float))
    for x in divs:
        by_cy[x["date"].year]["dividend"] += x["gross_usd"]
    for x in ints:
        by_cy[x["date"].year]["interest"] += x["gross_usd"]
    for p in pieces:
        by_cy[p["sale_date"].year]["gross_proceeds"] += p["gross_usd"]
    shares_end = {r["cy"]: r["shares_end"] for r in cy_rows}
    buys_by_fy = defaultdict(list)
    for lot in lots.values():
        if lot["type"] == "BUY":
            buys_by_fy[lot["acq_fy"]].append(lot)

    totals, accounts = defaultdict(float), set()
    for r in rows:
        info = (r.get("info_type") or "").strip().lower()
        period = (r.get("period") or "").strip()
        if not info or not period:
            continue
        ptype = (r.get("period_type") or ("CY" if len(period) == 4 else "FY")).strip().upper()
        currency = (r.get("currency") or "USD").strip().upper()
        source = (r.get("source") or "AIS").strip().upper()
        totals[(source, ptype, period, info, currency)] += num(r.get("amount"))
        inst, last4 = r.get("institution", ""), r.get("account_last4", "")
        if inst or last4:
            accounts.add(f"{inst or '?'} (account ending {last4 or '?'}) [{source}]")

    out, checks = [], defaultdict(list)
    for (source, ptype, period, info, currency), amount in sorted(totals.items()):
        rec, status, note, ay = None, "not compared", "", ""
        if ptype == "CY" and period.isdigit() and info in ("dividend", "interest", "gross_proceeds", "balance"):
            cy = int(period)
            ay = f"{cy + 1}-{str(cy + 2)[-2:]}"
            if info == "balance":
                price = num(prices[cy].get("closing_price_usd"), None) if cy in prices else None
                rec_usd = None if price is None else shares_end.get(cy, 0.0) * price
                note = "records = shares at 31 Dec x closing price (cash not included)"
            else:
                rec_usd = by_cy[cy][info]
            if rec_usd is not None and currency == "INR":
                rate = fx.at(dt.date(cy, 12, 31))
                rec = None if rate is None else rec_usd * rate
                note = (note + "; " if note else "") + "records converted at the 31 Dec rate (approximate)"
            elif currency == "USD":
                rec = rec_usd
            else:
                note = f"currency {currency} not compared"
            if rec is None:
                status = "can't compare (needs prices_cy.csv / fx_rates.csv, or USD/INR amounts)"
            else:
                floor = AIS_INR_FLOOR if currency == "INR" else AIS_USD_FLOOR
                diff = amount - rec
                if diff > max(floor, tol * max(abs(amount), abs(rec))):
                    status = "AIS higher: records may be missing"
                    checks[ay].append((f"{source} {info.replace('_', ' ')}, CY {cy}",
                                       f"{source} shows {currency} {amount:,.2f} vs records {currency} {rec:,.2f}: "
                                       "find the missing records (another account, a missed payment or holding)"))
                elif -diff > max(floor, tol * max(abs(amount), abs(rec))):
                    status = "AIS lower (FAI is often incomplete)"
                else:
                    status = "matches"
        elif info in ("foreign_remittance", "tcs_lrs") and ptype == "FY":
            ay = ay_of_fy(period)
            buys = buys_by_fy.get(period, [])
            rec = ssum(b["cost_inr"] for b in buys) if buys else 0.0
            if amount > 0 and not buys:
                status = "no foreign purchase in records"
                what = "foreign remittance" if info == "foreign_remittance" else "TCS on an LRS remittance"
                checks[ay].append((f"{source} {what}, FY {period}",
                                   f"{source} shows {currency} {amount:,.2f} but no BUY lot in FY {period}: confirm "
                                   "the purpose (investment: add the lot; gift, education or travel: note it)"))
            else:
                status = f"{len(buys)} BUY lot(s) in FY {period}"
        out.append(dict(source=source, period_type=ptype, period=period, info_type=info, currency=currency,
                        ais_amount=amount, records_amount=rec,
                        difference=None if rec is None else amount - rec, status=status, audit_ay=ay, note=note))
    return out, checks, sorted(accounts)


# ---------------------------------------------------------------- main audit
def run(args):
    data = load(args.data)
    warnings = []
    fx = FX(data["fx"])
    if not fx.days:
        warnings.append("No fx_rates.csv: INR comparisons are skipped. Add rates and rerun.")
    lots = build_lots(data["acq"], fx)
    pieces = allocate_sales(data["sales"], lots, fx, warnings)

    residency = {r["fy"]: norm_status(r.get("status")) for r in data["residency"] if r.get("fy")}
    itr_by_ay = {}
    for r in data["itr"]:
        if r.get("ay"):
            if r["ay"] in itr_by_ay:
                warnings.append(f"itr_reported.csv has two rows for AY {r['ay']}; using the last.")
            itr_by_ay[r["ay"]] = r
    perq_by_fy = {r["fy"]: num(r.get("esop_perq_inr")) for r in data["perq"] if r.get("fy")}
    prices = {int(r["cy"]): r for r in data["prices"] if r.get("cy")}
    fa_entries = defaultdict(int)
    for r in data["fa"]:
        if r.get("ay"):
            fa_entries[r["ay"]] += 1

    # income items
    divs = []
    for r in data["div"]:
        day = pdate(r.get("pay_date"), "pay_date")
        g, t = num(r.get("gross_usd")), num(r.get("tax_withheld_usd"))
        rate = fx.rule115_month_before(day)
        fy = fy_of(day)
        divs.append(dict(kind="dividend", date=day, fy=fy, ay=ay_of_fy(fy), gross_usd=g, tax_usd=t,
                         rate=rate, gross_inr=mul(g, rate), tax_inr=mul(t, rate),
                         reinvest_lot_id=r.get("reinvest_lot_id", "")))
    ints = []
    for r in data["int"]:
        day = pdate(r.get("date"), "interest date")
        g, t = num(r.get("gross_usd")), num(r.get("tax_withheld_usd"))
        fy = fy_of(day)
        rate = fx.fy_end(fy)
        ints.append(dict(kind="interest", date=day, fy=fy, ay=ay_of_fy(fy), gross_usd=g, tax_usd=t,
                         rate=rate, gross_inr=mul(g, rate), tax_inr=mul(t, rate)))
    for dv in divs:
        lid = dv["reinvest_lot_id"]
        if lid and lid not in lots:
            warnings.append(f"Dividend of {dv['date']} names unknown reinvest_lot_id {lid}.")

    # AY range
    first_dates = [l["acq_date"] for l in lots.values()] + [x["date"] for x in divs + ints]
    first_ay = ay_of_fy(fy_of(min(first_dates)))
    ays, a = [], first_ay
    while a <= LAST_AY:
        ays.append(a)
        a = next_label(a)

    # holdings by calendar year
    cy_rows = []
    for cy in range(int(first_ay[:4]) - 1, VALUATION_DATE.year + 1):
        end = dt.date(cy, 12, 31) if cy < VALUATION_DATE.year else VALUATION_DATE
        h = holdings_between(lots, dt.date(cy, 1, 1), end)
        cy_rows.append(dict(cy=cy, period_end=end, shares_start=h["start"], acquired=h["acquired"],
                            sold=h["sold"], shares_end=h["end"], shares_max=h["max"],
                            lots_held=h["lots"]))

    # perquisite status per FY
    perq_expected = defaultdict(float)
    perq_missing_fx = set()
    for lot in lots.values():
        if lot["type"] in EQUITY_COMP:
            if lot["perq_inr"] is None and lot["perq_usd"] > 0:
                perq_missing_fx.add(lot["acq_fy"])
            perq_expected[lot["acq_fy"]] += lot["perq_inr"] or 0.0
    perq_status = {}
    for fy in sorted(set(perq_expected) | set(l["acq_fy"] for l in lots.values())):
        if fy in FBT_FYS:
            perq_status[fy] = "FBT era"
        elif fy < "2007-08":
            perq_status[fy] = "pre-FBT"
        elif fy in perq_missing_fx:
            perq_status[fy] = "needs FX"
        elif perq_expected.get(fy, 0.0) <= args.abs_tol:
            perq_status[fy] = "none expected"
        elif fy not in perq_by_fy:
            perq_status[fy] = "12BA missing"
        elif is_gap(perq_expected[fy], perq_by_fy[fy], args.tol, args.abs_tol):
            perq_status[fy] = "untaxed" if perq_by_fy[fy] <= args.abs_tol else "partly taxed"
        else:
            perq_status[fy] = "taxed"

    # Form 67 statements by AY (the earliest filing date decides timing)
    form67_by_ay = {}
    for r in data["form67"]:
        ay67 = r.get("ay")
        if not ay67:
            continue
        g = form67_by_ay.setdefault(ay67, dict(rows=0, filed_on=None, relief=0.0, ftax=0.0, income=0.0))
        g["rows"] += 1
        filed = pdate(r.get("filed_on"), "form67 filed_on")
        if filed and (g["filed_on"] is None or filed < g["filed_on"]):
            g["filed_on"] = filed
        g["relief"] += num(r.get("relief_claimed_inr"))
        g["ftax"] += num(r.get("foreign_tax_inr"))
        g["income"] += num(r.get("foreign_income_inr"))

    # AIS / TIS / FAI / 26AS against the user's records
    ais_recon, ais_checks, ais_accounts = reconcile_ais(data["ais"], lots, pieces, divs, ints, cy_rows,
                                                        prices, fx, args.tol)
    for ay_x in sorted(set(ais_checks) - set(ays)):
        warnings.append(f"AIS items point to AY {ay_x}, outside the audited range; review them by hand.")

    # per-AY audit
    matrix, gaps, income_gaps = [], [], []
    div_status_by_ay = {}
    lot_fa_omitted = defaultdict(list)       # lot_id -> [(ay, ground)]
    for ay in ays:
        fy = fy_of_ay(ay)
        itr = itr_by_ay.get(ay)
        status = residency.get(fy) or norm_status(itr.get("residential_status") if itr else "")
        flags = []
        if not status:
            status = "ROR"
            flags.append("residency assumed ROR")
        ground = ground_for(itr)
        if not itr:
            flags.append("no return data in itr_reported.csv")

        period_kind = ((itr or {}).get("fa_period") or "CY").upper()
        p_start, p_end, p_label = fa_period(ay, period_kind)
        h = holdings_between(lots, p_start, min(p_end, VALUATION_DATE) if ay == LAST_AY else p_end)
        held = bool(h["lots"])
        fa_required = ay >= FA_FIRST_AY and status == "ROR"
        fa_filled = ((itr or {}).get("schedule_fa_filled") or "").upper()
        fa_gap = ""
        if fa_required and held and fa_filled != "Y":
            fa_gap = "FA-partial" if fa_filled == "PARTIAL" else "FA-omission"
            for lid in h["lots"]:
                lot_fa_omitted[lid].append((ay, ground))

        # values for carve-out and plausibility (calendar-year basis only)
        closing_inr = peak_inr = None
        cy = fy_start(fy)
        if period_kind != "FY" and cy in prices:
            pr = prices[cy]
            r_dec = fx.at(dt.date(cy, 12, 31))
            closing_inr = mul(h["end"], num(pr.get("closing_price_usd"), None), r_dec)
            peak_inr = mul(h["max"], num(pr.get("peak_price_usd"), None), r_dec)
        carve = ""
        if fa_gap:
            if ay >= CARVEOUT20_FIRST_AY:
                if peak_inr is None:
                    carve = "Rs 20 lakh carve-out: needs prices_cy.csv"
                elif peak_inr <= 20_00_000:
                    carve = "Rs 20 lakh carve-out may apply (peak <= 20 lakh)"
                else:
                    carve = "above Rs 20 lakh: no carve-out"
            elif ay >= BMA_DEBATED_AY:
                carve = "no carve-out for shares (Rs 5 lakh bank-only rule)"

        # income: dividends, interest, capital gains
        d_items = [x for x in divs if x["ay"] == ay]
        i_items = [x for x in ints if x["ay"] == ay]
        s_items = [p for p in pieces if p["ay"] == ay]
        div_exp = ssum(x["gross_inr"] for x in d_items)
        div_tax = ssum(x["tax_inr"] for x in d_items)
        int_exp = ssum(x["gross_inr"] for x in i_items)
        int_tax = ssum(x["tax_inr"] for x in i_items)
        cg_exp = ssum(p["gain_inr"] for p in s_items)
        cg_st = ssum(p["gain_inr"] for p in s_items if p["term"] == "STCG-slab")
        cg_lt = ssum(p["gain_inr"] for p in s_items if p["term"] != "STCG-slab")
        rep = lambda k: num((itr or {}).get(k), 0.0)  # noqa: E731
        div_rep = rep("os_foreign_dividend_inr")
        int_rep = rep("os_foreign_interest_inr")
        cg_rep_st, cg_rep_lt = rep("cg_foreign_stcg_inr"), rep("cg_foreign_ltcg_inr")
        cg_rep = cg_rep_st + cg_rep_lt
        ftc = rep("tr_ftc_claimed_inr")
        f67 = form67_by_ay.get(ay)
        form67 = "Y" if f67 else ((itr or {}).get("form67_filed") or "").upper()

        if d_items and div_exp is None:
            flags.append("dividends need FX")
        div_gap = is_gap(div_exp, div_rep, args.tol, args.abs_tol)
        int_gap = is_gap(int_exp, int_rep, args.tol, args.abs_tol)
        cg_gap = cg_exp is not None and cg_exp > args.abs_tol and is_gap(cg_exp, cg_rep, args.tol, args.abs_tol)
        if d_items:
            if div_exp is None:
                div_status_by_ay[ay] = "unknown"
            elif not div_gap:
                div_status_by_ay[ay] = "offered"
            else:
                div_status_by_ay[ay] = "not offered" if div_rep <= args.abs_tol else "partly offered"

        # perquisites for this FY
        p_stat = perq_status.get(fy, "")
        p_exp = perq_expected.get(fy) if fy in perq_expected else None
        p_rep = perq_by_fy.get(fy)

        ay_gaps = []

        def add_gap(gtype, item, exp, repd, detail, severity="high"):
            short = None if exp is None else exp - (repd or 0.0)
            gaps.append(dict(ay=ay, fy=fy, gap_type=gtype, item=item, severity=severity,
                             expected_inr=exp, reported_inr=repd, shortfall_inr=short,
                             detail=detail, remedy_candidates=remedy_candidates(ay, gtype, ground)))
            ay_gaps.append(gtype)

        if fa_gap:
            value_note = f"; closing value about {inr(closing_inr)}" if closing_inr is not None else ""
            add_gap(fa_gap, f"Schedule FA ({p_label})", None, None,
                    f"{len(h['lots'])} lot(s) held in {p_label} ({', '.join(h['lots'])}); "
                    f"schedule_fa_filled={fa_filled or 'blank'}{value_note}; {bma_status(ay)}; {carve}".rstrip("; "),
                    "high" if ay >= BMA_DEBATED_AY else "medium")
        if div_gap:
            add_gap("income-omission", "US dividends", div_exp, div_rep,
                    f"{len(d_items)} payment(s), gross USD {sum(x['gross_usd'] for x in d_items):.2f}, "
                    f"US tax withheld USD {sum(x['tax_usd'] for x in d_items):.2f}")
        if int_gap:
            add_gap("income-omission", "Foreign interest", int_exp, int_rep,
                    f"{len(i_items)} item(s), gross USD {sum(x['gross_usd'] for x in i_items):.2f}", "medium")
        if cg_gap:
            add_gap("income-omission", "Capital gains on US shares", cg_exp, cg_rep,
                    f"{len(s_items)} sale piece(s); expected STCG {inr(cg_st)}, LTCG {inr(cg_lt)}")
        elif s_items and cg_exp is not None and cg_rep and (
                abs((cg_st or 0) - cg_rep_st) > max(args.abs_tol, args.tol * abs(cg_exp or 1))):
            add_gap("misreporting", "Capital gains term split", cg_exp, cg_rep,
                    f"expected STCG {inr(cg_st)} / LTCG {inr(cg_lt)} vs reported "
                    f"{inr(cg_rep_st)} / {inr(cg_rep_lt)}", "low")
        if p_stat in ("untaxed", "partly taxed"):
            add_gap("perquisite-gap", "RSU/ESPP perquisite (Form 12BA)", p_exp, p_rep,
                    f"vests/purchases in FY {fy} expected {inr(p_exp)} vs 12BA {inr(p_rep)}")
        elif p_stat == "12BA missing":
            flags.append(f"Form 12BA for FY {fy} missing: perquisite not verified")
        elif p_stat == "FBT era":
            flags.append("FBT era: employer paid FBT on allotments (no 12BA perquisite expected)")

        withheld = ssum([div_tax or 0.0, int_tax or 0.0])
        if ftc > 0 and withheld is not None and ftc > withheld * 1.05 + 100:
            add_gap("misreporting", "FTC exceeds US tax withheld", withheld, ftc,
                    f"claimed {inr(ftc)} vs withheld {inr(withheld)}", "medium")
        if ftc > 0 and ay >= FORM67_FIRST_AY and form67 != "Y":
            add_gap("misreporting", "FTC claimed without Form 67", None, ftc,
                    f"Form 67 flag = {form67 or 'blank'} (Rule 128)", "medium")
        if withheld and withheld > args.abs_tol and ftc <= 0 and div_rep > 0:
            add_gap("missed-relief", "FTC not claimed", withheld, 0.0,
                    "US tax was withheld but no FTC was claimed", "low")
        if f67:
            itr_filed = pdate((itr or {}).get("filed_on"), "filed_on")
            if ftc > 0 and abs(f67["relief"] - ftc) > max(100.0, 0.05 * max(f67["relief"], ftc)):
                add_gap("misreporting", "Form 67 relief differs from Schedule TR", f67["relief"], ftc,
                        f"Form 67 relief {inr(f67['relief'])} vs TR claim {inr(ftc)}", "low")
            if ftc <= 0 and f67["relief"] > 0:
                add_gap("misreporting", "Form 67 filed but no relief in Schedule TR", f67["relief"], 0.0,
                        "relief claimed in Form 67 isn't in the return", "low")
            if withheld is not None and f67["ftax"] > withheld * 1.05 + 100:
                add_gap("misreporting", "Form 67 foreign tax exceeds US tax withheld", withheld, f67["ftax"],
                        f"Form 67 foreign tax {inr(f67['ftax'])} vs withheld per records {inr(withheld)}", "medium")
            if f67["filed_on"]:
                if ay >= FORM67_END_OF_AY_FIRST_AY:
                    deadline = dt.date(int(ay[:4]) + 1, 3, 31)
                    if f67["filed_on"] > deadline:
                        add_gap("misreporting", "Form 67 filed after the end of the AY", None, None,
                                f"filed {f67['filed_on']}; Rule 128(9) as amended from 1-4-2022 allows until "
                                f"{deadline} when the return was filed in time (verify)", "medium")
                elif itr_filed and f67["filed_on"] > itr_filed:
                    add_gap("misreporting", "Form 67 filed after the return", None, None,
                            f"Form 67 {f67['filed_on']} vs return {itr_filed}; before 1-4-2022 it was due by "
                            "the return's due date (check that year's due date)", "low")
        for item, detail in ais_checks.get(ay, []):
            add_gap("data-check", item, None, None, detail, "medium")
        if fa_required and not held and fa_filled == "Y":
            flags.append("Schedule FA filled although no holding found in the period: check data")

        # income items for remedy_compare.py
        def push_income(items, kind, exp, repd, gap_flag):
            if not gap_flag or exp is None:
                return
            frac = max(0.0, min(1.0, (exp - (repd or 0.0)) / exp)) if exp else 1.0
            for x in items:
                if kind == "cg":
                    typ = "stcg" if x["term"] == "STCG-slab" else (
                        "ltcg_pre_2024-07-23" if x["term"].startswith("LTCG-20") else "ltcg_post_2024-07-23")
                    if (x["gain_inr"] or 0) <= 0:
                        continue
                    income_gaps.append(dict(
                        ay=ay, type=typ, date=x["sale_date"], amount_usd=max(x["gain_usd"], 0.0) * frac,
                        amount_inr_rule115=x["gain_inr"] * frac, foreign_tax_usd=0.0, foreign_tax_inr=0.0,
                        lot_id=x["lot_id"], funded_lot_id="", fastds_ground=ground,
                        note=f"sale {x['sale_id']}" + (" (partly reported)" if frac < 1 else "")))
                else:
                    income_gaps.append(dict(
                        ay=ay, type=kind, date=x["date"], amount_usd=x["gross_usd"] * frac,
                        amount_inr_rule115=mul(x["gross_inr"], frac), foreign_tax_usd=x["tax_usd"] * frac,
                        foreign_tax_inr=mul(x["tax_inr"], frac), lot_id="",
                        funded_lot_id=x.get("reinvest_lot_id", ""), fastds_ground=ground,
                        note="partly reported" if frac < 1 else ""))

        push_income(d_items, "dividend", div_exp, div_rep, div_gap)
        push_income(i_items, "interest", int_exp, int_rep, int_gap)
        push_income(s_items, "cg", cg_exp, cg_rep, cg_gap)

        matrix.append(dict(
            ay=ay, fy=fy, residency=status, form=(itr or {}).get("form", ""),
            filed_on=(itr or {}).get("filed_on", ""), return_type=(itr or {}).get("return_type", ""),
            fastds_ground=ground, fa_required=fa_required, fa_period=p_label,
            shares_max=h["max"], shares_end=h["end"], lots_held=h["lots"], fa_filled=fa_filled,
            fa_entries=fa_entries.get(ay, ""), fa_gap=fa_gap, bma=bma_status(ay) if fa_gap else "",
            carve_out=carve, closing_value_inr=closing_inr, peak_value_inr=peak_inr,
            fa_reported_peak_inr=(itr or {}).get("fa_reported_peak_inr", ""),
            div_expected_inr=div_exp, div_reported_inr=div_rep if itr else None,
            int_expected_inr=int_exp, int_reported_inr=int_rep if itr else None,
            cg_expected_inr=cg_exp, cg_expected_st_inr=cg_st, cg_expected_lt_inr=cg_lt,
            cg_reported_inr=cg_rep if itr else None, perq_status=p_stat, perq_expected_inr=p_exp,
            perq_reported_inr=p_rep, us_tax_withheld_inr=withheld, ftc_claimed_inr=ftc if itr else None,
            form67=form67, form67_filed_on=f67["filed_on"] if f67 else "",
            form67_relief_inr=f67["relief"] if f67 else None, gaps=sorted(set(ay_gaps)), flags=flags))

    # ------------------------------------------------------------ lots and FAST-DS
    lot_rows, groups, sold_rows = [], defaultdict(lambda: dict(quantity=0.0, cost_usd=0.0, lots=[])), []
    div_by_lot = {dv["reinvest_lot_id"]: dv for dv in divs if dv["reinvest_lot_id"]}
    for lot in lots.values():
        res = residency.get(lot["acq_fy"], "ROR")
        omitted = lot_fa_omitted.get(lot["lot_id"], [])
        fastds_ays = [a for a, g in omitted if g.startswith("b") or g.startswith("a")]
        revise_ays = [a for a, g in omitted if g.startswith("none")]
        unknown_ays = [a for a, g in omitted if g.startswith("unknown")]
        cat, why = classify(lot, perq_status.get(lot["acq_fy"], ""), res,
                            div_status_by_ay.get(div_by_lot[lot["lot_id"]]["ay"])
                            if lot["lot_id"] in div_by_lot else None)
        held_on_vd = lot["shares"] - sum(p["shares"] for p in lot["pieces"] if p["sale_date"] <= VALUATION_DATE)
        if lot["acq_date"] > VALUATION_DATE:
            action = "after valuation date: outside FAST-DS"
        elif fastds_ays or unknown_ays:
            action = "declare under FAST-DS" + (" (check filing dates)" if unknown_ays and not fastds_ays else "")
        elif revise_ays:
            action = "revised return AY 2026-27 (FA omission only in a return filed on/after 16-8-2026)"
        elif lot["acq_date"] > dt.date(VALUATION_DATE.year - 1, 12, 31):
            action = "not yet reportable (first Schedule FA is AY 2027-28)"
        else:
            action = "no declaration needed (reported every year held, or not required)"
        declare = action.startswith("declare")
        lot_rows.append(dict(
            lot_id=lot["lot_id"], type=lot["type"], acq_date=lot["acq_date"], acq_fy=lot["acq_fy"],
            shares=lot["shares"], fmv_usd=lot["fmv_usd"], price_paid_usd=lot["price_paid_usd"],
            cost_usd=lot["cost_usd"], cost_inr=lot["cost_inr"], perq_status=perq_status.get(lot["acq_fy"], ""),
            residency_at_acq=res, sold_shares=sum(p["shares"] for p in lot["pieces"]),
            held_on_31mar2026=held_on_vd, fa_omitted_ays=[a for a, _ in omitted],
            fastds_action=action, category_hint=cat if declare else "", reason=why if declare else "",
            source=lot["source"]))
        if not declare:
            continue
        letter = cat[0] if cat and cat[0] in "AB" else "?"
        if held_on_vd > EPS:
            key = (letter, lot["acq_fy"])
            g = groups[key]
            g["quantity"] += held_on_vd
            g["cost_usd"] += held_on_vd * lot["cost_usd_ps"]
            g["lots"].append(lot["lot_id"] + ("" if cat in ("A", "B") else f"[{cat}]"))
        omitted_periods = [fa_period(a, ((itr_by_ay.get(a) or {}).get("fa_period") or "CY").upper())
                           for a in fastds_ays + unknown_ays]
        for p in lot["pieces"]:
            if p["sale_date"] > VALUATION_DATE:
                continue
            if any(s <= p["sale_date"] and e >= lot["acq_date"] for s, e, _ in omitted_periods):
                value_usd = max(p["cost_usd"], p["gross_usd"])
                sold_rows.append(dict(
                    lot_id=lot["lot_id"], category=letter, category_hint=cat, sale_id=p["sale_id"],
                    acq_date=lot["acq_date"], acq_fy=lot["acq_fy"], sale_date=p["sale_date"], shares=p["shares"],
                    cost_usd=p["cost_usd"], sale_price_usd=p["gross_usd"], value_usd=value_usd,
                    value_inr=value_usd * FASTDS_USD_INR,
                    gain_usd=p["gain_usd"], note="Rule 3(2): higher of cost and sale price"))

    group_rows = {"A": [], "B": [], "?": []}
    for (letter, fy), g in sorted(groups.items()):
        group_rows[letter].append(dict(label=f"{letter} acq {fy}", quantity=round(g["quantity"], 6),
                                       cost_usd=round(g["cost_usd"], 2), lots=g["lots"], acq_fy=fy))

    # ------------------------------------------------------------ valuation
    valuation = None
    if args.avg_price:
        def held_value(rows):
            out = 0.0
            for r in rows:
                for lid in r["lots"]:
                    lid0 = lid.split("[")[0]
                    lot = lots[lid0]
                    q = lot["shares"] - sum(p["shares"] for p in lot["pieces"] if p["sale_date"] <= VALUATION_DATE)
                    out += max(q * args.avg_price, q * lot["cost_usd_ps"])   # per lot, conservative
            return out
        a_assets = held_value(group_rows["A"]) + sum(r["value_usd"] for r in sold_rows if r["category"] == "A")
        b_assets = held_value(group_rows["B"]) + sum(r["value_usd"] for r in sold_rows if r["category"] == "B")
        unclassified = held_value(group_rows["?"]) + sum(r["value_usd"] for r in sold_rows if r["category"] == "?")
        # Category A income: FAST-DS-eligible income gaps, less amounts reinvested in Category A lots (Rule 3(3))
        a_lot_ids = {r["lot_id"] for r in lot_rows if r["category_hint"].startswith("A")}
        a_income, reduced, overlap = 0.0, 0.0, 0.0
        for g in income_gaps:
            if g["fastds_ground"].startswith("none"):     # return filed on/after 16-8-2026: revise instead
                continue
            amt = g["amount_usd"]
            if g["funded_lot_id"] and g["funded_lot_id"] in a_lot_ids:
                invested = lots[g["funded_lot_id"]]["cost_usd"]
                cut = min(amt, invested)
                amt -= cut
                reduced += cut
            if g["lot_id"] and g["lot_id"] in a_lot_ids:
                overlap += g["amount_usd"]
            a_income += amt
        a_total_inr = (a_assets + a_income) * FASTDS_USD_INR
        b_total_inr = b_assets * FASTDS_USD_INR
        payable = round(0.60 * a_total_inr) + (CAT_B_FEE if b_assets > 0 else 0)
        valuation = dict(avg_price=args.avg_price, a_assets_usd=a_assets, a_income_usd=a_income,
                         a_reduced_rule33_usd=reduced, a_overlap_usd=overlap, a_total_inr=a_total_inr,
                         b_total_inr=b_total_inr, unclassified_usd=unclassified, payable=payable,
                         a_cap_ok=a_total_inr <= CAT_A_CAP, b_cap_ok=b_total_inr <= CAT_B_CAP)

    # ------------------------------------------------------------ write
    os.makedirs(args.out, exist_ok=True)
    o = lambda n: os.path.join(args.out, n)  # noqa: E731
    write_csv(o("year_matrix.csv"), matrix, list(matrix[0].keys()) if matrix else ["ay"])
    write_csv(o("gaps.csv"), gaps, ["ay", "fy", "gap_type", "item", "severity", "expected_inr",
                                    "reported_inr", "shortfall_inr", "detail", "remedy_candidates"])
    write_csv(o("lots.csv"), lot_rows, list(lot_rows[0].keys()) if lot_rows else ["lot_id"])
    write_csv(o("sales_cg.csv"), pieces, ["sale_id", "sale_date", "fy", "ay", "lot_id", "lot_type", "acq_date",
                                          "shares", "gross_usd", "fees_usd", "net_usd", "cost_usd", "gain_usd",
                                          "holding_rule_months", "term", "rule115_rate", "proceeds_inr",
                                          "cost_inr", "gain_inr", "sale_type"])
    write_csv(o("holdings_by_cy.csv"), cy_rows, ["cy", "period_end", "shares_start", "acquired", "sold",
                                                 "shares_end", "shares_max", "lots_held"])
    write_csv(o("income_gaps.csv"), income_gaps, ["ay", "type", "date", "amount_usd", "amount_inr_rule115",
                                                  "foreign_tax_usd", "foreign_tax_inr", "lot_id",
                                                  "funded_lot_id", "fastds_ground", "note"])
    for letter, name in (("A", "fastds_groups_A.csv"), ("B", "fastds_groups_B.csv")):
        write_csv(o(name), group_rows[letter], ["label", "quantity", "cost_usd", "acq_fy", "lots"])
    if group_rows["?"]:
        write_csv(o("fastds_groups_unclassified.csv"), group_rows["?"],
                  ["label", "quantity", "cost_usd", "acq_fy", "lots"])
    write_csv(o("fastds_sold_lots.csv"), sold_rows, ["lot_id", "category", "category_hint", "sale_id",
                                                     "acq_date", "acq_fy", "sale_date", "shares", "cost_usd",
                                                     "sale_price_usd", "value_usd", "value_inr", "gain_usd", "note"])
    write_csv(o("ais_reconciliation.csv"), ais_recon, ["source", "period_type", "period", "info_type", "currency",
                                                       "ais_amount", "records_amount", "difference", "status",
                                                       "audit_ay", "note"])
    if fx.missing:
        warnings.append(f"No FX rate within 40 days for {len(fx.missing)} date(s), e.g. "
                        f"{', '.join(sorted(fx.missing)[:5])}. Add them to fx_rates.csv.")
    write_summary(o("audit_summary.md"), matrix, gaps, lot_rows, sold_rows, group_rows, valuation, warnings,
                  form67_by_ay, ais_recon, ais_accounts)
    print(f"Audited AY {ays[0]} to AY {ays[-1]}: {len(gaps)} gap(s), {len(lot_rows)} lot(s), "
          f"{len(pieces)} sale piece(s). Outputs in {args.out}")
    for w in warnings:
        print("WARNING:", w)


def remedy_candidates(ay, gtype, ground):
    out = []
    fastds = ground.startswith("b") or ground.startswith("a") or ground.startswith("unknown")
    if gtype in ("FA-omission", "FA-partial"):
        if ay == LAST_AY:
            out.append("revised return by 31-3-2027 (FAQ Q68)")
        if fastds:
            out.append("FAST-DS Category B (A if the asset holds undisclosed money)")
    elif gtype == "income-omission":
        if ay == LAST_AY:
            out.append("revised return by 31-3-2027")
        elif ay >= ITRU_FIRST_OPEN_AY:
            out.append("ITR-U (check s.139(8A) bars)")
        if fastds:
            out.append("FAST-DS Category A (60%)")
        if ay < ITRU_FIRST_OPEN_AY:
            out.append("check exposure (IT Act time limits; BMA from AY 2016-17)")
    elif gtype == "perquisite-gap":
        if ay == LAST_AY:
            out.append("revised return by 31-3-2027")
        elif ay >= ITRU_FIRST_OPEN_AY:
            out.append("ITR-U for the salary (check bars)")
        out.append("shares from these vests: FAST-DS Category A unless regularised first")
    elif gtype == "misreporting":
        out.append("correct going forward" + ("; revised return" if ay == LAST_AY else ""))
    elif gtype == "missed-relief":
        out.append("revised return" if ay == LAST_AY else "none (informational)")
    elif gtype == "data-check":
        out.append("reconcile with the source documents before relying on the audit")
    return out


def classify(lot, perq, residency, div_status):
    t = lot["type"]
    if residency == "NR":
        return "B", "acquired while non-resident (s.133 Table Sl. 2)"
    if residency == "RNOR":
        return "B", "acquired while RNOR, not reported after becoming ROR (FAQ Q63)"
    if t in EQUITY_COMP:
        if lot["acq_fy"] in FBT_FYS:
            return "B?", "FBT-era allotment: source explained, taxed through employer FBT (CA judgement)"
        if lot["acq_fy"] < "2007-08":
            return "B?", "pre-FBT allotment, perquisite exempt then (CA judgement)"
        if perq == "taxed":
            return "B", f"perquisite taxed in Form 12BA for FY {lot['acq_fy']}"
        if perq == "partly taxed":
            return "A?", "perquisite only partly taxed: check vest by vest (FAQ Q70)"
        if perq == "untaxed":
            return "A", "perquisite never taxed in India: funded by undisclosed income (FAQ Q70)"
        return "?", f"perquisite status '{perq or 'unknown'}': add Form 12BA / FX data"
    if t == "DRIP":
        if div_status == "offered":
            return "B", "reinvested dividend that was offered to tax"
        if div_status in ("not offered", "partly offered"):
            return "A", "reinvested dividend not offered to tax (FAQ Q70, Rule 3(3))"
        return "?", "link the funding dividend via reinvest_lot_id"
    return "B?", "bought with own money: confirm it came from taxed income remitted under LRS"


def write_summary(path, matrix, gaps, lot_rows, sold_rows, group_rows, valuation, warnings,
                  form67_by_ay=None, ais_recon=None, ais_accounts=None):
    L = []
    L.append("# Audit summary (generated by build_audit.py)\n")
    L.append("Working paper: check every line against the documents before relying on it. "
             "Not legal or tax advice.\n")
    if warnings:
        L.append("## Data warnings")
        L += [f"- {w}" for w in warnings]
        L.append("")
    L.append("## Year matrix")
    L.append("| AY | Status | Return | FA needed | Shares (max) | FA filled | Dividends exp / rep | "
             "CG exp / rep | Perquisite | Gaps |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for m in matrix:
        L.append("| {ay} | {res} | {form} {filed} | {fa} | {mx:g} | {filled} | {de} / {dr} | {ce} / {cr} | {ps} | {g} |".format(
            ay=m["ay"], res=m["residency"], form=m["form"] or "?", filed=m["filed_on"] or "",
            fa="yes" if m["fa_required"] else "no", mx=round(m["shares_max"], 4), filled=m["fa_filled"] or "-",
            de=inr(m["div_expected_inr"]) if m["div_expected_inr"] else "-",
            dr=inr(m["div_reported_inr"]) if m["div_reported_inr"] else "-",
            ce=inr(m["cg_expected_inr"]) if m["cg_expected_inr"] else "-",
            cr=inr(m["cg_reported_inr"]) if m["cg_reported_inr"] else "-",
            ps=m["perq_status"] or "-", g=", ".join(m["gaps"]) or "none"))
    L.append("")
    L.append("## Gaps")
    if not gaps:
        L.append("None found.")
    else:
        L.append("| AY | Type | Item | Expected | Reported | Detail | Remedy candidates |")
        L.append("|---|---|---|---|---|---|---|")
        for g in gaps:
            L.append(f"| {g['ay']} | {g['gap_type']} | {g['item']} | {inr(g['expected_inr'])} | "
                     f"{inr(g['reported_inr'])} | {g['detail']} | {'; '.join(g['remedy_candidates'])} |")
    L.append("")
    if form67_by_ay:
        L.append("## Form 67 statements")
        L.append("| AY | Filed on | Foreign income | Foreign tax | Relief claimed | FTC in return (TR) |")
        L.append("|---|---|---|---|---|---|")
        ftc_by_ay = {m["ay"]: m["ftc_claimed_inr"] for m in matrix}
        for ay in sorted(form67_by_ay):
            g = form67_by_ay[ay]
            L.append(f"| {ay} | {g['filed_on'] or '?'} | {inr(g['income'])} | {inr(g['ftax'])} | "
                     f"{inr(g['relief'])} | {inr(ftc_by_ay.get(ay))} |")
        L.append("")
    if ais_recon:
        L.append("## AIS / Foreign Assets Information vs records")
        L.append("| Source | Period | Item | AIS | Records | Status |")
        L.append("|---|---|---|---|---|---|")
        for r in ais_recon:
            rec = "-" if r["records_amount"] is None else f"{r['records_amount']:,.2f}"
            L.append(f"| {r['source']} | {r['period_type']} {r['period']} | {r['info_type']} | "
                     f"{r['currency']} {r['ais_amount']:,.2f} | {rec} | {r['status']} |")
        if ais_accounts:
            L.append("")
            L.append("Accounts listed in the uploaded AIS data (confirm each is in Schedule FA and in the records):")
            L += [f"- {a}" for a in ais_accounts]
        L.append("")
    L.append("## Lots and FAST-DS action")
    L.append("| Lot | Type | Acquired | Shares | Held 31-3-2026 | FA omitted in | Action | Category | Why |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for r in lot_rows:
        L.append(f"| {r['lot_id']} | {r['type']} | {r['acq_date']} | {r['shares']:g} | {r['held_on_31mar2026']:g} | "
                 f"{', '.join(r['fa_omitted_ays']) or '-'} | {r['fastds_action']} | {r['category_hint'] or '-'} | "
                 f"{r['reason'] or '-'} |")
    L.append("")
    if sold_rows:
        L.append("## Lots sold before 31-3-2026 that need declaring (Rule 3(2))")
        L.append("| Lot | Sale | Shares | Cost USD | Sale price USD | Value USD | Category |")
        L.append("|---|---|---|---|---|---|---|")
        for r in sold_rows:
            L.append(f"| {r['lot_id']} | {r['sale_date']} | {r['shares']:g} | {r['cost_usd']:.2f} | "
                     f"{r['sale_price_usd']:.2f} | {r['value_usd']:.2f} | {r['category_hint']} |")
        L.append("")
    L.append("## FAST-DS groups (held on 31-3-2026)")
    for letter in ("A", "B", "?"):
        for r in group_rows[letter]:
            L.append(f"- {r['label']}: {r['quantity']:g} shares, cost USD {r['cost_usd']:.2f} ({', '.join(r['lots'])})")
    if not any(group_rows.values()):
        L.append("- none")
    L.append("")
    if valuation:
        v = valuation
        L.append(f"## FAST-DS estimate at USD {v['avg_price']:.4f} (31-3-2026 high/low average) × ₹{FASTDS_USD_INR}")
        L.append(f"- Category A: assets USD {v['a_assets_usd']:.2f} + income USD {v['a_income_usd']:.2f} "
                 f"(after Rule 3(3) reduction of USD {v['a_reduced_rule33_usd']:.2f}) = {inr(v['a_total_inr'])} "
                 f"— cap ₹1 crore {'OK' if v['a_cap_ok'] else 'EXCEEDED'}")
        if v["a_overlap_usd"]:
            L.append(f"  - Includes USD {v['a_overlap_usd']:.2f} of gains on Category A lots that are also inside "
                     "those lots' Rule 3(2) value: CA to decide whether both are declared.")
        L.append(f"- Category B: {inr(v['b_total_inr'])} — cap ₹5 crore {'OK' if v['b_cap_ok'] else 'EXCEEDED'}")
        if v["unclassified_usd"]:
            L.append(f"- Unclassified (resolve first): USD {v['unclassified_usd']:.2f}")
        L.append(f"- Amount payable: 60% × Category A + ₹1 lakh fee = **{inr(v['payable'])}**")
        L.append("- Category hints ending in '?' are judgement calls counted in that category; confirm with a CA.")
        L.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="folder with the input CSVs")
    ap.add_argument("--out", required=True, help="output folder")
    ap.add_argument("--avg-price", type=float, help="USD average of high and low on 31-3-2026")
    ap.add_argument("--tol", type=float, default=0.10, help="relative tolerance for comparisons (default 0.10)")
    ap.add_argument("--abs-tol", type=float, default=1000.0, help="absolute tolerance in INR (default 1000)")
    run(ap.parse_args())


if __name__ == "__main__":
    main()
