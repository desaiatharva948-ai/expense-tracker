
import pytest

from datetime import date
from decimal import Decimal

from app.models import Category, Transaction

from app import create_app
from app.extensions import db
from config import Config


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


@pytest.fixture
def app():
    app = create_app(TestConfig)
    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def seeded(app):
    """Four transactions across October and November 2026."""
    with app.app_context():
        ids = {
            name: Category.query.filter_by(name=name).first().id
            for name in ("Groceries", "Transport", "Salary")
        }
        db.session.add_all([
            Transaction(amount=Decimal("100"), type="expense", category_id=ids["Groceries"],
                        date=date(2026, 10, 5), note="Oct groceries"),
            Transaction(amount=Decimal("50"), type="expense", category_id=ids["Transport"],
                        date=date(2026, 11, 2), note="Nov bus"),
            Transaction(amount=Decimal("200"), type="expense", category_id=ids["Groceries"],
                        date=date(2026, 11, 15), note="Nov groceries"),
            Transaction(amount=Decimal("5000"), type="income", category_id=ids["Salary"],
                        date=date(2026, 11, 1), note="Nov salary"),
        ])
        db.session.commit()
    return ids
