# Progress

## Done
- Phase 0: project setup
- Phase 1: database models, seed data, model tests
- Phase 2: Transactions CRUD
- Phase 3: Categories
- Phase 4: Filters (type, category, month, date range), summary cards, daily/monthly totals page

## Next
- Phase 5: Budgets (monthly budget, used vs remaining, warn at 80% and 100%)

## Notes
- Stack: Python, Flask, SQLite (SQLAlchemy), Chart.js, pytest
- Money uses Numeric(10,2); totals are summed in Python with Decimal (SQLite SUM returns floats)
- Overall (no-category) budget uniqueness must be checked in service code
- Validation lives in app/services/*_service.py; reports in report_service.py
- Category type is locked once it has transactions
- Deleting a category also deletes its budgets (model cascade); budget UI must warn about this in Phase 5
- Filters use GET query strings; a chosen month overrides From/To
- After edit/delete, the app returns to the unfiltered list (could preserve filters in Phase 8)
- No CSRF protection yet; add in Phase 8 (Flask-WTF)
- Shared test data: `seeded` fixture in tests/conftest.py