import os
import json
import logging
import atexit
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_migrate import Migrate

# Import centralized configuration
from config import get_config, setup_database
from database_new import create_app, init_database_indexes, db
from services.batch_scheduler import BatchScheduler
from services.centralized_data_service import CentralizedDataService
# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Get configuration
config_class = get_config()

# Create the app using centralized configuration
app = create_app()

# Initialize Flask-Migrate
migrate = Migrate(app, db)

# EXPLICIT FILTER REGISTRATION - Ensure filters are always available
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

@app.template_filter('safe_round')
def safe_round_filter(value, precision=1):
    """Safely round a value, handling None, undefined, and non-numeric values"""
    try:
        if value is None or value == '' or str(value).lower() in ['none', 'undefined', 'null']:
            return 0.0
        return round(float(value), precision)
    except (ValueError, TypeError):
        return 0.0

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
        
        # Initialize services
        print("\n=== Initializing Services ===")
        print("🔄 Setting up batch scheduler...")
        batch_scheduler = BatchScheduler()
        batch_scheduler.init_app(app)  # Initialize the scheduler with app context
        print("✅ Batch scheduler initialized")

        # Start the scheduler
        print("\n=== Starting Scheduler ===")
        try:
            print("🔄 Starting batch scheduler...")
            batch_scheduler.start()
            print("✅ Batch scheduler started successfully")
            print(f"📊 Scheduler status: {batch_scheduler.get_job_status()}")
        except Exception as e:
            print(f"❌ Error starting scheduler: {e}")
            import traceback
            traceback.print_exc()

        # Register the scheduler with the app
        app.batch_scheduler = batch_scheduler
        print("✅ Scheduler registered with app")

        # Initialize other services
        print("\n=== Initializing Other Services ===")
        print("🔄 Setting up centralized data service...")
        centralized_data_service = CentralizedDataService()
        print("✅ Centralized data service initialized")

        # Register services with the app
        app.centralized_data_service = centralized_data_service
        print("✅ Services registered with app")

        print("\n=== Application Ready ===")
        
    except Exception as e:
        print(f"❌ Failed to initialize services: {e}")
        import traceback
        traceback.print_exc()

# Cleanup function for application shutdown
def cleanup_services():
    """Clean up services when application shuts down"""
    try:
        print("🧹 Cleaning up services...")
        from services.batch_scheduler import batch_scheduler
        if hasattr(batch_scheduler, 'is_running') and batch_scheduler.is_running:
            print("🛑 Stopping batch scheduler...")
            batch_scheduler.stop()
            print("✅ Batch scheduler stopped")
        print("✅ Services cleaned up successfully")
    except Exception as e:
        print(f"⚠️ Error during cleanup: {e}")
        import traceback
        traceback.print_exc()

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
