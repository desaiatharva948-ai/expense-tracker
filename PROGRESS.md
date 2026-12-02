# Progress

## Done
- Phase 0: project setup
- Phase 1: database models, seed data, model tests
- Phase 2: Transactions CRUD (routes, service layer, templates, validation, tests)

## Next
- Phase 3: Categories (add/edit/delete custom categories)

## Notes
- Stack: Python, Flask, SQLite (SQLAlchemy), Chart.js, pytest
- Money uses Numeric(10,2); DB constraints enforce positive amounts
- Overall (no-category) budget uniqueness must be checked in service code
- Validation lives in app/services/transaction_service.py
- No CSRF protection yet; add in Phase 8 (Flask-WTF)