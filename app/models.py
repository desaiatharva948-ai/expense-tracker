
from datetime import date, datetime, timezone

from sqlalchemy import CheckConstraint, UniqueConstraint

from app.extensions import db

INCOME = "income"
EXPENSE = "expense"


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    type = db.Column(db.String(10), nullable=False)

    transactions = db.relationship("Transaction", back_populates="category")
    budgets = db.relationship(
        "Budget", back_populates="category", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("type IN ('income', 'expense')", name="ck_category_type"),
        UniqueConstraint("name", "type", name="uq_category_name_type"),
    )

    def __repr__(self):
        return f"<Category {self.name} ({self.type})>"


class Transaction(db.Model):
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    type = db.Column(db.String(10), nullable=False)
    category_id = db.Column(
        db.Integer, db.ForeignKey("categories.id"), nullable=False
    )
    date = db.Column(db.Date, nullable=False, default=date.today, index=True)
    note = db.Column(db.String(200))
    created_at = db.Column(
    db.DateTime(timezone=True),
    default=lambda: datetime.now(timezone.utc)
    )

    category = db.relationship("Category", back_populates="transactions")

    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_transaction_amount_positive"),
        CheckConstraint("type IN ('income', 'expense')", name="ck_transaction_type"),
    )

    def __repr__(self):
        return f"<Transaction {self.type} {self.amount} on {self.date}>"


class Budget(db.Model):
    __tablename__ = "budgets"

    id = db.Column(db.Integer, primary_key=True)
    month = db.Column(db.Integer, nullable=False)
    year = db.Column(db.Integer, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"))
    limit_amount = db.Column(db.Numeric(10, 2), nullable=False)

    category = db.relationship("Category", back_populates="budgets")

    __table_args__ = (
        CheckConstraint("month BETWEEN 1 AND 12", name="ck_budget_month"),
        CheckConstraint("limit_amount > 0", name="ck_budget_limit_positive"),
        UniqueConstraint(
            "month", "year", "category_id",
            name="uq_budget_period_category"
        ),
    )

    def __repr__(self):
        return f"<Budget {self.month}/{self.year} limit={self.limit_amount}>"
