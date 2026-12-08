from flask import Flask
from sqlalchemy import create_engine


from fintrack.routes import main
from fintrack.auth.routes import auth
from fintrack.config import get_database_url


def create_app() -> Flask:
    app = Flask(__name__)
    db_url = get_database_url()
    engine = create_engine(db_url)
    app.extensions["sqlalchemy_engine"] = engine
    app.register_blueprint(main)
    app.register_blueprint(auth)
    return app

    
    
