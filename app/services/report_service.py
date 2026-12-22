from calendar import monthrange
from collections import defaultdict
from datetime import date
from decimal import Decimal

from app.models import Transaction


def _bucket():
    return {"income": Decimal("0"), "expense": Decimal("0")}


def _finish(bucket):
    bucket["net"] = bucket["income"] - bucket["expense"]
    return bucket


def _between(start, end):
    return Transaction.query.filter(
        Transaction.date >= start, Transaction.date <= end
    ).all()


def _grand_total(rows):
    total = _bucket()
    for row in rows:
        total["income"] += row["income"]
        total["expense"] += row["expense"]
    return _finish(total)


def daily_totals(year, month):
    """Rows for each day that has transactions (newest first), plus a month total."""
    start = date(year, month, 1)
    end = date(year, month, monthrange(year, month)[1])

    buckets = defaultdict(_bucket)
    for t in _between(start, end):
        buckets[t.date][t.type] += t.amount

    rows = [
        _finish({"date": d, **b}) for d, b in sorted(buckets.items(), reverse=True)
    ]
    return rows, _grand_total(rows)


def monthly_totals(year):
    """Twelve rows (Jan to Dec), plus a year total."""
    buckets = {m: _bucket() for m in range(1, 13)}
    for t in _between(date(year, 1, 1), date(year, 12, 31)):
        buckets[t.date.month][t.type] += t.amount

    rows = [
        _finish({"month": date(year, m, 1), **buckets[m]}) for m in range(1, 13)
    ]
    return rows, _grand_total(rows)