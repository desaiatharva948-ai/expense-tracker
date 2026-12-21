import os

from flask import Flask, redirect, url_for

from config import Config
from app.extensions import db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    os.makedirs(os.path.join(app.config["BASE_DIR"], "instance"), exist_ok=True)

    db.init_app(app)

    from app import models  # noqa: F401
    from app.seed import seed_default_categories
    from app.routes.transactions import bp as transactions_bp
    from app.routes.categories import bp as categories_bp
    from app.routes.reports import bp as reports_bp
    from app.routes.budgets import bp as budgets_bp

    app.register_blueprint(transactions_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(budgets_bp)

    with app.app_context():
        db.create_all()
        seed_default_categories()

    @app.context_processor
    def inject_currency():
        return {"currency": app.config["CURRENCY_SYMBOL"]}

    @app.route("/")
    def home():
        # Becomes the dashboard in Phase 6
        return redirect(url_for("transactions.list_transactions"))

    return app