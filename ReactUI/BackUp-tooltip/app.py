import os
import json
import atexit
import sys
import urllib3
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_migrate import Migrate
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
import logging
from logging.handlers import TimedRotatingFileHandler

# Ensure logs directory exists
os.makedirs('logs', exist_ok=True)

log_formatter = logging.Formatter('%(asctime)s %(levelname)s [%(name)s] %(message)s')

file_handler = TimedRotatingFileHandler(
    'logs/app.log',
    when='midnight',  # Rotate at midnight (can be changed to 'S' for every server restart if needed)
    interval=1,
    backupCount=7,    # Keep 7 days of logs
    encoding='utf-8',
    utc=True
)
file_handler.setFormatter(log_formatter)

console_handler = logging.StreamHandler()
console_handler.setFormatter(log_formatter)

logging.basicConfig(
    level=logging.INFO,
    handlers=[file_handler, console_handler]
)

# Import centralized configuration
from config import get_config, setup_database
from database_new import create_app, init_database_indexes, db

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

try:
    # Get configuration
    config_class = get_config()
    
    # Create the app using centralized configuration
    app = create_app(config_class)

    # Initialize Flask-Migrate
    migrate = Migrate(app, db)

    # EXPLICIT FILTER REGISTRATION - Ensure safe_strftime is always available
    @app.template_filter('safe_strftime')
    def safe_strftime_filter(dt, format_str='%B %d, %Y at %I:%M %p'):
        """Safely format datetime, handling both datetime objects and strings"""
        if not dt:
            return 'Never'
        if hasattr(dt, 'strftime'):
            return dt.strftime(format_str)
        if isinstance(dt, str):
            try:
                from datetime import datetime
                for fmt in ['%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S.%f', '%Y-%m-%dT%H:%M:%S']:
                    try:
                        parsed_dt = datetime.strptime(dt, fmt)
                        return parsed_dt.strftime(format_str)
                    except ValueError:
                        continue
                return dt
            except:
                return str(dt)
        return str(dt)

    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

    # Add template context functions for navigation
    @app.context_processor
    def inject_navigation_data():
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

    # Initialize database, register routes, and services inside app context
    with app.app_context():
        # Import models first
        from github_model import Team, TeamMember, Configuration, Repository, Metric, DataRefresh, BatchJobAudit, BatchJobConfig
        from models_new import JiraBugClassification, JiraIssuesByType, JiraOpenClosedTrend, JiraDeveloperDetails, JiraSprintCompletionRate, JiraBurndown, JiraVelocity, JiraSprintProgress, JiraCustomerSupportIssues, JiraReleaseDetails, JiraIssueCycleTime
        db.create_all()
        # Import and register blueprints
        from routes import main_bp, should_disable_metrics_dashboard
        app.register_blueprint(main_bp)
        # Add template context function for metrics dashboard
        @app.context_processor
        def inject_disable_metrics_dashboard():
            selected_team_id = session.get('selected_team_id')
            disable_metrics_dashboard = False
            if selected_team_id:
                team = Team.query.get(selected_team_id)
                if team:
                    disable_metrics_dashboard = should_disable_metrics_dashboard(team)
            return dict(disable_metrics_dashboard=disable_metrics_dashboard)
        # Initialize services
        try:
            print("Initializing background services...")
            if init_database_indexes():
                print("PostgreSQL indexes initialized")
            from services.centralized_data_service import centralized_data_service
            centralized_data_service.init_app(app)
            print("Centralized data service initialized")
            from services.batch_scheduler import batch_scheduler
            batch_scheduler.init_app(app)
            batch_scheduler.start()
            print("Batch scheduler started")
            print("All services initialized successfully")

            # Programmatically check if the scheduler is running
            scheduler_status = batch_scheduler.get_job_status()
            if scheduler_status['scheduler_running']:
                print(f"[Scheduler Status] Scheduler is RUNNING. Jobs: {len(scheduler_status['jobs'])}")
                for job in scheduler_status['jobs']:
                    print(f"  - Job ID: {job['id']}, Name: {job['name']}, Next Run: {job['next_run']}")
            else:
                print("[Scheduler Status] Scheduler is STOPPED.")
        except Exception as e:
            print(f"Failed to initialize services: {e}")

    def cleanup_services():
        try:
            print("Cleaning up services...")
            from services.batch_scheduler import batch_scheduler
            if hasattr(batch_scheduler, 'is_running') and batch_scheduler.is_running:
                batch_scheduler.stop()
            print("Services cleaned up successfully")
        except Exception as e:
            print(f"Error during cleanup: {e}")
    atexit.register(cleanup_services)


    if __name__ == '__main__':
        print("Starting Performance Insights Dashboard...")
        app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)

except Exception as e:
    print(f"Error starting application: {str(e)}")
    print("Check the error message above and verify your configuration")
    sys.exit(1)
