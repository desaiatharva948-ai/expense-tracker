from datetime import date
from decimal import Decimal

from app.extensions import db
from app.models import Category, Transaction


def _category_id(app, name):
    with app.app_context():
        return Category.query.filter_by(name=name).first().id


def _make_category(app, name, c_type="expense"):
    with app.app_context():
        c = Category(name=name, type=c_type)
        db.session.add(c)
        db.session.commit()
        return c.id


def _add_transaction(app, category_id):
    with app.app_context():
        db.session.add(
            Transaction(
                amount=Decimal("100"),
                type="expense",
                category_id=category_id,
                date=date(2026, 11, 1),
            )
        )
        db.session.commit()


def test_list_page(client):
    response = client.get("/categories/")
    assert response.status_code == 200
    assert b"Groceries" in response.data
    assert b"Salary" in response.data


def test_add_category(app, client):
    response = client.post(
        "/categories/new",
        data={"name": "  Pet   Care ", "type": "expense"},
        follow_redirects=True,
    )
    assert b"Category added." in response.data
    with app.app_context():
        assert Category.query.filter_by(name="Pet Care", type="expense").count() == 1


def test_add_rejects_empty_name(app, client):
    response = client.post("/categories/new", data={"name": "   ", "type": "expense"})
    assert response.status_code == 400
    assert b"Enter a category name." in response.data
    with app.app_context():
        assert Category.query.count() == 14


def test_add_rejects_duplicate_case_insensitive(app, client):
    response = client.post(
        "/categories/new", data={"name": "groceries", "type": "expense"}
    )
    assert response.status_code == 400
    assert b"already exists" in response.data
    with app.app_context():
        assert Category.query.count() == 14


def test_same_name_allowed_for_other_type(app, client):
    # "Gift" exists as income, so an expense "Gift" is fine
    response = client.post(
        "/categories/new",
        data={"name": "Gift", "type": "expense"},
        follow_redirects=True,
    )
    assert b"Category added." in response.data
    with app.app_context():
        assert Category.query.count() == 15


def test_rename_category(app, client):
    cid = _make_category(app, "Pets")
    response = client.post(
        f"/categories/{cid}/edit",
        data={"name": "Pet Care", "type": "expense"},
        follow_redirects=True,
    )
    assert b"Category updated." in response.data
    with app.app_context():
        assert db.session.get(Category, cid).name == "Pet Care"


def test_cannot_change_type_when_in_use(app, client):
    cid = _category_id(app, "Groceries")
    _add_transaction(app, cid)
    response = client.post(
        f"/categories/{cid}/edit", data={"name": "Groceries", "type": "income"}
    )
    assert response.status_code == 400
    assert b"Cannot change the type" in response.data
    with app.app_context():
        assert db.session.get(Category, cid).type == "expense"


def test_delete_unused_category(app, client):
    cid = _make_category(app, "Pets")
    response = client.post(f"/categories/{cid}/delete", follow_redirects=True)
    assert b"deleted." in response.data
    with app.app_context():
        assert db.session.get(Category, cid) is None


def test_cannot_delete_category_in_use(app, client):
    cid = _category_id(app, "Groceries")
    _add_transaction(app, cid)
    response = client.post(f"/categories/{cid}/delete", follow_redirects=True)
    assert b"Cannot delete" in response.data
    with app.app_context():
        assert db.session.get(Category, cid) is not None


def test_custom_category_appears_in_transaction_form(app, client):
    _make_category(app, "Pet Care")
    response = client.get("/transactions/new")
    assert b"Pet Care" in response.data