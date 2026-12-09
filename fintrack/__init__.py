from flask import Flask
from sqlalchemy import create_engine
import os


from fintrack.routes import main
from fintrack.auth.routes import auth
from fintrack.config import get_database_url


def create_app() -> Flask:
    secret_key = os.getenv('FLASK_SECRET_KEY')
    if not secret_key or not secret_key.strip():
        raise RuntimeError("Required configuration is missing")
    app = Flask(__name__)
    app.config['SECRET_KEY'] = secret_key
    db_url = get_database_url()
    engine = create_engine(db_url)
    app.extensions["sqlalchemy_engine"] = engine
    app.register_blueprint(main)
    app.register_blueprint(auth)
    return app

    
    
