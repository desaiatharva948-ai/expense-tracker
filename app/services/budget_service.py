from calendar import monthrange
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from app.extensions import db
from app.models import Budget, Category, Transaction, EXPENSE

MAX_LIMIT = Decimal("99999999.99")
WARN_PERCENT = 80


# ---------- Month helpers ----------

def parse_month(raw, default=None):
    """'2026-11' -> date(2026, 11, 1). Returns `default` if invalid."""
    try:
        first = datetime.strptime((raw or "").strip(), "%Y-%m").date()
    except ValueError:
        return default
    if not 1900 <= first.year <= 2100:
        return default
    return first


def month_key(first):
    return f"{first.year}-{first.month:02d}"


def shift_month(first, delta):
    index = first.year * 12 + (first.month - 1) + delta
    return date(index // 12, index % 12 + 1, 1)


# ---------- Validation ----------

def validate_limit(form):
    """Returns (cleaned, errors) for the limit field only."""
    raw = (form.get("limit_amount") or "").strip()
    try:
        amount = Decimal(raw).quantize(Decimal("0.01"))
    except InvalidOperation:
        return {}, {"limit_amount": "Enter a valid number, for example 5000."}
    if amount <= 0:
        return {}, {"limit_amount": "Limit must be greater than zero."}
    if amount > MAX_LIMIT:
        return {}, {"limit_amount": "Limit is too large."}
    return {"limit_amount": amount}, {}


def validate_new_budget(form):
    """Validate the add form. Returns (cleaned, errors)."""
    cleaned = {}
    errors = {}

    first = parse_month(form.get("month"))
    if first is None:
        errors["month"] = "Choose a valid month."
    else:
        cleaned["month"] = first.month
        cleaned["year"] = first.year

    raw_cat = (form.get("category_id") or "").strip()
    if raw_cat:
        try:
            category = db.session.get(Category, int(raw_cat))
        except (ValueError, OverflowError):
            category = None
        if category is None or category.type != EXPENSE:
            errors["category_id"] = (
                "Choose an expense category, or leave it as Overall."
            )
        else:
            cleaned["category_id"] = category.id
    else:
        cleaned["category_id"] = None  # overall budget

    limit_cleaned, limit_errors = validate_limit(form)
    cleaned.update(limit_cleaned)
    errors.update(limit_errors)

    # One budget per month and category (also covers "overall", where category is NULL)
    if "month" not in errors and "category_id" not in errors:
        query = Budget.query.filter_by(month=cleaned["month"], year=cleaned["year"])
        if cleaned["category_id"] is None:
            query = query.filter(Budget.category_id.is_(None))
        else:
            query = query.filter(Budget.category_id == cleaned["category_id"])
        if query.first() is not None:
            errors["category_id"] = (
                "A budget for this month and category already exists. Edit it instead."
            )

    return cleaned, errors


# ---------- Create, update, delete, copy ----------

def create_budget(cleaned):
    budget = Budget(**cleaned)
    db.session.add(budget)
    db.session.commit()
    return budget


def update_budget(budget, cleaned):
    budget.limit_amount = cleaned["limit_amount"]
    db.session.commit()
    return budget


def delete_budget(budget):
    db.session.delete(budget)
    db.session.commit()


def copy_budgets(source_first, target_first):
    """Copy budgets from one month to another, skipping ones that already exist.
    Returns how many were copied."""
    existing = {
        b.category_id
        for b in Budget.query.filter_by(
            year=target_first.year, month=target_first.month
        )
    }
    copied = 0
    for b in Budget.query.filter_by(
        year=source_first.year, month=source_first.month
    ).all():
        if b.category_id in existing:
            continue
        db.session.add(
            Budget(
                month=target_first.month,
                year=target_first.year,
                category_id=b.category_id,
                limit_amount=b.limit_amount,
            )
        )
        copied += 1
    db.session.commit()
    return copied


# ---------- Used vs remaining ----------

def _spending(first):
    """Total expense and expense per category for the month (exact Decimals)."""
    last = first.replace(day=monthrange(first.year, first.month)[1])
    total = Decimal("0")
    by_category = defaultdict(lambda: Decimal("0"))
    rows = Transaction.query.filter(
        Transaction.type == EXPENSE,
        Transaction.date >= first,
        Transaction.date <= last,
    ).all()
    for t in rows:
        total += t.amount
        by_category[t.category_id] += t.amount
    return total, by_category


def _status(budget, name, spent):
    limit = budget.limit_amount
    if spent >= limit:
        level = "over"
    elif spent * 100 >= limit * WARN_PERCENT:
        level = "warning"
    else:
        level = "ok"
    percent = int(spent * 100 / limit)  # rounded down, so 99.9% never shows as 100%
    return {
        "budget": budget,
        "name": name,
        "limit": limit,
        "spent": spent,
        "remaining": limit - spent,
        "percent": percent,
        "bar_percent": min(percent, 100),
        "level": level,
    }


def month_overview(first):
    """Everything the budgets page (and later the dashboard) needs for one month."""
    total_spent, by_category = _spending(first)
    overall = None
    categories = []
    for b in Budget.query.filter_by(year=first.year, month=first.month).all():
        if b.category_id is None:
            overall = _status(b, "All expenses", total_spent)
        else:
            spent = by_category.get(b.category_id, Decimal("0"))
            categories.append(_status(b, b.category.name, spent))
    categories.sort(key=lambda s: s["name"].lower())

    everything = ([overall] if overall else []) + categories
    return {
        "overall": overall,
        "categories": categories,
        "alerts": [s for s in everything if s["level"] != "ok"],
        "total_spent": total_spent,
    }