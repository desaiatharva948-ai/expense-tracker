from calendar import monthrange
from collections import defaultdict
from datetime import date
from decimal import Decimal

from app.models import Transaction, EXPENSE
from app.services import budget_service, dashboard_service
from app.services.transaction_service import summarize

TOP_N = 5
GREAT_RATE = 20  # percent
GOOD_RATE = 10   # percent
ZERO = Decimal("0")

# level -> (CSS class for the banner, message)
LEVELS = {
    "great": ("flash-success", "Great job! You saved 20% or more of your income."),
    "good": ("flash-success", "Good. You saved between 10% and 20% of your income."),
    "low": ("flash-warning", "Low savings. Try to save at least 10% of your income."),
    "negative": ("flash-error", "You spent more than you earned this month."),
    "none": ("flash-info", "No income recorded this month, so a savings rate can't be calculated."),
}


def _month_transactions(first):
    last = first.replace(day=monthrange(first.year, first.month)[1])
    return Transaction.query.filter(
        Transaction.date >= first, Transaction.date <= last
    ).all()


def savings_rate(income, savings):
    """Percent of income saved (1 decimal), or None if there is no income."""
    if income <= 0:
        return None
    return (savings * 100 / income).quantize(Decimal("0.1"))


def rate_level(income, savings):
    """Exact comparison, so 19.96% is never rounded up into the next level."""
    if income <= 0:
        return "none"
    if savings < 0:
        return "negative"
    if savings * 100 >= income * GREAT_RATE:
        return "great"
    if savings * 100 >= income * GOOD_RATE:
        return "good"
    return "low"


def percent_change(current, previous):
    """Percent change from previous to current, or None if previous is 0."""
    if previous == 0:
        return None
    return ((current - previous) * 100 / previous).quantize(Decimal("0.1"))


def days_elapsed(first, today):
    last_day = monthrange(first.year, first.month)[1]
    if today < first:
        return 0  # month is in the future
    if today > first.replace(day=last_day):
        return last_day  # month is over
    return today.day


def _expense_by_category(transactions):
    totals = defaultdict(lambda: ZERO)
    for t in transactions:
        if t.type == EXPENSE:
            totals[t.category.name] += t.amount
    return totals


def top_categories(transactions, prev_transactions, total_expense):
    current = _expense_by_category(transactions)
    previous = _expense_by_category(prev_transactions)
    items = sorted(current.items(), key=lambda item: (-item[1], item[0].lower()))
    return [
        {
            "name": name,
            "amount": amount,
            "percent": (amount * 100 / total_expense).quantize(Decimal("0.1")),
            "previous": previous.get(name, ZERO),
            "change": amount - previous.get(name, ZERO),
        }
        for name, amount in items[:TOP_N]
    ]


def six_month_table(first):
    """Savings for the 6 months ending at `first`, oldest first, plus the total."""
    rows = []
    total = ZERO
    for r in dashboard_service.trend(first):
        savings = r["income"] - r["expense"]
        total += savings
        rows.append(
            {
                "label": r["label"],
                "income": r["income"],
                "expense": r["expense"],
                "savings": savings,
                "rate": savings_rate(r["income"], savings),
                "level": rate_level(r["income"], savings),
            }
        )
    return rows, total


def insights_data(first, today=None):
    """Everything the Insights page needs for the month starting on `first`."""
    today = today or date.today()
    prev_first = budget_service.shift_month(first, -1)

    transactions = _month_transactions(first)
    prev_transactions = _month_transactions(prev_first)
    summary = summarize(transactions)
    prev = summarize(prev_transactions)

    income, expense, savings = summary["income"], summary["expense"], summary["net"]
    level = rate_level(income, savings)
    css, message = LEVELS[level]

    days = days_elapsed(first, today)
    expenses = [t for t in transactions if t.type == EXPENSE]
    months, months_total = six_month_table(first)

    return {
        "income": income,
        "expense": expense,
        "savings": savings,
        "rate": savings_rate(income, savings),
        "level": level,
        "banner_class": css,
        "message": message,
        "comparison": {
            "has_previous": prev["count"] > 0,
            "prev_label": prev_first.strftime("%B %Y"),
            "expense_change": expense - prev["expense"],
            "expense_change_pct": percent_change(expense, prev["expense"]),
            "savings_change": savings - prev["net"],
        },
        "categories": top_categories(transactions, prev_transactions, expense),
        "days": days,
        "daily_average": (
            (expense / days).quantize(Decimal("0.01")) if days > 0 else None
        ),
        "biggest": max(
            expenses, key=lambda t: (t.amount, t.date, t.id), default=None
        ),
        "months": months,
        "months_total": months_total,
    }