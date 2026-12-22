from datetime import date
from decimal import Decimal

import pytest

from app.extensions import db
from app.models import Budget, Category
from app.services import budget_service


def _category_id(app, name):
    with app.app_context():
        return Category.query.filter_by(name=name).first().id


def _add_budget(app, category_name, limit, month=11, year=2026):
    """Create a budget directly. Pass None as category_name for an overall budget."""
    with app.app_context():
        cid = None
        if category_name:
            cid = Category.query.filter_by(name=category_name).first().id
        b = Budget(month=month, year=year, category_id=cid, limit_amount=Decimal(limit))
        db.session.add(b)
        db.session.commit()
        return b.id


# The `seeded` fixture has Groceries spending of 200 in Nov 2026 (plus 50 Transport)


@pytest.mark.parametrize(
    "limit, level, percent, remaining",
    [
        ("1000", "ok", 20, "800"),
        ("250", "warning", 80, "50"),    # exactly 80% is a warning
        ("201", "warning", 99, "1"),     # 99.5% shows as 99, never 100
        ("200", "over", 100, "0"),       # exactly 100% counts as reached
        ("150", "over", 133, "-50"),
    ],
)
def test_status_levels(app, seeded, limit, level, percent, remaining):
    _add_budget(app, "Groceries", limit)
    with app.app_context():
        overview = budget_service.month_overview(date(2026, 11, 1))
    s = overview["categories"][0]
    assert s["level"] == level
    assert s["percent"] == percent
    assert s["remaining"] == Decimal(remaining)


def test_overall_budget_counts_all_expenses(app, seeded):
    _add_budget(app, None, "1000")
    with app.app_context():
        overview = budget_service.month_overview(date(2026, 11, 1))
    overall = overview["overall"]
    assert overall["spent"] == Decimal("250")  # income and October are excluded
    assert overall["percent"] == 25
    assert overview["categories"] == []


def test_alerts_only_include_non_ok(app, seeded):
    _add_budget(app, "Groceries", "200")    # over
    _add_budget(app, "Transport", "1000")   # ok
    with app.app_context():
        overview = budget_service.month_overview(date(2026, 11, 1))
    assert [a["name"] for a in overview["alerts"]] == ["Groceries"]


def test_add_category_budget(app, client):
    response = client.post(
        "/budgets/new",
        data={
            "month": "2026-11",
            "category_id": _category_id(app, "Groceries"),
            "limit_amount": "5000",
        },
        follow_redirects=True,
    )
    assert b"Budget saved." in response.data
    assert b"Groceries" in response.data
    with app.app_context():
        b = Budget.query.one()
        assert (b.month, b.year, b.limit_amount) == (11, 2026, Decimal("5000"))


def test_overall_budget_and_duplicate_rejected(app, client):
    data = {"month": "2026-11", "category_id": "", "limit_amount": "30000"}
    response = client.post("/budgets/new", data=data, follow_redirects=True)
    assert b"Budget saved." in response.data

    response = client.post("/budgets/new", data=data)
    assert response.status_code == 400
    assert b"already exists" in response.data
    with app.app_context():
        assert Budget.query.count() == 1


def test_duplicate_category_budget_rejected(app, client):
    _add_budget(app, "Groceries", "1000")
    response = client.post(
        "/budgets/new",
        data={
            "month": "2026-11",
            "category_id": _category_id(app, "Groceries"),
            "limit_amount": "2000",
        },
    )
    assert response.status_code == 400
    assert b"already exists" in response.data


def test_income_category_rejected(app, client):
    response = client.post(
        "/budgets/new",
        data={
            "month": "2026-11",
            "category_id": _category_id(app, "Salary"),
            "limit_amount": "1000",
        },
    )
    assert response.status_code == 400
    assert b"expense category" in response.data


def test_invalid_input_rejected(app, client):
    good = {
        "month": "2026-11",
        "category_id": str(_category_id(app, "Groceries")),
        "limit_amount": "1000",
    }
    bad_values = [
        ("limit_amount", "abc"),
        ("limit_amount", "0"),
        ("limit_amount", "-5"),
        ("limit_amount", ""),
        ("month", "bad"),
        ("month", ""),
        ("category_id", "999"),
        ("category_id", "abc"),
    ]
    for field, value in bad_values:
        response = client.post("/budgets/new", data={**good, field: value})
        assert response.status_code == 400, (field, value)
    with app.app_context():
        assert Budget.query.count() == 0


def test_edit_limit_only(app, client):
    bid = _add_budget(app, "Groceries", "1000")
    response = client.post(
        f"/budgets/{bid}/edit", data={"limit_amount": "2500.50"}, follow_redirects=True
    )
    assert b"Budget updated." in response.data
    with app.app_context():
        b = db.session.get(Budget, bid)
        assert b.limit_amount == Decimal("2500.50")
        assert (b.month, b.year) == (11, 2026)

    assert client.post(f"/budgets/{bid}/edit", data={"limit_amount": "0"}).status_code == 400
    assert client.get("/budgets/999/edit").status_code == 404


def test_delete_budget(app, client):
    bid = _add_budget(app, "Groceries", "1000")
    response = client.post(f"/budgets/{bid}/delete", follow_redirects=True)
    assert b"Budget deleted." in response.data
    with app.app_context():
        assert db.session.get(Budget, bid) is None


def test_copy_budgets_skips_existing(app, client):
    _add_budget(app, "Groceries", "1000", month=10)
    _add_budget(app, None, "30000", month=10)
    _add_budget(app, "Groceries", "777", month=11)  # already set for November

    response = client.post(
        "/budgets/copy", data={"month": "2026-11"}, follow_redirects=True
    )
    assert b"Copied 1 budget from October 2026." in response.data
    with app.app_context():
        november = Budget.query.filter_by(month=11, year=2026).all()
        assert len(november) == 2
        groceries = [b for b in november if b.category_id is not None][0]
        assert groceries.limit_amount == Decimal("777")  # not overwritten


def test_copy_with_nothing_to_copy(client):
    response = client.post(
        "/budgets/copy", data={"month": "2026-11"}, follow_redirects=True
    )
    assert b"Nothing to copy from October 2026." in response.data


def test_page_shows_warning(app, seeded):
    _add_budget(app, "Groceries", "250")  # 200 of 250 = 80%
    client = app.test_client()
    response = client.get("/budgets/?month=2026-11")
    assert response.status_code == 200
    assert b"Groceries" in response.data
    assert b"80%" in response.data
    assert b"flash-warning" in response.data


def test_page_invalid_month_falls_back(client):
    assert client.get("/budgets/?month=garbage").status_code == 200


def test_month_helpers():
    assert budget_service.shift_month(date(2026, 1, 1), -1) == date(2025, 12, 1)
    assert budget_service.shift_month(date(2026, 12, 1), 1) == date(2027, 1, 1)
    assert budget_service.parse_month("2026-11") == date(2026, 11, 1)
    assert budget_service.parse_month("nope") is None
    assert budget_service.parse_month("1800-01") is None
    assert budget_service.parse_month("nope", default=date(2026, 1, 1)) == date(2026, 1, 1)


def test_deleting_category_removes_its_budgets(app, client):
    with app.app_context():
        c = Category(name="Pets", type="expense")
        db.session.add(c)
        db.session.commit()
        cid = c.id
        db.session.add(
            Budget(month=11, year=2026, category_id=cid, limit_amount=Decimal("500"))
        )
        db.session.commit()

    response = client.post(f"/categories/{cid}/delete", follow_redirects=True)
    assert b"1 budget(s) were also removed" in response.data
    with app.app_context():
        assert Budget.query.count() == 0