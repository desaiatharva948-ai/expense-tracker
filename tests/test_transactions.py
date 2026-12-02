from datetime import date
from decimal import Decimal

from app.extensions import db
from app.models import Category, Transaction


def _category_id(app, name):
    with app.app_context():
        return Category.query.filter_by(name=name).first().id


def _form(app, **overrides):
    data = {
        "type": "expense",
        "amount": "250.50",
        "category_id": _category_id(app, "Groceries"),
        "date": "2026-11-20",
        "note": "Weekly shopping",
    }
    data.update(overrides)
    return data


def _add_transaction(app):
    with app.app_context():
        t = Transaction(
            amount=Decimal("100"),
            type="expense",
            category_id=Category.query.filter_by(name="Groceries").first().id,
            date=date(2026, 11, 1),
            note="Original",
        )
        db.session.add(t)
        db.session.commit()
        return t.id


def test_list_empty(client):
    response = client.get("/transactions/")
    assert response.status_code == 200
    assert b"No transactions yet" in response.data


def test_add_transaction(app, client):
    response = client.post("/transactions/new", data=_form(app), follow_redirects=True)
    assert b"Transaction added." in response.data
    assert b"Weekly shopping" in response.data
    with app.app_context():
        assert Transaction.query.count() == 1
        assert Transaction.query.first().amount == Decimal("250.50")


def test_add_rejects_invalid_amount(app, client):
    for bad in ["abc", "-5", "0", ""]:
        response = client.post("/transactions/new", data=_form(app, amount=bad))
        assert response.status_code == 400
    with app.app_context():
        assert Transaction.query.count() == 0


def test_add_rejects_category_type_mismatch(app, client):
    # Groceries is an expense category, so marking it as income must fail
    response = client.post("/transactions/new", data=_form(app, type="income"))
    assert response.status_code == 400
    assert b"not an income category" in response.data
    with app.app_context():
        assert Transaction.query.count() == 0


def test_edit_transaction(app, client):
    tid = _add_transaction(app)
    response = client.post(
        f"/transactions/{tid}/edit",
        data=_form(app, amount="999.99", note="Changed"),
        follow_redirects=True,
    )
    assert b"Transaction updated." in response.data
    with app.app_context():
        t = db.session.get(Transaction, tid)
        assert t.amount == Decimal("999.99")
        assert t.note == "Changed"


def test_delete_transaction(app, client):
    tid = _add_transaction(app)
    response = client.post(f"/transactions/{tid}/delete", follow_redirects=True)
    assert b"Transaction deleted." in response.data
    with app.app_context():
        assert db.session.get(Transaction, tid) is None


def test_edit_missing_returns_404(client):
    assert client.get("/transactions/999/edit").status_code == 404