from flask import Flask
from fintrack.routes import main


def create_app() -> Flask:
    app = Flask(__name__)
    app.register_blueprint(main)
    return app

    
    
