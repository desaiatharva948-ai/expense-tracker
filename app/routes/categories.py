from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.extensions import db
from app.models import Category, EXPENSE, INCOME
from app.services import category_service as service

bp = Blueprint("categories", __name__, url_prefix="/categories")


def _render_form(mode, form, errors, category=None, status=200):
    locked = category is not None and service.transaction_count(category) > 0
    return (
        render_template(
            "category_form.html",
            mode=mode,
            form=form,
            errors=errors,
            category=category,
            type_locked=locked,
        ),
        status,
    )


@bp.route("/")
def list_categories():
    rows = service.list_categories_with_counts()
    return render_template(
        "categories.html",
        expense=[r for r in rows if r[0].type == EXPENSE],
        income=[r for r in rows if r[0].type == INCOME],
    )


@bp.route("/new", methods=["GET", "POST"])
def add_category():
    if request.method == "POST":
        cleaned, errors = service.validate_category_data(request.form)
        if errors:
            return _render_form("add", request.form, errors, status=400)
        service.create_category(cleaned)
        flash("Category added.", "success")
        return redirect(url_for("categories.list_categories"))

    return _render_form("add", {"type": "expense"}, {})


@bp.route("/<int:category_id>/edit", methods=["GET", "POST"])
def edit_category(category_id):
    category = db.get_or_404(Category, category_id)

    if request.method == "POST":
        cleaned, errors = service.validate_category_data(request.form, category)
        if errors:
            return _render_form(
                "edit", request.form, errors, category=category, status=400
            )
        service.update_category(category, cleaned)
        flash("Category updated.", "success")
        return redirect(url_for("categories.list_categories"))

    form = {"name": category.name, "type": category.type}
    return _render_form("edit", form, {}, category=category)


@bp.route("/<int:category_id>/delete", methods=["POST"])
def delete_category(category_id):
    category = db.get_or_404(Category, category_id)
    ok, message = service.delete_category(category)
    flash(message, "success" if ok else "error")
    return redirect(url_for("categories.list_categories"))