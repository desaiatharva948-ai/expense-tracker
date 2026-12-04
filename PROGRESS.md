
# Progress

## Done
- Phase 0: project setup
- Phase 1: database models, seed data, model tests
- Phase 2: Transactions CRUD
- Phase 3: Categories (add/rename/delete, duplicate check, delete blocked when in use)

## Next
- Phase 4: Filters and tracking (date, month, category, type; daily and monthly totals)

## Notes
- Stack: Python, Flask, SQLite (SQLAlchemy), Chart.js, pytest
- Money uses Numeric(10,2); DB constraints enforce positive amounts
- Overall (no-category) budget uniqueness must be checked in service code
- Validation lives in app/services/*_service.py
- Category type is locked once it has transactions
- Deleting a category also deletes its budgets (model cascade); budget UI must warn about this in Phase 5
- No CSRF protection yet; add in Phase 8 (Flask-WTF)
