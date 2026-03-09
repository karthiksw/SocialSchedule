import os
import json
import logging
import atexit
from flask import Flask

# Import centralized configuration
from config import get_config, setup_database
from database_new import create_app, init_database_indexes

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Get configuration
config_class = get_config()

# Create the app using centralized configuration
app = create_app()

print(f"🔍 Filter check after create_app(): {'safe_strftime' in app.jinja_env.filters}")

# NO ProxyFix middleware - commenting this out to test
# app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Add template context functions for navigation
@app.context_processor
def inject_navigation_data():
    """Inject navigation data into all templates"""
    # Import here to avoid circular imports
    from github_model import Team
    from flask import session
    
    def get_all_teams():
        return Team.query.all()
    
    def get_current_team():
        if session.get('selected_team_id'):
            return Team.query.get(session['selected_team_id'])
        return None
    
    return dict(
        get_all_teams=get_all_teams,
        get_current_team=get_current_team
    )

print(f"🔍 Filter check after context processor: {'safe_strftime' in app.jinja_env.filters}")

# Initialize database and register routes
with app.app_context():
    # Import models first
    from github_model import Team, TeamMember, Configuration, Repository, Metric, DataRefresh, BatchJobAudit, BatchJobConfig, MetricEnhanced
    
    from database_new import db
    db.create_all()
    
    print(f"🔍 Filter check before blueprint: {'safe_strftime' in app.jinja_env.filters}")
    
    # Import and register blueprints - this makes routes available for both app and testing
    from routes import main_bp
    app.register_blueprint(main_bp)
    
    print(f"🔍 Filter check after blueprint: {'safe_strftime' in app.jinja_env.filters}")

# Only run the server when called directly
if __name__ == '__main__':
    print("🎯 Starting Debug Performance Insights Dashboard...")
    print(f"🔍 Final filter check: {'safe_strftime' in app.jinja_env.filters}")
    
    try:
        # Setup and validate database
        if not setup_database():
            print("❌ Database setup failed. Check config.py settings.")
            exit(1)
        
        print("✅ Models imported successfully")
        print("✅ Database tables created successfully")
        print("✅ Routes registered successfully")
        
        # Run the Flask app using configuration settings (debug port = main port + 2)
        debug_port = config_class.APP_PORT + 2
        app.run(
            host=config_class.APP_HOST, 
            port=debug_port, 
            debug=True,  # Enable debug for more details
            use_reloader=False  # Disable reloader to prevent scheduler duplication
        )
        
    except Exception as e:
        print(f"❌ Application failed to start: {e}")
        import traceback
        traceback.print_exc() 