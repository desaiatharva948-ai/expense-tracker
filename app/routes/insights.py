from datetime import date

from flask import Blueprint, render_template, request

from app.services import budget_service, insights_service

bp = Blueprint("insights", __name__, url_prefix="/insights")


@bp.route("/")
def index():
    today = date.today()
    first = budget_service.parse_month(
        request.args.get("month"), default=date(today.year, today.month, 1)
    )
    return render_template(
        "insights.html",
        data=insights_service.insights_data(first, today),
        month_str=budget_service.month_key(first),
        month_label=first.strftime("%B %Y"),
        prev_month=budget_service.month_key(budget_service.shift_month(first, -1)),
        next_month=budget_service.month_key(budget_service.shift_month(first, 1)),
    )