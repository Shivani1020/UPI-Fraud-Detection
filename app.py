import os
import logging
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from extensions import db, login_manager
from models import User
from routes import main_bp

logging.basicConfig(level=logging.DEBUG)

def create_app():
    app = Flask(__name__)
    app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

    # -------------------------------
    # SQLite absolute path fix
    # -------------------------------
    db_path = os.path.join(app.instance_path, "fraud_detection.db")
    os.makedirs(app.instance_path, exist_ok=True)

    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # -------------------------------
    # Initialize extensions
    # -------------------------------
    db.init_app(app)

    login_manager.init_app(app)
    login_manager.login_view = "main.login"  # 🔐 redirect if not logged in

    # -------------------------------
    # User loader (Flask-Login)
    # -------------------------------
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # -------------------------------
    # Database + Models
    # -------------------------------
    with app.app_context():
        import models
        db.create_all()

    # -------------------------------
    # Register Blueprint
    # -------------------------------
    app.register_blueprint(main_bp)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
