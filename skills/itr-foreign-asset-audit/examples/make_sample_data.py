#!/usr/bin/env python3
"""Build the FICTIONAL sample dataset in examples/sample-data/.

Everything here is made up: the employer, prices, FX rates and the return
figures. It exists to exercise build_audit.py and remedy_compare.py end to end.
Scenario: resident (ROR) every year since FY 2007-08, ITR-2 every year, RSUs and
ESPP of a fictional US-listed employer, US dividends with 25% withholding.

What the scenario contains on purpose:
  L01  RSU vested in FY 2007-08 (FBT era), sold in 2012
  L02  RSU FY 2009-10, perquisite taxed; half sold in Feb-2016 (36-month rule)
  L03  ESPP FY 2011-12, discount taxed
  L04  RSU FY 2013-14, taxed; part sold in 2018 (24-month rule)
  L05  RSU FY 2016-17, taxed
  L06  DRIP lot bought in 2019 with a dividend that was never reported
  L07  RSU FY 2020-21 whose perquisite never reached Form 12BA (untaxed vest);
       part sold short-term in Jan-2022, gain unreported
  L08  RSU FY 2022-23 with a sell-to-cover sale the same day
  L09  ESPP bought 31-Dec-2025: only reportable in the AY 2026-27 return,
       which was filed AFTER 16-Aug-2026 (so: revised return, not FAST-DS)
  L10  RSU vested Feb-2026: first reportable in AY 2027-28
Schedule FA: missing AY 2012-13 to 2015-16, filed 2016-17 to 2019-20, missing
2020-21 to 2023-24, filed 2024-25, missing 2025-26 and 2026-27.
Form 67: AY 2025-26 filed on 10-May-2026, after the end of the AY (late);
none for AY 2018-19 although FTC was claimed.
AIS / FAI (uploaded files): CY 2022 matches the records; CY 2023 shows a USD 130
dividend the records don't have; CY 2024 shows a balance well above the
holdings' value; AIS shows an LRS remittance in FY 2023-24 with no purchase.

Run:  python make_sample_data.py   (then see examples/README.md)
      python make_sample_data.py --staging
          also splits the dataset into examples/out/staging/<unit>/ the way the
          parallel extraction units would write it (X-BROKER, X-DEPT, X-FX,
          X-ITR-1 for AY 2008-09 to 2016-17, X-ITR-2 for AY 2017-18 onward),
          with one exact duplicate (residency FY 2015-16, in both ITR units)
          and one deliberate conflict (X-ITR-2 also reports a different Form
          12BA figure for FY 2013-14). merge_staging.py should rebuild
          sample-data/ exactly and flag only that conflict.
"""
import csv
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import build_audit as ba  # noqa: E402

OUT = os.path.join(HERE, "sample-data")
STAGING = os.path.join(HERE, "out", "staging")
SRC = "FICTIONAL sample"


def write(name, header, rows):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def month_ends(start, end):
    d = start
    while d <= end:
        yield d
        d = ba.add_months(d.replace(day=1), 1)
        d = ba.add_months(d, 1).replace(day=1) - dt.timedelta(days=1)


def main():
    os.makedirs(OUT, exist_ok=True)

    # FX: smooth fictional curve, month-end points
    fx_rows = []
    for d in month_ends(dt.date(2006, 12, 31), dt.date(2026, 3, 31)):
        years = (d - dt.date(2007, 1, 1)).days / 365.25
        fx_rows.append([d.isoformat(), f"{44 + years * 2.6:.4f}", "ESTIMATE", SRC + " rate"])
    write("fx_rates.csv", ["date", "usd_inr", "basis", "source"], fx_rows)
    fx = ba.FX([{"date": r[0], "usd_inr": r[1]} for r in fx_rows])

    write("residency.csv", ["fy", "status", "source"],
          [[f"{y}-{str(y + 1)[-2:]}", "ROR", SRC] for y in range(2007, 2026)])

    acq = [
        ["L01", "2008-03-14", "RSU", 40, 50.00, 0, "", "", SRC],
        ["L02", "2010-03-15", "RSU", 40, 40.00, 0, "", "", SRC],
        ["L03", "2011-06-30", "ESPP", 20, 45.00, 38.25, "", "", SRC],
        ["L04", "2014-03-14", "RSU", 30, 80.00, 0, "", "", SRC],
        ["L05", "2017-03-15", "RSU", 30, 120.00, 0, "", "", SRC],
        ["L06", "2019-06-14", "DRIP", 1.125, 150.00, 150.00, "", "", SRC],
        ["L07", "2021-03-15", "RSU", 25, 200.00, 0, "", "", SRC],
        ["L08", "2023-03-15", "RSU", 20, 250.00, 0, "", "", SRC],
        ["L09", "2025-12-31", "ESPP", 8, 300.00, 255.00, "", "", SRC],
        ["L10", "2026-02-16", "RSU", 10, 320.00, 0, "", "", SRC],
    ]
    write("acquisitions.csv", ["lot_id", "acq_date", "type", "shares", "fmv_usd", "price_paid_usd",
                               "cost_usd_override", "cost_inr_override", "source"], acq)

    sales = [
        ["S01", "2012-05-10", "L01", 40, 2400.00, 10.00, "voluntary", SRC],
        ["S02", "2016-02-10", "L02", 20, 1400.00, 10.00, "voluntary", SRC],
        ["S03", "2018-08-20", "L04", 10, 1400.00, 10.00, "voluntary", SRC],
        ["S04", "2022-01-10", "L07", 5, 1150.00, 5.00, "voluntary", SRC],
        ["S05", "2023-03-15", "L08", 6, 1500.00, 1.00, "sell_to_cover", SRC],
    ]
    write("sales.csv", ["sale_id", "sale_date", "lot_id", "shares", "proceeds_usd", "fees_usd",
                        "sale_type", "source"], sales)

    divs = [
        ["2012-06-15", 20.00, 5.00, "", SRC],
        ["2015-06-15", 30.00, 7.50, "", SRC],
        ["2017-06-15", 40.00, 10.00, "", SRC],
        ["2019-06-14", 225.00, 56.25, "L06", SRC],
        ["2022-06-15", 120.00, 30.00, "", SRC],
        ["2024-06-14", 150.00, 37.50, "", SRC],
        ["2025-06-13", 160.00, 40.00, "", SRC],
    ]
    write("dividends.csv", ["pay_date", "gross_usd", "tax_withheld_usd", "reinvest_lot_id", "source"], divs)
    write("interest.csv", ["date", "gross_usd", "tax_withheld_usd", "source"], [["2023-12-29", 12.00, 0, SRC]])

    prices = [[2007, 52, 60], [2008, 35, 55], [2009, 42, 45], [2010, 44, 48], [2011, 46, 50], [2012, 60, 62],
              [2013, 78, 80], [2014, 85, 90], [2015, 70, 88], [2016, 110, 115], [2017, 125, 130],
              [2018, 140, 150], [2019, 160, 165], [2020, 190, 200], [2021, 230, 240], [2022, 240, 260],
              [2023, 255, 270], [2024, 280, 300], [2025, 310, 330]]
    write("prices_cy.csv", ["cy", "closing_price_usd", "peak_price_usd", "source"],
          [[c, p, q, SRC] for c, p, q in prices])

    # Form 12BA perquisites: taxed every year except FY 2020-21 (L07); none in FBT year FY 2007-08
    lots = ba.build_lots([dict(zip(["lot_id", "acq_date", "type", "shares", "fmv_usd", "price_paid_usd",
                                    "cost_usd_override", "cost_inr_override", "source"],
                                   [str(x) for x in r])) for r in acq], fx)
    perq = {}
    for lot in lots.values():
        if lot["type"] in ba.EQUITY_COMP and lot["acq_fy"] not in ba.FBT_FYS:
            perq[lot["acq_fy"]] = perq.get(lot["acq_fy"], 0.0) + lot["perq_inr"]
    perq["2020-21"] = 0.0
    write("perquisites.csv", ["fy", "esop_perq_inr", "source"],
          [[fy, f"{v:.0f}", SRC + " Form 12BA"] for fy, v in sorted(perq.items())])

    # What the returns reported
    warnings = []
    pieces = ba.allocate_sales([dict(zip(["sale_id", "sale_date", "lot_id", "shares", "proceeds_usd",
                                          "fees_usd", "sale_type", "source"], [str(x) for x in r]))
                                for r in sales], lots, fx, warnings)
    div_inr = {}
    tax_inr = {}
    for d, g, t, _, _ in divs:
        day = dt.date.fromisoformat(d)
        ay = ba.ay_of_fy(ba.fy_of(day))
        r = fx.rule115_month_before(day)
        div_inr[ay] = div_inr.get(ay, 0.0) + g * r
        tax_inr[ay] = tax_inr.get(ay, 0.0) + t * r
    cg = {}
    for p in pieces:
        st, lt = cg.get(p["ay"], (0.0, 0.0))
        cg[p["ay"]] = (st + p["gain_inr"], lt) if p["term"] == "STCG-slab" else (st, lt + p["gain_inr"])

    fa_filled = {}
    for y in range(2008, 2027):
        ay = f"{y}-{str(y + 1)[-2:]}"
        if ay < "2012-13":
            fa_filled[ay] = "NA"
        elif "2016-17" <= ay <= "2019-20" or ay == "2024-25":
            fa_filled[ay] = "Y"
        else:
            fa_filled[ay] = "N"
    div_reported = {"2013-14", "2018-19", "2025-26"}
    cg_reported = {"2013-14", "2019-20"}
    ftc = {"2013-14": "", "2018-19": "N", "2025-26": "Y"}
    itr_rows = []
    for y in range(2008, 2027):
        ay = f"{y}-{str(y + 1)[-2:]}"
        filed = "2026-09-10" if ay == "2026-27" else f"{y}-07-25"
        st, lt = cg.get(ay, (0.0, 0.0)) if ay in cg_reported else (0.0, 0.0)
        itr_rows.append([
            ay, filed, "original", "ITR-2", "ROR", fa_filled[ay], "CY", "", "",
            f"{div_inr[ay]:.0f}" if ay in div_reported else "",
            "", f"{st:.0f}" if st else "", f"{lt:.0f}" if lt else "", "",
            f"{tax_inr[ay]:.0f}" if ay in ftc else "", ftc.get(ay, ""),
            SRC + (" (filed after 16-8-2026)" if ay == "2026-27" else "")])
    write("itr_reported.csv", ["ay", "filed_on", "return_type", "form", "residential_status",
                               "schedule_fa_filled", "fa_period", "fa_reported_closing_inr",
                               "fa_reported_peak_inr", "os_foreign_dividend_inr", "os_foreign_interest_inr",
                               "cg_foreign_stcg_inr", "cg_foreign_ltcg_inr", "fsi_total_inr",
                               "tr_ftc_claimed_inr", "form67_filed", "notes"], itr_rows)

    # Form 67 as uploaded: AY 2025-26 only, filed after the end of the AY
    write("form67.csv", ["ay", "filed_on", "ack_no", "country", "foreign_income_inr", "foreign_tax_inr",
                         "relief_claimed_inr", "source"],
          [["2025-26", "2026-05-10", "SAMPLE-ACK-0001", "United States of America",
            f"{div_inr['2025-26']:.0f}", f"{tax_inr['2025-26']:.0f}", f"{tax_inr['2025-26']:.0f}",
            SRC + " Form 67"]])

    # AIS / Foreign Assets Information as uploaded
    broker, acct = "Example Brokerage LLC", "1234"
    ais = [
        ["FAI", "CY", "2022", "dividend", broker, acct, "120.00", "USD", SRC + " FAI CY2022"],
        ["FAI", "CY", "2022", "gross_proceeds", broker, acct, "1150.00", "USD", SRC + " FAI CY2022"],
        ["FAI", "CY", "2022", "balance", broker, acct, "26670.00", "USD", SRC + " FAI CY2022"],
        ["FAI", "CY", "2023", "dividend", broker, acct, "130.00", "USD", SRC + " FAI CY2023"],
        ["FAI", "CY", "2023", "interest", broker, acct, "12.00", "USD", SRC + " FAI CY2023"],
        ["FAI", "CY", "2023", "gross_proceeds", broker, acct, "1500.00", "USD", SRC + " FAI CY2023"],
        ["FAI", "CY", "2023", "balance", broker, acct, "31907.00", "USD", SRC + " FAI CY2023"],
        ["FAI", "CY", "2024", "dividend", broker, acct, "150.00", "USD", SRC + " FAI CY2024"],
        ["FAI", "CY", "2024", "balance", broker, acct, "40000.00", "USD", SRC + " FAI CY2024"],
        ["AIS", "FY", "2023-24", "foreign_remittance", "", "", "500000.00", "INR", SRC + " AIS FY2023-24"],
    ]
    write("ais_foreign.csv", ["source", "period_type", "period", "info_type", "institution", "account_last4",
                              "amount", "currency", "source_doc"], ais)
    print(f"Sample data written to {OUT}")


def read_back(name):
    with open(os.path.join(OUT, name), encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    return rows[0], rows[1:]


def write_staging():
    """Split sample-data/ into per-unit staging folders (see the docstring)."""
    def put(unit, name, header, rows):
        if not rows:
            return
        os.makedirs(os.path.join(STAGING, unit), exist_ok=True)
        with open(os.path.join(STAGING, unit, name), "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows(rows)

    for name in ("acquisitions.csv", "sales.csv", "dividends.csv", "interest.csv", "prices_cy.csv"):
        put("X-BROKER", name, *read_back(name))
    put("X-DEPT", "ais_foreign.csv", *read_back("ais_foreign.csv"))
    put("X-FX", "fx_rates.csv", *read_back("fx_rates.csv"))

    split_ay = "2017-18"                       # X-ITR-1 up to AY 2016-17 (FY 2015-16)
    split_fy = "2016-17"
    for name, col, cut in (("itr_reported.csv", "ay", split_ay), ("form67.csv", "ay", split_ay),
                           ("perquisites.csv", "fy", split_fy), ("residency.csv", "fy", split_fy)):
        header, rows = read_back(name)
        i = header.index(col)
        early = [r for r in rows if r[i] < cut]
        late = [r for r in rows if r[i] >= cut]
        if name == "residency.csv":            # exact duplicate: both batches held the FY 2015-16 Form 16
            late = [r for r in rows if r[i] == "2015-16"] + late
        if name == "perquisites.csv":          # conflict: a second copy of the FY 2013-14 Form 12BA, misread
            bad = next(list(r) for r in rows if r[i] == "2013-14")
            bad[1] = str(int(float(bad[1])) + 12500)
            bad[2] = SRC + " Form 12BA (copy in the AY 2017-18 batch)"
            late = [bad] + late
        put("X-ITR-1", name, header, early)
        put("X-ITR-2", name, header, late)
    print(f"Staging split written to {STAGING}")


if __name__ == "__main__":
    main()
    if "--staging" in sys.argv[1:]:
        write_staging()
