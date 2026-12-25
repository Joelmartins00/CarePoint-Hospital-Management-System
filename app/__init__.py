import os

from flask import Flask, render_template
from config import Config
from app.models import db


def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)

    # Create the instance directory only when using SQLite.
    # Vercel uses PostgreSQL and has a read-only filesystem.
    if app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite"):
        os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)

    from app.routes import main
    app.register_blueprint(main)

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def internal_server_error(error):
        db.session.rollback()
        return render_template("500.html"), 500

    with app.app_context():
        db.create_all()

    return app