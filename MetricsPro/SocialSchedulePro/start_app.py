#!/usr/bin/env python3
"""
SocialSchedule Pro - Application Entry Point

This is the main entry point for the SocialSchedule Pro application.
Handles proper initialization and startup sequence.
"""

from database_new import create_app
from flask import session

# Create app instance using the modern database setup
app = create_app()

# Import models and routes within app context to avoid conflicts
with app.app_context():
    try:
        # Import models
        from models_new import Team, TeamMember, Configuration, Repository, Metric, DataRefresh, BatchJobAudit, BatchJobConfig, MetricEnhanced
        
        # Import routes 
        from routes import main_bp
        app.register_blueprint(main_bp)
        
        # Initialize database tables
        from database_new import db
        db.create_all()
        
        print("✅ Application initialized successfully")
        print(f"🚀 Models loaded: Team, TeamMember, Configuration, Repository, Metric, DataRefresh, MetricEnhanced")
        print(f"🌐 Routes registered: main_bp")
        
    except Exception as e:
        print(f"❌ Error during initialization: {e}")
        print("🔧 Attempting to fix database issues...")
        
        # Try to fix database conflicts
        from database_new import db
        try:
            db.drop_all()
            db.create_all()
            print("✅ Database recreated successfully")
        except Exception as db_error:
            print(f"❌ Database error: {db_error}")

def run_app():
    """Run the Flask application"""
    print("🚀 Starting SocialSchedule Pro...")
    print("📊 Navigate to: http://127.0.0.1:5000")
    print("👥 Select 'Development Team 2' for sample data")
    
    app.run(
        host='0.0.0.0', 
        port=5000, 
        debug=True,
        use_reloader=False  # Prevent double startup in debug mode
    )

if __name__ == '__main__':
    run_app() 