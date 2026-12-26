from sqlalchemy import func

from app.extensions import db
from app.models import Budget, Category, Transaction, EXPENSE, INCOME

MAX_NAME_LENGTH = 50


def list_categories_with_counts():
    """Returns a list of (category, transaction_count) tuples."""
    return (
        db.session.query(Category, func.count(Transaction.id))
        .outerjoin(Transaction, Transaction.category_id == Category.id)
        .group_by(Category.id)
        .order_by(Category.type, Category.name)
        .all()
    )


def transaction_count(category):
    return Transaction.query.filter_by(category_id=category.id).count()


def validate_category_data(form, category=None):
    """Check raw form data. Pass `category` when editing. Returns (cleaned, errors)."""
    cleaned = {}
    errors = {}

    c_type = (form.get("type") or "").strip()
    if c_type not in (INCOME, EXPENSE):
        errors["type"] = "Choose income or expense."
    cleaned["type"] = c_type

    # Collapse repeated spaces: "  Pet   Care " -> "Pet Care"
    name = " ".join((form.get("name") or "").split())
    if not name:
        errors["name"] = "Enter a category name."
    elif len(name) > MAX_NAME_LENGTH:
        errors["name"] = f"Name must be {MAX_NAME_LENGTH} characters or fewer."
    cleaned["name"] = name

    # Duplicate check, case-insensitive, within the same type
    if "name" not in errors and "type" not in errors:
        query = Category.query.filter(
            func.lower(Category.name) == name.lower(),
            Category.type == c_type,
        )
        if category is not None:
            query = query.filter(Category.id != category.id)
        if query.first() is not None:
            errors["name"] = f'A {c_type} category named "{name}" already exists.'

    # Changing type would break existing transactions
    if (
        category is not None
        and "type" not in errors
        and c_type != category.type
        and transaction_count(category) > 0
    ):
        errors["type"] = "Cannot change the type of a category that has transactions."

    return cleaned, errors


def create_category(cleaned):
    category = Category(**cleaned)
    db.session.add(category)
    db.session.commit()
    return category


def update_category(category, cleaned):
    for field, value in cleaned.items():
        setattr(category, field, value)
    db.session.commit()
    return category


def delete_category(category):
    """Returns (ok, message). Refuses if any transaction uses the category."""
    count = transaction_count(category)
    if count > 0:
        noun = "transaction uses" if count == 1 else "transactions use"
        return False, (
            f'Cannot delete "{category.name}": {count} {noun} it. '
            "Move or delete those transactions first."
        )
    name = category.name
    budget_count = Budget.query.filter_by(category_id=category.id).count()
    db.session.delete(category)
    db.session.commit()

    message = f'Category "{name}" deleted.'
    if budget_count:
        message += f" Its {budget_count} budget(s) were also removed."
    return True, message