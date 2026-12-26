from calendar import monthrange
from datetime import datetime
from decimal import Decimal, InvalidOperation

from app.extensions import db
from app.models import Category, Transaction, EXPENSE, INCOME

MAX_AMOUNT = Decimal("99999999.99")
MAX_NOTE_LENGTH = 200
FILTER_KEYS = ("type", "category_id", "month", "date_from", "date_to")


def validate_transaction_data(form):
    """Check raw form data. Returns (cleaned_data, errors)."""
    cleaned = {}
    errors = {}

    t_type = (form.get("type") or "").strip()
    if t_type not in (INCOME, EXPENSE):
        errors["type"] = "Choose income or expense."
    cleaned["type"] = t_type

    raw_amount = (form.get("amount") or "").strip()
    try:
        amount = Decimal(raw_amount).quantize(Decimal("0.01"))
        if amount <= 0:
            errors["amount"] = "Amount must be greater than zero."
        elif amount > MAX_AMOUNT:
            errors["amount"] = "Amount is too large."
        cleaned["amount"] = amount
    except InvalidOperation:
        errors["amount"] = "Enter a valid number, for example 250.50."

    raw_date = (form.get("date") or "").strip()
    try:
        cleaned["date"] = datetime.strptime(raw_date, "%Y-%m-%d").date()
    except ValueError:
        errors["date"] = "Choose a valid date."

    try:
        category = db.session.get(Category, int(form.get("category_id", "")))
    except (TypeError, ValueError):
        category = None
    if category is None:
        errors["category_id"] = "Choose a category."
    elif t_type in (INCOME, EXPENSE) and category.type != t_type:
        errors["category_id"] = f"This category is not an {t_type} category."
    else:
        cleaned["category_id"] = category.id

    note = (form.get("note") or "").strip()
    if len(note) > MAX_NOTE_LENGTH:
        errors["note"] = f"Note must be {MAX_NOTE_LENGTH} characters or fewer."
    cleaned["note"] = note or None

    return cleaned, errors


def _parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_filters(args):
    """Read filter values from the query string. Returns (filters, errors).

    Invalid values are ignored (not applied) and reported in `errors`.
    A chosen month overrides the From/To dates.
    """
    filters = {"type": "", "category_id": None, "date_from": None, "date_to": None}
    errors = {}

    t_type = (args.get("type") or "").strip()
    if t_type in (INCOME, EXPENSE):
        filters["type"] = t_type
    elif t_type:
        errors["type"] = "Type filter is not valid."

    raw_cat = (args.get("category_id") or "").strip()
    if raw_cat:
        try:
            filters["category_id"] = int(raw_cat)
        except ValueError:
            errors["category_id"] = "Category filter is not valid."

    raw_month = (args.get("month") or "").strip()
    if raw_month:
        try:
            first = datetime.strptime(raw_month, "%Y-%m").date()
            filters["date_from"] = first
            filters["date_to"] = first.replace(
                day=monthrange(first.year, first.month)[1]
            )
        except ValueError:
            errors["month"] = "Month is not valid."

    if filters["date_from"] is None:  # no valid month, so use From/To
        raw_from = (args.get("date_from") or "").strip()
        raw_to = (args.get("date_to") or "").strip()
        if raw_from:
            filters["date_from"] = _parse_date(raw_from)
            if filters["date_from"] is None:
                errors["date_from"] = "From date is not valid."
        if raw_to:
            filters["date_to"] = _parse_date(raw_to)
            if filters["date_to"] is None:
                errors["date_to"] = "To date is not valid."
        if (
            filters["date_from"]
            and filters["date_to"]
            and filters["date_from"] > filters["date_to"]
        ):
            errors["date_range"] = "From date must be on or before the To date."
            filters["date_from"] = filters["date_to"] = None

    return filters, errors


def list_transactions(filters=None):
    query = Transaction.query
    if filters:
        if filters.get("type"):
            query = query.filter(Transaction.type == filters["type"])
        if filters.get("category_id"):
            query = query.filter(Transaction.category_id == filters["category_id"])
        if filters.get("date_from"):
            query = query.filter(Transaction.date >= filters["date_from"])
        if filters.get("date_to"):
            query = query.filter(Transaction.date <= filters["date_to"])
    return query.order_by(Transaction.date.desc(), Transaction.id.desc()).all()


def summarize(transactions):
    """Totals for a list of transactions."""
    income = sum((t.amount for t in transactions if t.type == INCOME), Decimal("0"))
    expense = sum((t.amount for t in transactions if t.type == EXPENSE), Decimal("0"))
    return {
        "income": income,
        "expense": expense,
        "net": income - expense,
        "count": len(transactions),
    }


def create_transaction(cleaned):
    transaction = Transaction(**cleaned)
    db.session.add(transaction)
    db.session.commit()
    return transaction


def update_transaction(transaction, cleaned):
    for field, value in cleaned.items():
        setattr(transaction, field, value)
    db.session.commit()
    return transaction


def delete_transaction(transaction):
    db.session.delete(transaction)
    db.session.commit()


def summarize(transactions):
    """Calculate income, expenses, net balance and transaction count."""

    income = Decimal("0")
    expense = Decimal("0")

    for transaction in transactions:
        if transaction.type == INCOME:
            income += transaction.amount
        elif transaction.type == EXPENSE:
            expense += transaction.amount

    return {
        "income": income,
        "expense": expense,
        "net": income - expense,
        "count": len(transactions),
    }
