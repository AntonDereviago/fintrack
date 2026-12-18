from flask import Flask
from sqlalchemy import create_engine
import os

from flask_jwt_extended import JWTManager
from dotenv import load_dotenv

from fintrack.routes import main
from fintrack.auth.routes import auth
from fintrack.accounts.routes import accounts
from fintrack.config import get_database_url

from datetime import timedelta


def create_app() -> Flask:
    load_dotenv()
    secret_key = os.getenv('FLASK_SECRET_KEY')
    jwt_secret_key = os.getenv('JWT_SECRET_KEY')
    if not secret_key or not secret_key.strip():
        raise RuntimeError("Required configuration is missing")
    app = Flask(__name__)
    app.config['SECRET_KEY'] = secret_key
    app.config["JWT_SECRET_KEY"] = jwt_secret_key
    if not jwt_secret_key or not jwt_secret_key.strip():
        raise RuntimeError("JWT_SECRET_KEY is missing")
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=15)
    app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(days=7)
    JWTManager(app)
    db_url = get_database_url()
    engine = create_engine(db_url)
    app.extensions["sqlalchemy_engine"] = engine
    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(accounts)
    return app

    
    
