from flask import Blueprint, render_template

main = Blueprint("main", __name__)

@main.get("/")
def index() -> str:
    return render_template(
        'index.html',
        title="Personal Finance Manager"
        )

@main.get("/about")
def about() -> str:
    return render_template(
        'about.html',
        info = 'Main Information About FinTracker'
        )

