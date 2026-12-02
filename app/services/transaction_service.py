from datetime import datetime
from decimal import Decimal, InvalidOperation

from app.extensions import db
from app.models import Category, Transaction, EXPENSE, INCOME

MAX_AMOUNT = Decimal("99999999.99")
MAX_NOTE_LENGTH = 200


def validate_transaction_data(form):
    """Check raw form data. Returns (cleaned_data, errors)."""
    cleaned = {}
    errors = {}

    # Type
    t_type = (form.get("type") or "").strip()
    if t_type not in (INCOME, EXPENSE):
        errors["type"] = "Choose income or expense."
    cleaned["type"] = t_type

    # Amount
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

    # Date
    raw_date = (form.get("date") or "").strip()
    try:
        cleaned["date"] = datetime.strptime(raw_date, "%Y-%m-%d").date()
    except ValueError:
        errors["date"] = "Choose a valid date."

    # Category (must exist and match the transaction type)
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

    # Note (optional)
    note = (form.get("note") or "").strip()
    if len(note) > MAX_NOTE_LENGTH:
        errors["note"] = f"Note must be {MAX_NOTE_LENGTH} characters or fewer."
    cleaned["note"] = note or None

    return cleaned, errors


def list_transactions():
    return Transaction.query.order_by(
        Transaction.date.desc(), Transaction.id.desc()
    ).all()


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