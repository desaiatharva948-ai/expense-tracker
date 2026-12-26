from calendar import monthrange
from collections import defaultdict
from datetime import date
from decimal import Decimal

from app.models import Transaction, EXPENSE
from app.services import budget_service
from app.services.transaction_service import summarize

TOP_CATEGORIES = 6
TREND_MONTHS = 6
OTHER_LABEL = "Everything else"
RECENT_COUNT = 5


def _month_end(first):
    return first.replace(day=monthrange(first.year, first.month)[1])


def _transactions_between(start, end):
    return Transaction.query.filter(
        Transaction.date >= start, Transaction.date <= end
    ).all()


def category_breakdown(transactions, total_expense):
    """Expense per category, biggest first. Small ones are grouped together."""
    totals = defaultdict(Decimal)
    for t in transactions:
        if t.type == EXPENSE:
            totals[t.category.name] += t.amount

    items = sorted(totals.items(), key=lambda item: (-item[1], item[0].lower()))
    if len(items) > TOP_CATEGORIES:
        rest = sum((amount for _, amount in items[TOP_CATEGORIES:]), Decimal("0"))
        items = items[:TOP_CATEGORIES] + [(OTHER_LABEL, rest)]

    return [
        {
            "name": name,
            "amount": amount,
            "percent": (amount * 100 / total_expense).quantize(Decimal("0.1")),
        }
        for name, amount in items
    ]


def trend(first, months=TREND_MONTHS):
    """Income and expense for each of the last `months` months, oldest first."""
    start = budget_service.shift_month(first, -(months - 1))

    buckets = {}  # dicts keep insertion order, so this stays oldest first
    cursor = start
    for _ in range(months):
        buckets[(cursor.year, cursor.month)] = {
            "income": Decimal("0"),
            "expense": Decimal("0"),
        }
        cursor = budget_service.shift_month(cursor, 1)

    for t in _transactions_between(start, _month_end(first)):
        buckets[(t.date.year, t.date.month)][t.type] += t.amount

    return [
        {
            "label": date(year, month, 1).strftime("%b %Y"),
            "income": values["income"],
            "expense": values["expense"],
        }
        for (year, month), values in buckets.items()
    ]


def _chart_data(summary, categories, trend_rows):
    """Plain floats and strings for Chart.js (display only)."""
    return {
        "overview": {
            "labels": ["Income", "Expense"],
            "values": [float(summary["income"]), float(summary["expense"])],
        },
        "categories": {
            "labels": [c["name"] for c in categories],
            "values": [float(c["amount"]) for c in categories],
        },
        "trend": {
            "labels": [r["label"] for r in trend_rows],
            "income": [float(r["income"]) for r in trend_rows],
            "expense": [float(r["expense"]) for r in trend_rows],
        },
    }


def dashboard_data(first):
    """Everything the dashboard needs for the month starting on `first`."""
    transactions = _transactions_between(first, _month_end(first))
    summary = summarize(transactions)
    categories = category_breakdown(transactions, summary["expense"])
    trend_rows = trend(first)
    recent = sorted(transactions, key=lambda t: (t.date, t.id), reverse=True)

    return {
        "summary": summary,
        "categories": categories,
        "trend": trend_rows,
        "recent": recent[:RECENT_COUNT],
        "chart": _chart_data(summary, categories, trend_rows),
    }