import os
import logging
from datetime import datetime
from flask import Flask, g
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create DeclarativeBase class
class Base(DeclarativeBase):
    pass

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "pizza_restaurant_secret_key")

# Configure ProxyFix for proper URL generation
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Initialize CSRF protection
csrf = CSRFProtect(app)

# Configure CSRF exemptions
app.config['WTF_CSRF_CHECK_DEFAULT'] = False

# Database configuration
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///restaurant.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    'pool_pre_ping': True,
    "pool_recycle": 300,
    'pool_size': 5,
    'max_overflow': 0,
    'pool_timeout': 30
}

# Initialize SQLAlchemy with app
db = SQLAlchemy(model_class=Base)
db.init_app(app)

# Configure login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'

# Import and register blueprints after app context is ready
with app.app_context():
    from auth import auth_bp
    from routes import (
        main_bp, inventory_bp, recipes_bp,
        waste_bp, finances_bp, reports_bp, clients_bp, products_bp
    )
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(inventory_bp, url_prefix='/inventory')
    app.register_blueprint(recipes_bp, url_prefix='/recipes')
    app.register_blueprint(waste_bp, url_prefix='/waste')
    app.register_blueprint(finances_bp, url_prefix='/finances')
    app.register_blueprint(reports_bp, url_prefix='/reports')
    app.register_blueprint(clients_bp, url_prefix='/clients')
    app.register_blueprint(products_bp, url_prefix='/products')
    
    # Register admin blueprint after app context is ready
    try:
        from admin_routes import admin_bp
        app.register_blueprint(admin_bp)
    except ImportError as e:
        print(f"Warning: Could not import admin blueprint: {e}")
    
    # Register online menu blueprint
    try:
        from online_menu_routes import menu_bp
        app.register_blueprint(menu_bp)
    except ImportError as e:
        print(f"Warning: Could not import menu blueprint: {e}")

# Setup user loader for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    from models import User
    return User.query.get(int(user_id))

# Add datetime and other utilities to all templates
@app.context_processor
def inject_utilities():
    return {
        'now': datetime.now(),
        'zip': zip,
        'enumerate': enumerate,
        'len': len
    }
