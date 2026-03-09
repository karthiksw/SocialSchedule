#!/usr/bin/env python3
"""
Performance Insights Dashboard - Configuration File
All configurable settings are centralized here for easy management.
PostgreSQL-only architecture with developer-friendly defaults.

Configuration Management for Performance Insights Dashboard

This module provides centralized configuration management for the Performance Insights
Dashboard application. It handles environment-specific settings, database configuration,
external tool integrations, and feature flags with proper validation and fallback values.

Features:
- Environment-based configuration (development, testing, production)
- PostgreSQL database configuration with connection validation
- External API configurations for GitHub, Jira, and SonarCube
- Security settings including session management and API rate limiting
- Feature flags for enabling/disabling functionality
- Comprehensive configuration validation with helpful error messages

Configuration Sources (in order of precedence):
1. Environment variables (highest priority)
2. .env file in project root
3. Instance-specific configuration files
4. Default configuration values (lowest priority)

Author: Performance Insights Team
Version: 2.0 (PostgreSQL-only)
Last Updated: June 2025
"""

import os
import secrets
import logging
from urllib.parse import urlparse
from pathlib import Path

# Configure logging for configuration management
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Base directory for the application
BASE_DIR = Path(__file__).resolve().parent

# Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv
    env_file = BASE_DIR / '.env'
    if env_file.exists():
        load_dotenv(env_file)
        logger.info(f"Loaded environment variables from {env_file}")
except ImportError:
    logger.warning("python-dotenv not installed, skipping .env file loading")


class ConfigurationError(Exception):
    """Custom exception for configuration-related errors."""
    pass


def _generate_secret_key():
    """Generate a secure random secret key for Flask sessions."""
    key = secrets.token_hex(32)
    logger.warning(
        "Generated new session secret key. "
        "Set SESSION_SECRET environment variable for production use."
    )
    return key


def _get_database_url():
    """Get PostgreSQL database URL from environment variables."""
    url_vars = ['DATABASE_URL', 'POSTGRES_URL', 'POSTGRESQL_URL']
    
    for var in url_vars:
        url = os.environ.get(var)
        if url:
            # Normalize postgres:// to postgresql://
            if url.startswith('postgres://'):
                url = url.replace('postgres://', 'postgresql://', 1)
            
            if _validate_database_url(url):
                logger.info(f"Using database URL from {var}")
                return url
            else:
                logger.warning(f"Invalid database URL in {var}")
    
    return None


def _get_development_database_url():
    """Generate development database URL with fallback options."""
    host = os.environ.get('DB_HOST', 'localhost')
    port = os.environ.get('DB_PORT', '5432')
    name = os.environ.get('DB_NAME', 'demoinsightsdb')
    user = os.environ.get('DB_USER', 'postgres')
    password = os.environ.get('DB_PASSWORD', 'postgres')
    
    if password:
        url = f"postgresql://{user}:{password}@{host}:{port}/{name}"
    else:
        url = f"postgresql://{user}@{host}:{port}/{name}"
    
    logger.info("Using development database configuration")
    return url


def _validate_database_url(url):
    """Validate PostgreSQL database URL format."""
    try:
        parsed = urlparse(url)
        
        # Check scheme
        if parsed.scheme not in ['postgresql', 'postgres']:
            return False
        
        # Check required components
        if not parsed.hostname or not parsed.path.lstrip('/'):
            return False
        
        # Check port if specified
        if parsed.port and not isinstance(parsed.port, int):
            return False
        
        return True
        
    except Exception:
        return False


class BaseConfig:
    """Base configuration class with default settings."""
    
    # Core Flask settings
    SECRET_KEY = os.environ.get('SESSION_SECRET') or _generate_secret_key()
    
    # Database settings (PostgreSQL-only)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': int(os.environ.get('DB_POOL_SIZE', '10')),
        'max_overflow': int(os.environ.get('DB_MAX_OVERFLOW', '20')),
        'pool_timeout': int(os.environ.get('DB_POOL_TIMEOUT', '30')),
        'pool_recycle': int(os.environ.get('DB_POOL_RECYCLE', '3600')),
        'pool_pre_ping': True,
        'echo': os.environ.get('DB_ECHO', 'False').lower() == 'true'
    }
    
    # Security settings
    SESSION_COOKIE_SECURE = os.environ.get('SESSION_COOKIE_SECURE', 'True').lower() == 'true'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    WTF_CSRF_ENABLED = True
    
    # Application settings
    JSONIFY_PRETTYPRINT_REGULAR = True
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file upload
    
    # Application runtime settings
    APP_HOST = os.environ.get('APP_HOST', '0.0.0.0')
    APP_PORT = int(os.environ.get('APP_PORT', '5000'))
    APP_BASE_URL = os.environ.get('APP_BASE_URL', 'http://localhost:5000')
    
    # Feature flags
    ENABLE_GITHUB_INTEGRATION = os.environ.get('ENABLE_GITHUB', 'True').lower() == 'true'
    ENABLE_JIRA_INTEGRATION = os.environ.get('ENABLE_JIRA', 'True').lower() == 'true'
    ENABLE_SONAR_INTEGRATION = os.environ.get('ENABLE_SONAR', 'True').lower() == 'true'
    ENABLE_BATCH_JOBS = os.environ.get('ENABLE_BATCH_JOBS', 'True').lower() == 'true'
    
    # API rate limiting
    API_RATE_LIMIT_ENABLED = os.environ.get('API_RATE_LIMIT', 'True').lower() == 'true'
    API_RATE_LIMIT_DEFAULT = os.environ.get('API_RATE_LIMIT_DEFAULT', '100 per hour')
    
    # External service timeouts (seconds)
    GITHUB_API_TIMEOUT = int(os.environ.get('GITHUB_API_TIMEOUT', '30'))
    JIRA_API_TIMEOUT = int(os.environ.get('JIRA_API_TIMEOUT', '30'))
    SONAR_API_TIMEOUT = int(os.environ.get('SONAR_API_TIMEOUT', '30'))
    
    # Batch job settings
    BATCH_JOB_TIMEOUT = int(os.environ.get('BATCH_JOB_TIMEOUT', '1800'))  # 30 minutes
    METRICS_RETENTION_DAYS = int(os.environ.get('METRICS_RETENTION_DAYS', '90'))
    AUTO_REFRESH_INTERVAL_HOURS = int(os.environ.get('AUTO_REFRESH_HOURS', '24'))


class DevelopmentConfig(BaseConfig):
    """Development environment configuration."""
    
    DEBUG = True
    TESTING = False
    
    # Development database fallback
    SQLALCHEMY_DATABASE_URI = _get_database_url() or _get_development_database_url()
    
    # Enhanced debugging
    SQLALCHEMY_ENGINE_OPTIONS = {
        **BaseConfig.SQLALCHEMY_ENGINE_OPTIONS,
        'echo': True,  # Log all SQL queries
        'echo_pool': True,  # Log connection pool activity
    }
    
    # Relaxed security for development
    SESSION_COOKIE_SECURE = False  # Allow HTTP in development
    WTF_CSRF_ENABLED = False  # Disable CSRF for easier testing
    
    # Development-specific settings
    SEND_FILE_MAX_AGE_DEFAULT = 0  # Disable caching for development
    TEMPLATES_AUTO_RELOAD = True
    
    # Development application settings (can override base settings if needed)
    APP_BASE_URL = os.environ.get('APP_BASE_URL', 'http://localhost:5000')
    
    # External service settings for development
    GITHUB_API_TIMEOUT = 60  # Longer timeout for debugging
    JIRA_API_TIMEOUT = 60
    SONAR_API_TIMEOUT = 60


class TestingConfig(BaseConfig):
    """Testing environment configuration."""
    
    TESTING = True
    DEBUG = False
    
    # Use in-memory SQLite for fast testing
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': False,
        'echo': False
    }
    
    # Disable external services for testing
    ENABLE_GITHUB_INTEGRATION = False
    ENABLE_JIRA_INTEGRATION = False
    ENABLE_SONAR_INTEGRATION = False
    ENABLE_BATCH_JOBS = False
    
    # Fast timeouts for testing
    GITHUB_API_TIMEOUT = 5
    JIRA_API_TIMEOUT = 5
    SONAR_API_TIMEOUT = 5
    
    # Security settings for testing
    WTF_CSRF_ENABLED = False
    SESSION_COOKIE_SECURE = False


class ProductionConfig(BaseConfig):
    """Production environment configuration."""
    
    DEBUG = False
    TESTING = False
    
    # Production database (will be validated when actually used)
    SQLALCHEMY_DATABASE_URI = _get_database_url()
    
    # Production-optimized database settings
    SQLALCHEMY_ENGINE_OPTIONS = {
        **BaseConfig.SQLALCHEMY_ENGINE_OPTIONS,
        'pool_size': 15,  # Larger pool for production
        'max_overflow': 30,
        'echo': False,  # No SQL logging in production
    }
    
    # Enhanced security for production
    SESSION_COOKIE_SECURE = True  # HTTPS required
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Strict'
    WTF_CSRF_ENABLED = True
    
    # Production timeouts (shorter for better responsiveness)
    GITHUB_API_TIMEOUT = 15
    JIRA_API_TIMEOUT = 15
    SONAR_API_TIMEOUT = 15
    
    # Stricter rate limiting
    API_RATE_LIMIT_DEFAULT = '50 per hour'
    
    # Production logging
    LOG_LEVEL = 'WARNING'
    
    @classmethod
    def validate_production_requirements(cls):
        """Validate production requirements when actually using production config"""
        if not cls.SQLALCHEMY_DATABASE_URI:
            raise ConfigurationError(
                "DATABASE_URL environment variable is required for production"
            )


# Configuration mapping
CONFIG_MAP = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}


def get_config(environment=None):
    """Get configuration for the specified environment."""
    if environment is None:
        environment = os.environ.get('FLASK_ENV', 'development')
    
    if environment not in CONFIG_MAP:
        available = ', '.join(CONFIG_MAP.keys())
        raise ConfigurationError(
            f"Invalid environment '{environment}'. "
            f"Available options: {available}"
        )
    
    config_class = CONFIG_MAP[environment]
    logger.info(f"Loading configuration for environment: {environment}")
    
    # Validate production requirements if using production
    if environment == 'production' and hasattr(config_class, 'validate_production_requirements'):
        config_class.validate_production_requirements()
    
    # Validate critical settings
    _validate_configuration(config_class, environment)
    
    return config_class


def _validate_configuration(config_class, environment):
    """Validate configuration settings for the environment."""
    errors = []
    warnings = []
    
    # Validate database configuration
    if not hasattr(config_class, 'SQLALCHEMY_DATABASE_URI') or not config_class.SQLALCHEMY_DATABASE_URI:
        errors.append("Database URL is required")
    elif environment == 'production':
        if not config_class.SQLALCHEMY_DATABASE_URI.startswith('postgresql://'):
            errors.append("Production environment requires PostgreSQL database")
    
    # Validate security settings for production
    if environment == 'production':
        if not config_class.SESSION_COOKIE_SECURE:
            warnings.append("SESSION_COOKIE_SECURE should be True in production")
        
        if not config_class.WTF_CSRF_ENABLED:
            warnings.append("CSRF protection should be enabled in production")
        
        if config_class.DEBUG:
            errors.append("DEBUG mode must be disabled in production")
    
    # Validate secret key
    if not config_class.SECRET_KEY:
        errors.append("SECRET_KEY is required for session management")
    elif len(config_class.SECRET_KEY) < 32:
        warnings.append("SECRET_KEY should be at least 32 characters long")
    
    # Log warnings
    for warning in warnings:
        logger.warning(f"Configuration warning: {warning}")
    
    # Raise errors
    if errors:
        error_msg = "Configuration validation failed:\n" + "\n".join(f"  - {error}" for error in errors)
        raise ConfigurationError(error_msg)
    
    logger.info(f"Configuration validation passed for {environment} environment")


# Legacy database functions for backward compatibility
def test_database_connection():
    """Test the PostgreSQL database connection using environment settings"""
    try:
        import psycopg2
        
        host = os.environ.get('DB_HOST', 'localhost')
        port = os.environ.get('DB_PORT', '5432')
        database = os.environ.get('DB_NAME', 'demoinsightsdb')
        user = os.environ.get('DB_USER', 'postgres')
        password = os.environ.get('DB_PASSWORD', 'postgres')
        
        connection = psycopg2.connect(
            host=host,
            port=port,
            database=database,
            user=user,
            password=password
        )
        
        cursor = connection.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        connection.close()
        
        return True, f"PostgreSQL {version[0]}"
        
    except Exception as e:
        return False, str(e)


def create_database_if_not_exists():
    """Create the database if it doesn't exist"""
    try:
        import psycopg2
        from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
        
        host = os.environ.get('DB_HOST', 'localhost')
        port = os.environ.get('DB_PORT', '5432')
        database = os.environ.get('DB_NAME', 'demoinsightsdb')
        user = os.environ.get('DB_USER', 'postgres')
        password = os.environ.get('DB_PASSWORD', 'postgres')
        
        # Connect to default 'postgres' database to create our database
        connection = psycopg2.connect(
            host=host,
            port=port,
            database='postgres',
            user=user,
            password=password
        )
        connection.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        
        cursor = connection.cursor()
        
        # Check if database exists
        cursor.execute(f"SELECT 1 FROM pg_database WHERE datname = '{database}'")
        exists = cursor.fetchone()
        
        if not exists:
            cursor.execute(f"CREATE DATABASE {database}")
            print(f"✅ Created database: {database}")
        else:
            print(f"ℹ️ Database already exists: {database}")
        
        connection.close()
        return True
        
    except Exception as e:
        print(f"❌ Failed to create database: {e}")
        return False


def get_app_url(config_class=None):
    """Get the application URL based on configuration."""
    if config_class is None:
        config_class = get_config()
    
    # Use configured base URL, or construct from host and port
    if hasattr(config_class, 'APP_BASE_URL') and config_class.APP_BASE_URL:
        return config_class.APP_BASE_URL
    
    # Fallback: construct from host and port
    host = getattr(config_class, 'APP_HOST', '0.0.0.0')
    port = getattr(config_class, 'APP_PORT', 5000)
    
    # Convert 0.0.0.0 to localhost for URL display
    display_host = 'localhost' if host == '0.0.0.0' else host
    
    return f"http://{display_host}:{port}"


def setup_database():
    """Setup the database with proper configuration"""
    print("🔧 Setting up PostgreSQL database...")
    
    # Test connection
    success, message = test_database_connection()
    
    if not success and "does not exist" in message:
        database = os.environ.get('DB_NAME', 'demoinsightsdb')
        print(f"📂 Database '{database}' doesn't exist, creating it...")
        if create_database_if_not_exists():
            success, message = test_database_connection()
    
    if success:
        print(f"✅ Database connection successful: {message}")
        return True
    else:
        print(f"❌ Database connection failed: {message}")
        return False


if __name__ == "__main__":
    print("🔧 Performance Insights Configuration (PostgreSQL-only)")
    print("=" * 60)
    
    # Test database connection
    print("🔧 Testing database connection...")
    success, message = test_database_connection()
    
    if success:
        print(f"✅ {message}")
        print("🎉 Configuration is valid and database is accessible!")
    else:
        print(f"❌ Database connection failed: {message}")
        print()
        print("💡 To fix database issues:")
        print("   1. Make sure PostgreSQL is running")
        print("   2. Update credentials in .env file")
        print("   3. Run setup script: python setup_dev.py")
        
        # Try to create database
        print("🔧 Attempting to create database...")
        if create_database_if_not_exists():
            print("✅ Database created successfully!")
            success, message = test_database_connection()
            if success:
                print(f"✅ {message}")
                print("🎉 Configuration is now valid!")
        
    print()
    print("📈 Next steps:")
    print("   1. Run 'python setup_dev.py' for automated setup")
    print("   2. Start app: 'python app.py'")
    print(f"   3. Navigate to {get_app_url()}") 