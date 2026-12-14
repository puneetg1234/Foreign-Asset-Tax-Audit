#!/usr/bin/env python3
"""FAST-DS 2026: amount payable, cap checks and payment timeline.

Examples
  # Payable from category totals (INR)
  python fastds_payable.py --cat-a 250000 --cat-b-value 3700000

  # Plan before filing: Form 2 is due by the end of the month after Form 1
  python fastds_payable.py --cat-a 250000 --cat-b-value 3700000 --form1-date 2026-12-20

  # Timeline from the actual Form 2, with interest for a planned payment date
  python fastds_payable.py --form2-date 2027-01-29 --payable 250000 --pay-date 2027-04-10

Basis (Finance Act 2026 ss.133, 135; FAST-DS Rules 2026 Rules 4-7; CBDT FAQ
Q15-20, Q40-44, Q82-83 — re-confirm in Phase 0):
  * Category A: 30% tax + an equal additional amount = 60% of value; cap Rs 1 crore.
  * Category B: one flat fee of Rs 1,00,000 for all such assets and years; cap Rs 5 crore.
  * Form 2 comes within 1 month from the end of the month Form 1 was filed.
  * Pay within 2 months from the end of the month Form 2 is received. Up to 2
    more months are allowed with simple interest of 1% for each month or part.
    After that the declaration is void and nothing paid is refunded.
Not legal advice. Check every figure against Form 2.
"""
import argparse
import calendar
import datetime as dt

CAP_A = 10_000_000     # Rs 1 crore
CAP_B = 50_000_000     # Rs 5 crore
FEE_B = 100_000        # Rs 1 lakh
INTEREST_PER_MONTH = 0.01


def month_end(day, months_ahead=0):
    """Last day of the month `months_ahead` months after day's month."""
    carry, month0 = divmod(day.month - 1 + months_ahead, 12)
    year, month = day.year + carry, month0 + 1
    return dt.date(year, month, calendar.monthrange(year, month)[1])


def months_overdue(due, paid):
    """Whole or part months after a month-end due date."""
    if paid <= due:
        return 0
    return (paid.year - due.year) * 12 + (paid.month - due.month)


def rupees(amount):
    digits = str(int(round(abs(amount))))
    if len(digits) > 3:
        head, tail = digits[:-3], digits[-3:]
        pairs = [head[max(i - 2, 0):i] for i in range(len(head), 0, -2)][::-1]
        digits = ",".join(pairs) + "," + tail
    return ("-" if amount < 0 else "") + "Rs " + digits


def show_amounts(cat_a, cat_b):
    sixty = round(cat_a * 0.60)          # Form 2 rounds the 60% once
    tax = round(cat_a * 0.30)
    fee = FEE_B if cat_b > 0 else 0
    cap_a = "over Rs 1 crore: Category A NOT available" if cat_a > CAP_A else "within the Rs 1 crore cap"
    cap_b = "over Rs 5 crore: Category B NOT available" if cat_b > CAP_B else "within the Rs 5 crore cap"
    print("Amount payable")
    print(f"  Category A value     {rupees(cat_a):>16}   {cap_a}")
    print(f"  Category B value     {rupees(cat_b):>16}   {cap_b}")
    print(f"  Tax (30%)            {rupees(tax):>16}")
    print(f"  Additional amount    {rupees(sixty - tax):>16}")
    print(f"  Category B fee       {rupees(fee):>16}")
    print(f"  Total                {rupees(sixty + fee):>16}")
    print("  Challan ITNS 289 fields: (a) Tax = the 60% amount, (b) Fee = the Category B fee, (c) Interest")
    print()
    return sixty + fee


def show_timeline(form2_day, payable, pay_day=None, assumed=False):
    due = month_end(form2_day, 2)
    void_after = month_end(form2_day, 4)
    label = "assumed" if assumed else "received"
    print(f"Payment timeline (Form 2 {label} {form2_day:%d-%b-%Y})")
    print(f"  Without interest     pay by {due:%d-%b-%Y}")
    for extra in (1, 2):
        cost = f"  interest {rupees(payable * INTEREST_PER_MONTH * extra)}" if payable else ""
        print(f"  With {extra}% interest     pay by {month_end(form2_day, 2 + extra):%d-%b-%Y}{cost}")
    print(f"  After {void_after:%d-%b-%Y} the declaration is void and nothing is refunded")
    if pay_day:
        late = months_overdue(due, pay_day)
        if late > 2:
            print(f"  Paying on {pay_day:%d-%b-%Y} is TOO LATE (last day {void_after:%d-%b-%Y}).")
        elif payable:
            interest = round(payable * INTEREST_PER_MONTH * late)
            print(f"  Paying on {pay_day:%d-%b-%Y}: {late} month(s) late, interest {rupees(interest)}, "
                  f"total {rupees(round(payable) + interest)}")
        else:
            print(f"  Paying on {pay_day:%d-%b-%Y}: {late} month(s) late (interest = {late}% of the amount due)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cat-a", type=float, help="Category A total in INR (asset values + undisclosed income)")
    ap.add_argument("--cat-b-value", type=float, help="Category B aggregate value in INR (omit or 0 if none)")
    ap.add_argument("--payable", type=float, help="amount shown in Form 2 (overrides the computed total)")
    ap.add_argument("--form1-date", help="Form 1 filing date YYYY-MM-DD (plans with the latest Form 2 date)")
    ap.add_argument("--form2-date", help="date Form 2 was received, YYYY-MM-DD")
    ap.add_argument("--pay-date", help="planned payment date, YYYY-MM-DD")
    a = ap.parse_args()

    payable = None
    if a.cat_a is not None or a.cat_b_value is not None:
        payable = show_amounts(a.cat_a or 0.0, a.cat_b_value or 0.0)
    if a.payable is not None:
        payable = a.payable
    pay_day = dt.date.fromisoformat(a.pay_date) if a.pay_date else None
    if a.form2_date:
        show_timeline(dt.date.fromisoformat(a.form2_date), payable, pay_day)
    elif a.form1_date:
        form1_day = dt.date.fromisoformat(a.form1_date)
        latest_form2 = month_end(form1_day, 1)
        print(f"Form 1 on {form1_day:%d-%b-%Y}: Form 2 due by {latest_form2:%d-%b-%Y}; planning on that date")
        show_timeline(latest_form2, payable, pay_day, assumed=True)


if __name__ == "__main__":
    main()
