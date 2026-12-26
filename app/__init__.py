import os

from flask import Flask

from config import Config
from app.extensions import db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    os.makedirs(os.path.join(app.config["BASE_DIR"], "instance"), exist_ok=True)

    db.init_app(app)

    from app import models  # noqa: F401
    from app.seed import seed_default_categories
    from app.routes.dashboard import bp as dashboard_bp
    from app.routes.transactions import bp as transactions_bp
    from app.routes.categories import bp as categories_bp
    from app.routes.reports import bp as reports_bp
    from app.routes.budgets import bp as budgets_bp
    from app.routes.insights import bp as insights_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(budgets_bp)
    app.register_blueprint(insights_bp)

    with app.app_context():
        db.create_all()
        seed_default_categories()

    @app.context_processor
    def inject_currency():
        return {"currency": app.config["CURRENCY_SYMBOL"]}

    return app