
from app.extensions import db
from app.models import Category, EXPENSE, INCOME

DEFAULT_CATEGORIES = [
    # Expenses
    ("Food & Dining", EXPENSE),
    ("Groceries", EXPENSE),
    ("Transport", EXPENSE),
    ("Rent", EXPENSE),
    ("Utilities", EXPENSE),
    ("Health", EXPENSE),
    ("Shopping", EXPENSE),
    ("Entertainment", EXPENSE),
    ("Education", EXPENSE),
    ("Other", EXPENSE),

    # Income
    ("Salary", INCOME),
    ("Freelance", INCOME),
    ("Gift", INCOME),
    ("Other Income", INCOME),
]


def seed_default_categories():
    """Insert default categories if the table is empty."""

    if Category.query.first() is not None:
        return 0

    for name, cat_type in DEFAULT_CATEGORIES:
        db.session.add(Category(name=name, type=cat_type))

    db.session.commit()

    return len(DEFAULT_CATEGORIES)
