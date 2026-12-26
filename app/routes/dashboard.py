from datetime import date

from flask import Blueprint, current_app, render_template, request

from app.services import budget_service, dashboard_service

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def index():
    today = date.today()
    first = budget_service.parse_month(
        request.args.get("month"), default=date(today.year, today.month, 1)
    )

    data = dashboard_service.dashboard_data(first)
    chart = data["chart"]
    chart["currency"] = current_app.config["CURRENCY_SYMBOL"]

    return render_template(
        "dashboard.html",
        data=data,
        chart=chart,
        overview=budget_service.month_overview(first),
        month_str=budget_service.month_key(first),
        month_label=first.strftime("%B %Y"),
        prev_month=budget_service.month_key(budget_service.shift_month(first, -1)),
        next_month=budget_service.month_key(budget_service.shift_month(first, 1)),
    )