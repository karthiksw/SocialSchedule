import os
import json
import logging
import atexit
from flask import Flask
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix

# Import centralized configuration
from config import get_config, setup_database
from database_new import create_app, init_database_indexes

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Get configuration
config_class = get_config()

# Create the app using centralized configuration
app = create_app()

# Configure CORS to allow requests from React frontend
CORS(app, origins=['http://localhost:5173', 'http://localhost:3000', 'http://127.0.0.1:5173'], supports_credentials=True)

# EXPLICIT FILTER REGISTRATION - Ensure safe_strftime is always available
@app.template_filter('safe_strftime')
def safe_strftime_filter(dt, format_str='%B %d, %Y at %I:%M %p'):
    """Safely format datetime, handling both datetime objects and strings"""
    if not dt:
        return 'Never'
    
    # If it's already a datetime object
    if hasattr(dt, 'strftime'):
        return dt.strftime(format_str)
    
    # If it's a string, try to parse it
    if isinstance(dt, str):
        try:
            from datetime import datetime
            # Try different common formats
            for fmt in ['%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S.%f', '%Y-%m-%dT%H:%M:%S']:
                try:
                    parsed_dt = datetime.strptime(dt, fmt)
                    return parsed_dt.strftime(format_str)
                except ValueError:
                    continue
            return dt  # If parsing fails, return as-is
        except:
            return str(dt)
    
    return str(dt)  # Fallback

app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Add template context functions for navigation
@app.context_processor
def inject_navigation_data():
    """Inject navigation data into all templates"""
    # Import here to avoid circular imports
    from models_new import Team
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

@app.context_processor
def inject_disable_metrics_dashboard():
    from flask import session
    from models_new import Team
    from routes import should_disable_metrics_dashboard
    selected_team_id = session.get('selected_team_id')
    disable_metrics_dashboard = False
    if selected_team_id:
        team = Team.query.get(selected_team_id)
        if team:
            disable_metrics_dashboard = should_disable_metrics_dashboard(team)
    return dict(disable_metrics_dashboard=disable_metrics_dashboard)

# Initialize database and register routes
with app.app_context():
    # Import models first
    from models_new import Team, TeamMember, Configuration, Repository, Metric, DataRefresh, BatchJobAudit, BatchJobConfig, MetricEnhanced
    
    from database_new import db
    db.create_all()
    
    # Import and register blueprints - this makes routes available for both app and testing
    from routes import main_bp
    app.register_blueprint(main_bp)
    
    # Initialize services immediately when app context is available
    try:
        print("🔧 Initializing background services...")
        
        # Initialize PostgreSQL indexes for performance
        if init_database_indexes():
            print("✅ PostgreSQL indexes initialized")
        
        # Initialize and start batch scheduler
        from services.batch_scheduler import batch_scheduler
        batch_scheduler.init_app(app)
        batch_scheduler.start()
        print("✅ Batch scheduler started")
        
        print("🚀 All services initialized successfully")
        
    except Exception as e:
        print(f"❌ Failed to initialize services: {e}")

def initialize_services():
    """Initialize PostgreSQL indexes and batch scheduler"""
    try:
        print("🔧 Initializing background services...")
        
        # Initialize PostgreSQL indexes for performance
        if init_database_indexes():
            print("✅ PostgreSQL indexes initialized")
        
        # Initialize and start batch scheduler
        from services.batch_scheduler import batch_scheduler
        batch_scheduler.init_app(app)
        batch_scheduler.start()
        print("✅ Batch scheduler started")
        
        print("🚀 All services initialized successfully")
        
    except Exception as e:
        print(f"❌ Failed to initialize services: {e}")

# Cleanup function for application shutdown
def cleanup_services():
    """Clean up services when application shuts down"""
    try:
        print("🧹 Cleaning up services...")
        from services.batch_scheduler import batch_scheduler
        if hasattr(batch_scheduler, 'is_running') and batch_scheduler.is_running:
            batch_scheduler.stop()
        print("✅ Services cleaned up successfully")
    except Exception as e:
        print(f"⚠️ Error during cleanup: {e}")

# Register cleanup function
atexit.register(cleanup_services)

# Only initialize services and run the server when called directly
if __name__ == '__main__':
    print("🎯 Starting Performance Insights Dashboard (PostgreSQL-only)...")
    print(f"📝 Using configuration from config.py")
    
    try:
        # Setup and validate database
        if not setup_database():
            print("❌ Database setup failed. Check config.py settings.")
            exit(1)
        
        print("✅ Models imported successfully")
        print("✅ Database tables created successfully")
        print("✅ Routes registered successfully")
        print("✅ Background services already initialized")
            
        # Run the Flask app using configuration settings
        app.run(
            host=config_class.APP_HOST, 
            port=config_class.APP_PORT, 
            debug=config_class.DEBUG, 
            use_reloader=False  # Disable reloader to prevent scheduler duplication
        )
        
    except KeyboardInterrupt:
        print("\n🛑 Application interrupted by user")
        cleanup_services()
    except Exception as e:
        print(f"❌ Application failed to start: {e}")
        print("💡 Try running 'python config.py' to check your configuration")
        cleanup_services()
