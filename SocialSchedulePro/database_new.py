"""
Database Configuration and Setup for Performance Insights Dashboard

This module handles the PostgreSQL database configuration, connection management,
and schema initialization for the Performance Insights Dashboard. It provides
a centralized database setup for the Flask application with proper connection
pooling and error handling.

Features:
- PostgreSQL-only architecture (migrated from dual PostgreSQL+MongoDB)
- SQLAlchemy ORM with Flask-SQLAlchemy integration
- Automatic database schema creation and migration support
- Connection pooling and session management
- Environment-based configuration for different deployment stages

Architecture:
- Single PostgreSQL database for all data storage
- JSONB columns for flexible schema requirements
- Proper indexing for time-series queries
- Foreign key constraints for data integrity
- Cascading deletes for team-based data isolation

Dependencies:
- Flask-SQLAlchemy: ORM and database integration
- psycopg2-binary: PostgreSQL adapter for Python
- SQLAlchemy: Core database toolkit

Environment Variables:
- DATABASE_URL: PostgreSQL connection string
- FLASK_ENV: Environment mode (development/production)

Usage:
    from database_new import db, init_db
    
    # Initialize with Flask app
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
    init_db(app)
    
    # Create all tables
    with app.app_context():
        db.create_all()

Author: Performance Insights Team
Version: 2.0 (PostgreSQL-only)
Last Updated: June 2025
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import logging

# Configure logging for database operations
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global SQLAlchemy instance
# This will be initialized by the Flask application
db = SQLAlchemy()


def init_db(app):
    """
    Initialize the database with the Flask application.
    
    Sets up SQLAlchemy configuration, database connection, and session management.
    Configures connection pooling and query optimization for PostgreSQL.
    
    Args:
        app (Flask): Flask application instance
        
    Configuration:
        - SQLALCHEMY_DATABASE_URI: PostgreSQL connection string
        - SQLALCHEMY_TRACK_MODIFICATIONS: Disabled for performance
        - SQLALCHEMY_ENGINE_OPTIONS: Connection pooling and timeout settings
        
    Connection Pool Settings:
        - pool_size: 10 connections for normal operations
        - max_overflow: 20 additional connections during peak load
        - pool_timeout: 30 seconds timeout for connection acquisition
        - pool_recycle: 3600 seconds connection recycling
        
    Usage:
    app = Flask(__name__)
        app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://...'
        init_db(app)
    """
    try:
        logger.info("Initializing PostgreSQL database connection...")
        
        # Configure SQLAlchemy settings for optimal PostgreSQL performance
        app.config.setdefault('SQLALCHEMY_TRACK_MODIFICATIONS', False)
        app.config.setdefault('SQLALCHEMY_ENGINE_OPTIONS', {
            'pool_size': 10,          # Base connection pool size
            'max_overflow': 20,       # Additional connections during peak load
            'pool_timeout': 30,       # Connection acquisition timeout (seconds)
            'pool_recycle': 3600,     # Connection recycling interval (seconds)
            'pool_pre_ping': True,    # Validate connections before use
        })
        
        # Initialize SQLAlchemy with the Flask app
        db.init_app(app)
        
        logger.info("Database configuration initialized successfully")
        logger.info(f"Database URI: {app.config['SQLALCHEMY_DATABASE_URI'][:50]}...")
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {str(e)}")
        raise


def create_tables(app):
    """
    Create all database tables based on model definitions.
    
    This function creates the complete database schema including all tables,
    indexes, and constraints. It's safe to call multiple times as it only
    creates missing tables and doesn't modify existing ones.
    
    Args:
        app (Flask): Flask application instance with active database configuration
        
    Tables Created:
        - teams: Core organizational units
        - team_members: Individual developers with skills and costs
        - configurations: Tool integration settings
        - repositories: Code repository tracking
        - metrics: Legacy metrics storage (deprecated)
        - metrics_enhanced: Modern JSONB-based metrics
        - data_refreshes: Data synchronization status
        - batch_job_audit: Batch operation audit trail
        - batch_job_config: System configuration parameters
        
    Indexes Created:
        - Primary key indexes (automatic)
        - Foreign key indexes for performance
        - Composite indexes for common query patterns
        - GIN indexes on JSONB columns for advanced querying
        
    Usage:
        with app.app_context():
            create_tables(app)
    """
    try:
        logger.info("Creating database tables...")
        
        # Create all tables defined in models
        db.create_all()
        
        # Verify table creation
        inspector = db.inspect(db.engine)
        tables = inspector.get_table_names()
        
        logger.info(f"Successfully created {len(tables)} tables:")
        for table in sorted(tables):
            logger.info(f"  ✓ {table}")
            
        # Create additional indexes for performance optimization
        _create_performance_indexes()
        
        logger.info("Database schema creation completed successfully")
        
    except Exception as e:
        logger.error(f"Failed to create database tables: {str(e)}")
        raise


def _create_performance_indexes():
    """
    Create additional performance indexes beyond the default ones.
    
    These indexes are specifically designed for the common query patterns
    in the Performance Insights Dashboard, particularly for time-series
    metrics queries and team-based data filtering.
    
    Indexes Created:
        - metrics_enhanced: Team + source + timestamp for dashboard queries
        - metrics_enhanced: Metric type + timestamp for filtering
        - data_refreshes: Team + source for status checks
        - batch_job_audit: Job type + start time for monitoring
        
    Note:
        This function uses raw SQL to create indexes that aren't easily
        expressed in SQLAlchemy model definitions.
    """
    try:
        logger.info("Creating performance optimization indexes...")
        
        # Indexes for metrics_enhanced table (time-series queries)
        indexes = [
            # Team-based metrics filtering with timestamp ordering
            """
            CREATE INDEX IF NOT EXISTS idx_metrics_enh_team_source_time 
            ON metrics_enhanced (team_id, source, timestamp DESC)
            """,
            
            # Metric type filtering with timestamp ordering
            """
            CREATE INDEX IF NOT EXISTS idx_metrics_enh_type_time 
            ON metrics_enhanced (metric_type, timestamp DESC)
            """,
            
            # Team dashboard queries with timestamp ordering
            """
            CREATE INDEX IF NOT EXISTS idx_metrics_enh_team_time 
            ON metrics_enhanced (team_id, timestamp DESC)
            """,
            
            # GIN index for JSONB value queries
            """
            CREATE INDEX IF NOT EXISTS idx_metrics_enh_value_gin 
            ON metrics_enhanced USING GIN (value)
            """,
            
            # Data refresh status queries
            """
            CREATE INDEX IF NOT EXISTS idx_data_refresh_team_source 
            ON data_refreshes (team_id, source)
            """,
            
            # Batch job monitoring queries
            """
            CREATE INDEX IF NOT EXISTS idx_batch_audit_type_time 
            ON batch_job_audit (job_type, start_time DESC)
            """,
        ]
        
        # Execute index creation statements
        for index_sql in indexes:
            try:
                db.session.execute(db.text(index_sql))
                db.session.commit()
            except Exception as e:
                logger.warning(f"Index creation warning: {str(e)}")
                db.session.rollback()
        
        logger.info("Performance indexes created successfully")
        
    except Exception as e:
        logger.error(f"Failed to create performance indexes: {str(e)}")
        # Don't raise here as this is not critical for basic functionality


def test_connection():
    """
    Test the database connection and basic functionality.
    
    Performs a simple query to verify that the database connection
    is working properly and the application can interact with PostgreSQL.
    
    Returns:
        bool: True if connection test passed, False otherwise
        
    Tests Performed:
        - Basic connection establishment
        - Simple SELECT query execution
        - Database version retrieval
        - Session commit/rollback functionality
        
    Usage:
        with app.app_context():
            if test_connection():
                print("Database connection is healthy")
            else:
                print("Database connection failed")
    """
    try:
        logger.info("Testing database connection...")
        
        # Test basic query execution
        result = db.session.execute(db.text("SELECT version()"))
        version = result.scalar()
        
        # Test session functionality
        db.session.commit()
        
        logger.info("Database connection test passed")
        logger.info(f"PostgreSQL version: {version[:100]}...")
        
        return True
        
    except Exception as e:
        logger.error(f"Database connection test failed: {str(e)}")
        
        try:
            db.session.rollback()
        except:
            pass
            
        return False


def get_database_stats():
    """
    Retrieve database statistics and metadata.
    
    Provides useful information about the database state, including
    table sizes, record counts, and last update timestamps. Useful
    for monitoring and debugging.
    
    Returns:
        dict: Database statistics including table info and metrics
        
    Statistics Included:
        - Total number of tables
        - Record counts per table
        - Database size information
        - Last update timestamps
        - Index usage statistics
        
    Usage:
        with app.app_context():
            stats = get_database_stats()
            print(f"Total teams: {stats['table_counts']['teams']}")
    """
    try:
        logger.info("Gathering database statistics...")
        
        stats = {
            'connection_status': 'healthy',
            'table_counts': {},
            'total_metrics': 0,
            'last_refresh': None
        }
        
        # Get table names
        inspector = db.inspect(db.engine)
        tables = inspector.get_table_names()
        
        # Count records in each table
        for table in tables:
            try:
                result = db.session.execute(db.text(f"SELECT COUNT(*) FROM {table}"))
                count = result.scalar()
                stats['table_counts'][table] = count
                
                if table in ['metrics', 'metrics_enhanced']:
                    stats['total_metrics'] += count
                    
            except Exception as e:
                logger.warning(f"Failed to count records in {table}: {str(e)}")
                stats['table_counts'][table] = 'error'
        
        # Get last data refresh timestamp
        try:
            result = db.session.execute(
                db.text("SELECT MAX(last_updated) FROM data_refreshes")
            )
            stats['last_refresh'] = result.scalar()
        except:
            pass
        
        logger.info("Database statistics gathered successfully")
        return stats
        
    except Exception as e:
        logger.error(f"Failed to gather database statistics: {str(e)}")
        return {
            'connection_status': 'error',
            'error': str(e)
        }


def cleanup_old_data(days_to_keep=90):
    """
    Clean up old data beyond the retention period.
    
    Removes old metrics, audit logs, and other transient data to maintain
    database performance and manage storage usage. Preserves core
    configuration and team data.
    
    Args:
        days_to_keep (int): Number of days of data to retain (default: 90)
        
    Returns:
        dict: Summary of cleanup operations performed
        
    Data Cleaned:
        - Old metrics (both legacy and enhanced)
        - Completed batch job audit records
        - Outdated data refresh status records
        - Temporary data and logs
        
    Preserved Data:
        - Team and member configurations
        - Tool configurations and settings
        - Repository selections
        - System configuration parameters
        
    Usage:
        with app.app_context():
            summary = cleanup_old_data(days_to_keep=30)
            print(f"Cleaned {summary['total_records']} old records")
    """
    try:
        logger.info(f"Starting data cleanup for records older than {days_to_keep} days...")
        
        cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
        summary = {
            'cutoff_date': cutoff_date.isoformat(),
            'tables_cleaned': {},
            'total_records': 0
        }
        
        # Clean old metrics (keep recent data for dashboard)
        cleanup_queries = [
            {
                'table': 'metrics',
                'query': "DELETE FROM metrics WHERE timestamp < :cutoff",
                'description': 'Legacy metrics'
            },
            {
                'table': 'metrics_enhanced',
                'query': "DELETE FROM metrics_enhanced WHERE timestamp < :cutoff",
                'description': 'Enhanced metrics'
            },
            {
                'table': 'batch_job_audit',
                'query': "DELETE FROM batch_job_audit WHERE start_time < :cutoff AND status IN ('completed', 'failed')",
                'description': 'Completed batch job audit records'
            }
        ]
        
        for cleanup in cleanup_queries:
            try:
                result = db.session.execute(
                    db.text(cleanup['query']),
                    {'cutoff': cutoff_date}
                )
                
                deleted_count = result.rowcount
                summary['tables_cleaned'][cleanup['table']] = {
                    'description': cleanup['description'],
                    'records_deleted': deleted_count
                }
                summary['total_records'] += deleted_count
                
                logger.info(f"Cleaned {deleted_count} records from {cleanup['table']}")
                
            except Exception as e:
                logger.error(f"Failed to clean {cleanup['table']}: {str(e)}")
                summary['tables_cleaned'][cleanup['table']] = {
                    'error': str(e)
                }
        
        db.session.commit()
        logger.info(f"Data cleanup completed. Removed {summary['total_records']} old records")
        
        return summary
        
    except Exception as e:
        logger.error(f"Data cleanup failed: {str(e)}")
        db.session.rollback()
        raise


# Convenience imports for common database operations
from datetime import timedelta


def create_app():
    """
    Create and configure a Flask application with database settings.
    
    Factory function that creates a Flask application instance with proper
    database configuration, security settings, and environment-specific
    optimizations.
    
    Returns:
        Flask: Configured Flask application instance
        
    Configuration Applied:
        - Database connection from config.py
        - SQLAlchemy settings and connection pooling
        - Session management and security
        - Environment-specific optimizations
        
    Usage:
        app = create_app()
        with app.app_context():
            db.create_all()
    """
    from flask import Flask
    from config import get_config
    import json
    
    # Create Flask application
    app = Flask(__name__)
    
    # Get configuration for current environment
    config = get_config()
    
    # Check if config is a class or dictionary and handle accordingly
    if hasattr(config, 'SQLALCHEMY_DATABASE_URI'):
        # Config is a class (new style)
        app.config['SQLALCHEMY_DATABASE_URI'] = config.SQLALCHEMY_DATABASE_URI
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = config.SQLALCHEMY_TRACK_MODIFICATIONS
        app.config['SQLALCHEMY_ENGINE_OPTIONS'] = config.SQLALCHEMY_ENGINE_OPTIONS
        app.config['SECRET_KEY'] = config.SECRET_KEY
        
        if hasattr(config, 'DEBUG'):
            app.config['DEBUG'] = config.DEBUG
        if hasattr(config, 'TESTING'):
            app.config['TESTING'] = config.TESTING
    else:
        # Config is a dictionary (legacy style)
        app.config['SQLALCHEMY_DATABASE_URI'] = config['DATABASE_URL']
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        app.config['SECRET_KEY'] = config['SESSION_SECRET']
        app.config['DEBUG'] = config.get('DEBUG', False)
        
        # Set default SQLAlchemy engine options for dictionary config
        app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
            'pool_size': 10,
            'max_overflow': 20,
            'pool_timeout': 30,
            'pool_recycle': 3600,
            'pool_pre_ping': True,
        }
    
    # Initialize database with the app
    init_db(app)
    
    # NOTE: Routes are registered in app.py, not here, to avoid duplicate registration
    # The blueprint registration should only happen once in the main app file
    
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
    
    # Add custom Jinja2 filters to this app instance
    @app.template_filter('from_json')
    def from_json_filter(s):
        """Convert JSON string to Python object"""
        try:
            return json.loads(s) if s else {}
        except (json.JSONDecodeError, TypeError):
            return {}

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
    
    # Debug: Check if filters are registered
    logger.info(f"Registered Jinja2 filters: {list(app.jinja_env.filters.keys())}")
    logger.info("Flask application created and configured successfully")
    return app


def init_database_indexes():
    """
    Initialize database indexes for optimal performance.
    
    Creates additional indexes beyond the default ones for improved
    query performance on time-series data and common filtering patterns.
    
    Returns:
        bool: True if indexes were created successfully, False otherwise
        
    Usage:
        with app.app_context():
            if init_database_indexes():
                print("Indexes created successfully")
    """
    try:
        logger.info("Initializing database performance indexes...")
        
        # Call the internal index creation function
        _create_performance_indexes()
        
        logger.info("Database indexes initialized successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to initialize database indexes: {str(e)}")
        return False 