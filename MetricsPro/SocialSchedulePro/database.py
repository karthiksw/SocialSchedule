"""
Database initialization module to prevent table redefinition issues
"""
import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass

# Global database instance
db = SQLAlchemy(model_class=Base)

def create_app():
    """Application factory pattern to avoid import conflicts"""
    app = Flask(__name__)
    
    # App configuration
    app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "postgresql://postgres:root@localhost:5432/mydb6")
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_recycle": 300,
        "pool_pre_ping": True,
    }
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    # Initialize database with app
    db.init_app(app)
    
    return app

def init_database(app):
    """Initialize database tables safely"""
    with app.app_context():
        # Import models only when needed
        from models_new import Team, TeamMember, Configuration, Repository, Metric, DataRefresh
        
        try:
            # Try to create tables
            db.create_all()
            print("Database initialized successfully")
        except Exception as e:
            print(f"Database error: {e}")
            # If there's an issue, drop and recreate
            db.drop_all()
            db.create_all()
            print("Database recreated successfully")