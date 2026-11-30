
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Budget, Category, Transaction


def test_default_categories_seeded(app):
    with app.app_context():
        assert Category.query.count() == 14
        assert Category.query.filter_by(type="income").count() == 4


def test_create_transaction(app):
    with app.app_context():
        cat = Category.query.filter_by(name="Groceries").first()

        t = Transaction(
            amount=Decimal("250.50"),
            type="expense",
            category_id=cat.id,
            date=date(2026, 11, 20),
            note="Weekly shopping",
        )

        db.session.add(t)
        db.session.commit()

        saved = Transaction.query.first()

        assert saved.amount == Decimal("250.50")
        assert saved.category.name == "Groceries"


def test_negative_amount_rejected(app):
    with app.app_context():
        cat = Category.query.first()

        db.session.add(
            Transaction(
                amount=Decimal("-5"),
                type="expense",
                category_id=cat.id
            )
        )

        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()


def test_create_budget(app):
    with app.app_context():
        cat = Category.query.filter_by(name="Food & Dining").first()

        b = Budget(
            month=11,
            year=2026,
            category_id=cat.id,
            limit_amount=Decimal("5000")
        )

        db.session.add(b)
        db.session.commit()

        assert Budget.query.first().category.name == "Food & Dining"


def test_duplicate_category_rejected(app):
    with app.app_context():
        db.session.add(
            Category(name="Groceries", type="expense")
        )

        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()
