from datetime import date, datetime

from flask import Blueprint, render_template, request

from app.services import report_service as service

bp = Blueprint("reports", __name__, url_prefix="/reports")


@bp.route("/totals")
def totals():
    today = date.today()
    view = "monthly" if request.args.get("view") == "monthly" else "daily"

    if view == "monthly":
        try:
            year = int(request.args.get("year", today.year))
        except ValueError:
            year = today.year
        year = min(max(year, 1900), 2100)
        rows, total = service.monthly_totals(year)
        return render_template(
            "totals.html", view=view, year=year, rows=rows, total=total
        )

    try:
        parsed = datetime.strptime(request.args.get("month", ""), "%Y-%m")
    except ValueError:
        parsed = datetime(today.year, today.month, 1)
    rows, total = service.daily_totals(parsed.year, parsed.month)
    return render_template(
        "totals.html",
        view=view,
        month_str=parsed.strftime("%Y-%m"),
        month_label=parsed.strftime("%B %Y"),
        rows=rows,
        total=total,
    )