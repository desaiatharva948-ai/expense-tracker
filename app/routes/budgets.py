from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.extensions import db
from app.models import Budget, Category, EXPENSE
from app.services import budget_service as service

bp = Blueprint("budgets", __name__, url_prefix="/budgets")


def _current_month():
    today = date.today()
    return date(today.year, today.month, 1)


def _redirect_to_month(year, month):
    return redirect(url_for("budgets.list_budgets", month=f"{year}-{month:02d}"))


def _render_form(mode, form, errors, budget=None, status=200):
    month_label = None
    if budget is not None:
        month_label = date(budget.year, budget.month, 1).strftime("%B %Y")
    categories = (
        Category.query.filter_by(type=EXPENSE).order_by(Category.name).all()
    )
    return (
        render_template(
            "budget_form.html",
            mode=mode,
            form=form,
            errors=errors,
            budget=budget,
            month_label=month_label,
            categories=categories,
        ),
        status,
    )


@bp.route("/")
def list_budgets():
    first = service.parse_month(request.args.get("month"), default=_current_month())
    prev_first = service.shift_month(first, -1)
    next_first = service.shift_month(first, 1)
    return render_template(
        "budgets.html",
        overview=service.month_overview(first),
        month_str=service.month_key(first),
        month_label=first.strftime("%B %Y"),
        prev_month=service.month_key(prev_first),
        next_month=service.month_key(next_first),
        prev_label=prev_first.strftime("%B %Y"),
    )


@bp.route("/new", methods=["GET", "POST"])
def add_budget():
    if request.method == "POST":
        cleaned, errors = service.validate_new_budget(request.form)
        if errors:
            return _render_form("add", request.form, errors, status=400)
        service.create_budget(cleaned)
        flash("Budget saved.", "success")
        return _redirect_to_month(cleaned["year"], cleaned["month"])

    first = service.parse_month(request.args.get("month"), default=_current_month())
    return _render_form("add", {"month": service.month_key(first)}, {})


@bp.route("/<int:budget_id>/edit", methods=["GET", "POST"])
def edit_budget(budget_id):
    budget = db.get_or_404(Budget, budget_id)

    if request.method == "POST":
        cleaned, errors = service.validate_limit(request.form)
        if errors:
            return _render_form(
                "edit", request.form, errors, budget=budget, status=400
            )
        service.update_budget(budget, cleaned)
        flash("Budget updated.", "success")
        return _redirect_to_month(budget.year, budget.month)

    form = {"limit_amount": f"{budget.limit_amount:.2f}"}
    return _render_form("edit", form, {}, budget=budget)


@bp.route("/<int:budget_id>/delete", methods=["POST"])
def delete_budget(budget_id):
    budget = db.get_or_404(Budget, budget_id)
    year, month = budget.year, budget.month
    service.delete_budget(budget)
    flash("Budget deleted.", "success")
    return _redirect_to_month(year, month)


@bp.route("/copy", methods=["POST"])
def copy_budgets():
    target = service.parse_month(request.form.get("month"), default=_current_month())
    source = service.shift_month(target, -1)
    copied = service.copy_budgets(source, target)
    if copied:
        noun = "budget" if copied == 1 else "budgets"
        flash(f"Copied {copied} {noun} from {source:%B %Y}.", "success")
    else:
        flash(f"Nothing to copy from {source:%B %Y}.", "info")
    return redirect(url_for("budgets.list_budgets", month=service.month_key(target)))