# Progress

## Done
- Phase 0: project setup
- Phase 1: database models, seed data, model tests
- Phase 2: Transactions CRUD
- Phase 3: Categories
- Phase 4: Filters, summary cards, daily/monthly totals
- Phase 5: Budgets (overall and per category, alerts, copy from previous month)
- Phase 6: Dashboard (month cards, budget alerts, income vs expense bar, category doughnut, 6-month trend, latest transactions)

## Next
- Phase 7: Savings insights (savings = income - expense, savings rate, top spending categories)

## Notes
- Stack: Python, Flask, SQLite (SQLAlchemy), Chart.js 4.4.1 (CDN), pytest
- Money uses Numeric(10,2); totals are summed in Python with Decimal (SQLite SUM returns floats)
- Charts get floats only for display; all calculations stay Decimal
- Dashboard is the home page (/); dashboard_service.dashboard_data(first_of_month) returns summary, categories, trend, recent, chart
- Pie groups everything beyond the top 6 categories into "Everything else"
- Chart.js loads from a CDN, so charts need internet (could vendor the file in Phase 8/10)
- Validation lives in app/services/*_service.py; reports in report_service.py
- Category type is locked once it has transactions
- Deleting a category also deletes its budgets; the flash message says how many
- Budgets: only expenses count; one budget per month+category; alert levels <80 ok, 80-99 warning, >=100 over
- Filters use GET query strings; a chosen month overrides From/To
- After edit/delete, the app returns to the unfiltered list (could preserve filters in Phase 8)
- No CSRF protection yet; add in Phase 8 (Flask-WTF)
- Shared test data: `seeded` fixture in tests/conftest.py