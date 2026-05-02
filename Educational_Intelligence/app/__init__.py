"""
app/__init__.py — Flask Application Factory
"""
from flask import Flask
from flask.json.provider import DefaultJSONProvider
from decimal import Decimal
from datetime import date, datetime
from .config import Config
from .db import close_db
from .routes.auth      import auth_bp
from .routes.student   import student_bp
from .routes.teacher   import teacher_bp
from .routes.analytics import analytics_bp
from .routes.admin     import admin_bp
from .routes.main      import main_bp

class CustomJSONProvider(DefaultJSONProvider):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        if isinstance(obj, (date, datetime)):
            return obj.isoformat()
        return super().default(obj)

def create_app():
    app = Flask(
        __name__,
        template_folder='../templates',
        static_folder='../static'
    )
    app.config.from_object(Config)
    app.json = CustomJSONProvider(app)

    # Tear down DB connection after each request
    app.teardown_appcontext(close_db)

    # Register blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp,   url_prefix='/student')
    app.register_blueprint(teacher_bp,   url_prefix='/teacher')
    app.register_blueprint(analytics_bp, url_prefix='/analytics')
    app.register_blueprint(admin_bp,     url_prefix='/admin')

    return app
