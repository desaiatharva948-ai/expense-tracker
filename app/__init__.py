
import os

from flask import Flask, render_template

from config import Config
from app.extensions import db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(
    os.path.join(app.config["BASE_DIR"], "instance"),
    exist_ok=True
    )

    db.init_app(app)

    from app import models  # noqa: F401
    from app.seed import seed_default_categories

    with app.app_context():
        db.create_all()
        seed_default_categories()

    @app.route("/")
    def home():
        return render_template("home.html")

    return app
