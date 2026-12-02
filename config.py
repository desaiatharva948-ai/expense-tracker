
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    BASE_DIR = BASE_DIR
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-later")

    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(
        BASE_DIR, "instance", "expense_tracker.db"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    CURRENCY_SYMBOL = "₹"
