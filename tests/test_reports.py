from decimal import Decimal

from app.services import report_service


def test_daily_totals(app, seeded):
    with app.app_context():
        rows, total = report_service.daily_totals(2026, 11)
    assert [r["date"].day for r in rows] == [15, 2, 1]  # newest first
    assert total["income"] == Decimal("5000")
    assert total["expense"] == Decimal("250")
    assert total["net"] == Decimal("4750")


def test_monthly_totals(app, seeded):
    with app.app_context():
        rows, total = report_service.monthly_totals(2026)
    assert len(rows) == 12
    assert rows[9]["expense"] == Decimal("100")    # October
    assert rows[10]["income"] == Decimal("5000")   # November
    assert rows[10]["expense"] == Decimal("250")
    assert rows[0]["net"] == Decimal("0")          # January is empty
    assert total["net"] == Decimal("4650")


def test_daily_page(client, seeded):
    response = client.get("/reports/totals?month=2026-11")
    assert response.status_code == 200
    assert b"November 2026" in response.data
    assert b"4750.00" in response.data


def test_monthly_page(client, seeded):
    response = client.get("/reports/totals?view=monthly&year=2026")
    assert response.status_code == 200
    assert b"4650.00" in response.data


def test_invalid_month_falls_back_to_current(client):
    response = client.get("/reports/totals?month=garbage")
    assert response.status_code == 200