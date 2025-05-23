import os

class Config:
    """Base configuration class"""
    SECRET_KEY = os.environ.get("SESSION_SECRET", "pizza_restaurant_secret_key")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///restaurant.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        "pool_recycle": 300,
    }

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    
    # Set this to True in production
    # SESSION_COOKIE_SECURE = True
    # REMEMBER_COOKIE_SECURE = True

# Configuration dictionary
config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
}

# Current configuration
current_config = config_by_name[os.environ.get('FLASK_ENV', 'development')]
