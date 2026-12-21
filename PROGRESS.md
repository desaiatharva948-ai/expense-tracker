# Progress

## Done
- Phase 0: project setup
- Phase 1: database models, seed data, model tests
- Phase 2: Transactions CRUD
- Phase 3: Categories
- Phase 4: Filters, summary cards, daily/monthly totals
- Phase 5: Budgets (overall and per category, used vs remaining, 80%/100% alerts, copy from previous month)

## Next
- Phase 6: Dashboard and charts (income vs expense, category pie chart, monthly trend)

## Notes
- Stack: Python, Flask, SQLite (SQLAlchemy), Chart.js, pytest
- Money uses Numeric(10,2); totals are summed in Python with Decimal (SQLite SUM returns floats)
- Validation lives in app/services/*_service.py; reports in report_service.py
- Category type is locked once it has transactions
- Deleting a category also deletes its budgets; the flash message says how many
- Budgets: only expenses count; overall budget (category NULL) = all expenses; one budget per month+category (overall uniqueness checked in service code)
- Budget edit changes the limit only
- Alert levels: <80% ok, 80-99% warning, >=100% over (exact Decimal comparison)
- budget_service.month_overview(first_of_month) returns data the Phase 6 dashboard can reuse for budget alerts
- Filters use GET query strings; a chosen month overrides From/To
- After edit/delete, the app returns to the unfiltered list (could preserve filters in Phase 8)
- No CSRF protection yet; add in Phase 8 (Flask-WTF)
- Shared test data: `seeded` fixture in tests/conftest.py