from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.extensions import db
from app.models import Category, Transaction
from app.services import transaction_service as service

bp = Blueprint("transactions", __name__, url_prefix="/transactions")


def _categories():
    return Category.query.order_by(Category.type, Category.name).all()


def _render_form(mode, form, errors, transaction=None, status=200):
    return (
        render_template(
            "transaction_form.html",
            mode=mode,
            form=form,
            errors=errors,
            categories=_categories(),
            transaction=transaction,
        ),
        status,
    )


@bp.route("/")
def list_transactions():
    filters, errors = service.parse_filters(request.args)
    transactions = service.list_transactions(filters)
    has_filters = any(request.args.get(k) for k in service.FILTER_KEYS)
    return render_template(
        "transactions.html",
        transactions=transactions,
        summary=service.summarize(transactions),
        args=request.args,
        errors=errors,
        categories=_categories(),
        has_filters=has_filters,
    )


@bp.route("/new", methods=["GET", "POST"])
def add_transaction():
    if request.method == "POST":
        cleaned, errors = service.validate_transaction_data(request.form)
        if errors:
            return _render_form("add", request.form, errors, status=400)
        service.create_transaction(cleaned)
        flash("Transaction added.", "success")
        return redirect(url_for("transactions.list_transactions"))

    defaults = {"date": date.today().isoformat(), "type": "expense"}
    return _render_form("add", defaults, {})


@bp.route("/<int:transaction_id>/edit", methods=["GET", "POST"])
def edit_transaction(transaction_id):
    transaction = db.get_or_404(Transaction, transaction_id)

    if request.method == "POST":
        cleaned, errors = service.validate_transaction_data(request.form)
        if errors:
            return _render_form(
                "edit", request.form, errors, transaction=transaction, status=400
            )
        service.update_transaction(transaction, cleaned)
        flash("Transaction updated.", "success")
        return redirect(url_for("transactions.list_transactions"))

    form = {
        "type": transaction.type,
        "amount": f"{transaction.amount:.2f}",
        "category_id": transaction.category_id,
        "date": transaction.date.isoformat(),
        "note": transaction.note or "",
    }
    return _render_form("edit", form, {}, transaction=transaction)


@bp.route("/<int:transaction_id>/delete", methods=["POST"])
def delete_transaction(transaction_id):
    transaction = db.get_or_404(Transaction, transaction_id)
    service.delete_transaction(transaction)
    flash("Transaction deleted.", "success")
    return redirect(url_for("transactions.list_transactions"))