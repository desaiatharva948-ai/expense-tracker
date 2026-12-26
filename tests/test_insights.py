from datetime import date
from decimal import Decimal

import pytest

from app.extensions import db
from app.models import Category, Transaction
from app.services import insights_service

NOV = date(2026, 11, 1)

# `seeded` fixture: Nov 2026 income 5000, expenses Groceries 200 and Transport 50.
# Oct 2026 has one Groceries expense of 100 and no income.


def test_month_savings_and_rate(app, seeded):
    with app.app_context():
        data = insights_service.insights_data(NOV, today=date(2026, 12, 25))
    assert data["income"] == Decimal("5000")
    assert data["expense"] == Decimal("250")
    assert data["savings"] == Decimal("4750")
    assert data["rate"] == Decimal("95.0")
    assert data["level"] == "great"


@pytest.mark.parametrize(
    "income, savings, level",
    [
        ("1000", "200", "great"),      # exactly 20%
        ("1000", "199", "good"),       # 19.9% is not rounded up
        ("1000", "100", "good"),       # exactly 10%
        ("1000", "99", "low"),
        ("1000", "0", "low"),
        ("1000", "-1", "negative"),
        ("0", "0", "none"),
    ],
)
def test_rate_levels(income, savings, level):
    assert insights_service.rate_level(Decimal(income), Decimal(savings)) == level


def test_savings_rate_values():
    assert insights_service.savings_rate(Decimal("3000"), Decimal("1000")) == Decimal("33.3")
    assert insights_service.savings_rate(Decimal("1000"), Decimal("-250")) == Decimal("-25.0")
    assert insights_service.savings_rate(Decimal("0"), Decimal("-50")) is None


def test_percent_change():
    assert insights_service.percent_change(Decimal("250"), Decimal("100")) == Decimal("150.0")
    assert insights_service.percent_change(Decimal("50"), Decimal("200")) == Decimal("-75.0")
    assert insights_service.percent_change(Decimal("50"), Decimal("0")) is None


def test_comparison_with_previous_month(app, seeded):
    with app.app_context():
        data = insights_service.insights_data(NOV, today=date(2026, 12, 25))
    comparison = data["comparison"]
    assert comparison["has_previous"] is True
    assert comparison["prev_label"] == "October 2026"
    assert comparison["expense_change"] == Decimal("150")
    assert comparison["expense_change_pct"] == Decimal("150.0")
    assert comparison["savings_change"] == Decimal("4850")  # 4750 - (-100)


def test_top_categories_with_change(app, seeded):
    with app.app_context():
        data = insights_service.insights_data(NOV, today=date(2026, 12, 25))
    groceries, transport = data["categories"]
    assert groceries["name"] == "Groceries"
    assert groceries["percent"] == Decimal("80.0")
    assert groceries["previous"] == Decimal("100")
    assert groceries["change"] == Decimal("100")
    assert transport["name"] == "Transport"
    assert transport["previous"] == Decimal("0")
    assert transport["change"] == Decimal("50")


def test_top_categories_limited_to_five(app):
    with app.app_context():
        cats = (
            Category.query.filter_by(type="expense")
            .order_by(Category.id)
            .limit(7)
            .all()
        )
        for i, c in enumerate(cats):
            db.session.add(
                Transaction(
                    amount=Decimal(80 - i * 10),
                    type="expense",
                    category_id=c.id,
                    date=date(2026, 12, 5),
                )
            )
        db.session.commit()
        data = insights_service.insights_data(date(2026, 12, 1), today=date(2026, 12, 25))
    assert len(data["categories"]) == 5
    assert data["categories"][0]["amount"] == Decimal("80")


def test_daily_average_and_days_elapsed(app, seeded):
    with app.app_context():
        mid = insights_service.insights_data(NOV, today=date(2026, 11, 10))
        past = insights_service.insights_data(NOV, today=date(2026, 12, 25))
        future = insights_service.insights_data(NOV, today=date(2026, 10, 1))
    assert mid["days"] == 10
    assert mid["daily_average"] == Decimal("25.00")
    assert past["days"] == 30
    assert past["daily_average"] == Decimal("8.33")  # 250 / 30
    assert future["days"] == 0
    assert future["daily_average"] is None


def test_biggest_expense(app, seeded):
    with app.app_context():
        data = insights_service.insights_data(NOV, today=date(2026, 12, 25))
        biggest = data["biggest"]
        assert biggest.amount == Decimal("200")
        assert biggest.note == "Nov groceries"  # the income of 5000 is ignored


def test_six_month_table(app, seeded):
    with app.app_context():
        data = insights_service.insights_data(NOV, today=date(2026, 12, 25))
    rows = data["months"]
    assert [r["label"] for r in rows][-2:] == ["Oct 2026", "Nov 2026"]
    assert len(rows) == 6
    october, november = rows[-2], rows[-1]
    assert october["savings"] == Decimal("-100")
    assert october["rate"] is None  # no income that month
    assert november["savings"] == Decimal("4750")
    assert november["rate"] == Decimal("95.0")
    assert data["months_total"] == Decimal("4650")


def test_insights_page(client, seeded):
    response = client.get("/insights/?month=2026-11")
    assert response.status_code == 200
    assert b"November 2026" in response.data
    assert b"95.0%" in response.data
    assert b"4750.00" in response.data
    assert b"Great job" in response.data
    assert b"Groceries" in response.data


def test_insights_empty_month(client):
    response = client.get("/insights/?month=2030-01")
    assert response.status_code == 200
    assert b"No income recorded" in response.data
    assert b"No expenses in January 2030" in response.data


def test_insights_invalid_month_falls_back(client):
    assert client.get("/insights/?month=garbage").status_code == 200