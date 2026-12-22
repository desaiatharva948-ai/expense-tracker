from datetime import date
from decimal import Decimal

from app.extensions import db
from app.models import Budget, Category, Transaction
from app.services import dashboard_service

NOV = date(2026, 11, 1)


# The `seeded` fixture: Nov 2026 has income 5000 and expenses 200 (Groceries)
# and 50 (Transport). Oct 2026 has a 100 Groceries expense.


def test_month_summary_and_recent(app, seeded):
    with app.app_context():
        data = dashboard_service.dashboard_data(NOV)
        notes = [t.note for t in data["recent"]]
    summary = data["summary"]
    assert summary["income"] == Decimal("5000")
    assert summary["expense"] == Decimal("250")
    assert summary["net"] == Decimal("4750")
    assert summary["count"] == 3
    assert notes == ["Nov groceries", "Nov bus", "Nov salary"]  # newest first


def test_category_breakdown(app, seeded):
    with app.app_context():
        data = dashboard_service.dashboard_data(NOV)
    rows = data["categories"]
    assert [r["name"] for r in rows] == ["Groceries", "Transport"]  # income excluded
    assert rows[0]["amount"] == Decimal("200")
    assert rows[0]["percent"] == Decimal("80.0")
    assert rows[1]["percent"] == Decimal("20.0")


def test_small_categories_grouped(app):
    with app.app_context():
        cats = (
            Category.query.filter_by(type="expense")
            .order_by(Category.id)
            .limit(8)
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
        data = dashboard_service.dashboard_data(date(2026, 12, 1))
    rows = data["categories"]
    assert len(rows) == 7
    assert rows[0]["amount"] == Decimal("80")
    assert rows[-1]["name"] == "Everything else"
    assert rows[-1]["amount"] == Decimal("30")  # the two smallest: 20 + 10


def test_trend_six_months_oldest_first(app, seeded):
    with app.app_context():
        data = dashboard_service.dashboard_data(NOV)
    rows = data["trend"]
    assert [r["label"] for r in rows] == [
        "Jun 2026", "Jul 2026", "Aug 2026", "Sep 2026", "Oct 2026", "Nov 2026",
    ]
    assert rows[0]["income"] == Decimal("0")
    assert rows[4]["expense"] == Decimal("100")  # October
    assert rows[5]["income"] == Decimal("5000")  # November
    assert rows[5]["expense"] == Decimal("250")


def test_trend_crosses_year_boundary(app):
    with app.app_context():
        data = dashboard_service.dashboard_data(date(2026, 2, 1))
    assert data["trend"][0]["label"] == "Sep 2025"
    assert data["trend"][-1]["label"] == "Feb 2026"


def test_dashboard_page(client, seeded):
    response = client.get("/?month=2026-11")
    assert response.status_code == 200
    assert b"November 2026" in response.data
    assert b"4750.00" in response.data
    assert b"Groceries" in response.data
    assert b'id="chart-data"' in response.data


def test_dashboard_empty_month(client):
    response = client.get("/?month=2030-01")
    assert response.status_code == 200
    assert b"No expenses in January 2030" in response.data


def test_dashboard_invalid_month_falls_back(client):
    assert client.get("/?month=garbage").status_code == 200


def test_budget_alert_shown_on_dashboard(app, client, seeded):
    with app.app_context():
        db.session.add(
            Budget(
                month=11,
                year=2026,
                category_id=seeded["Groceries"],
                limit_amount=Decimal("200"),
            )
        )
        db.session.commit()
    response = client.get("/?month=2026-11")
    assert b"budget fully used" in response.data


def test_home_is_the_dashboard(client):
    response = client.get("/")  # no redirect any more
    assert response.status_code == 200
    assert b"Dashboard" in response.data