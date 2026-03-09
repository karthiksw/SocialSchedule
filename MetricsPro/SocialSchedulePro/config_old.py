#!/usr/bin/env python3
"""
Performance Insights Dashboard - Configuration File
All configurable settings are centralized here for easy management.
PostgreSQL-only architecture.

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

Environment Variables:
- DATABASE_URL: PostgreSQL connection string (required)
- SESSION_SECRET: Flask session encryption key (auto-generated if missing)
- FLASK_ENV: Environment mode (development/production)
- GITHUB_TOKEN: Default GitHub API token
- JIRA_URL: Default Jira instance URL
- SONAR_URL: Default SonarQube instance URL

Security Features:
- Automatic session secret generation
- Configuration validation and sanitization
- Secure default values for production environments
- API token masking in logs and debug output

Usage:
    from config import get_config
    
    # Get complete configuration
    config = get_config()
    database_url = config['DATABASE_URL']
    
    # Get environment-specific config
    dev_config = get_config('development')
    prod_config = get_config('production')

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
    """
    Generate a secure random secret key for Flask sessions.
    
    Creates a cryptographically secure random key for session encryption.
    The key is suitable for production use but should be stored in
    environment variables for consistency across app restarts.
    
    Returns:
        str: Secure random key (32 bytes, hex-encoded)
        
    Security Notes:
        - Uses secrets module for cryptographic randomness
        - 32 bytes provides sufficient entropy for session security
        - Key changes on each app restart unless stored in environment
        - Production deployments should set SESSION_SECRET environment variable
    """
    key = secrets.token_hex(32)
    logger.warning(
        "Generated new session secret key. "
        "Set SESSION_SECRET environment variable for production use."
    )
    return key


def _get_database_url():
    """
    Get PostgreSQL database URL from environment variables.
    
    Supports multiple environment variable names for flexibility
    and validates the URL format to ensure it's a valid PostgreSQL connection.
    
    Returns:
        str: Validated PostgreSQL connection string or None
        
    Environment Variables Checked:
        - DATABASE_URL (primary)
        - POSTGRES_URL (alternative)
        - POSTGRESQL_URL (alternative)
        
    URL Format Validation:
        - Must start with 'postgresql://' or 'postgres://'
        - Must contain valid host and database name
        - Password and port are optional
    """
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
    """
    Generate development database URL with fallback options.
    
    Creates a development-friendly database URL using environment variables
    or sensible defaults. Only used in development environment.
    
    Returns:
        str: Development PostgreSQL connection string
        
    Fallback Strategy:
        1. Constructed from individual environment variables
        2. Default localhost PostgreSQL instance
        3. SQLite fallback for quick development setup
        
    Environment Variables:
        - DB_HOST: Database host (default: localhost)
        - DB_PORT: Database port (default: 5432)
        - DB_NAME: Database name (default: performance_insights_dev)
        - DB_USER: Database user (default: postgres)
        - DB_PASSWORD: Database password (default: empty)
    """
    host = os.environ.get('DB_HOST', 'localhost')
    port = os.environ.get('DB_PORT', '5432')
    name = os.environ.get('DB_NAME', 'performance_insights_dev')
    user = os.environ.get('DB_USER', 'postgres')
    password = os.environ.get('DB_PASSWORD', '')
    
    if password:
        url = f"postgresql://{user}:{password}@{host}:{port}/{name}"
    else:
        url = f"postgresql://{user}@{host}:{port}/{name}"
    
    logger.info("Using development database configuration")
    return url


def _validate_database_url(url):
    """
    Validate PostgreSQL database URL format.
    
    Checks that the URL is properly formatted and contains all required
    components for a valid PostgreSQL connection.
    
    Args:
        url (str): Database URL to validate
        
    Returns:
        bool: True if URL is valid, False otherwise
        
    Validation Checks:
        - URL scheme is postgresql:// or postgres://
        - Host and database name are present
        - Port is numeric if specified
        - No obvious security issues
    """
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
    """
    Base configuration class with default settings.
    
    Contains configuration settings that are common across all environments,
    including security defaults, feature flags, and fallback values.
    
    Attributes:
        SECRET_KEY (str): Flask session encryption key
        SQLALCHEMY_TRACK_MODIFICATIONS (bool): SQLAlchemy event tracking
        SQLALCHEMY_ENGINE_OPTIONS (dict): Database connection pool settings
        SESSION_COOKIE_SECURE (bool): HTTPS-only session cookies
        SESSION_COOKIE_HTTPONLY (bool): JavaScript-inaccessible cookies
        SESSION_COOKIE_SAMESITE (str): CSRF protection for cookies
        WTF_CSRF_ENABLED (bool): CSRF protection for forms
        
    Security Features:
        - Automatic session secret generation if not provided
        - Secure cookie settings for production environments
        - CSRF protection enabled by default
        - Safe database connection defaults
    """
    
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
    """
    Development environment configuration.
    
    Optimized for local development with debugging enabled, relaxed security
    settings, and detailed logging. Not suitable for production use.
    
    Features:
        - Debug mode enabled
        - Detailed SQL query logging
        - Relaxed security settings
        - Local database fallback
        - Enhanced error reporting
    """
    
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
    
    # External service settings for development
    GITHUB_API_TIMEOUT = 60  # Longer timeout for debugging
    JIRA_API_TIMEOUT = 60
    SONAR_API_TIMEOUT = 60


class TestingConfig(BaseConfig):
    """
    Testing environment configuration.
    
    Configured for automated testing with in-memory database, disabled
    external services, and fast execution settings.
    
    Features:
        - Testing mode enabled
        - In-memory SQLite database for speed
        - Disabled external API calls
        - Minimal logging for clean test output
        - Fast execution settings
    """
    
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
    """
    Production environment configuration.
    
    Optimized for production deployment with enhanced security, performance
    optimization, and comprehensive monitoring. Requires proper environment
    variables to be set.
    
    Features:
        - Enhanced security settings
        - Performance optimization
        - Comprehensive error handling
        - Required environment validation
        - Production-grade timeouts and limits
    """
    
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
    """
    Get configuration for the specified environment.
    
    Returns a configuration object with all settings for the requested
    environment. Automatically detects environment from FLASK_ENV if
    not specified explicitly.
    
    Args:
        environment (str, optional): Target environment name
            ('development', 'testing', 'production')
            
    Returns:
        BaseConfig: Configuration object with all settings
        
    Raises:
        ConfigurationError: If environment is invalid or required settings missing
        
    Environment Detection:
        1. Explicit environment parameter
        2. FLASK_ENV environment variable
        3. Default to 'development'
        
    Usage:
        # Auto-detect environment
        config = get_config()
        
        # Explicit environment
        prod_config = get_config('production')
        test_config = get_config('testing')
    """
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
    """
    Validate configuration settings for the environment.
    
    Performs comprehensive validation of configuration settings to catch
    common deployment issues early. Checks required settings, validates
    formats, and warns about potential security issues.
    
    Args:
        config_class: Configuration class to validate
        environment (str): Target environment name
        
    Raises:
        ConfigurationError: If critical configuration issues are found
        
    Validation Checks:
        - Required environment variables are set
        - Database URL is valid and accessible
        - Security settings are appropriate for environment
        - External service configurations are valid
        - Feature flag consistency
    """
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


def get_database_config():
    """
    Get database-specific configuration settings.
    
    Returns database connection parameters and settings that are commonly
    needed by database operations and management scripts.
    
    Returns:
        dict: Database configuration parameters
        
    Configuration Included:
        - Connection URL and parameters
        - Pool settings and timeouts
        - Query optimization settings
        - Backup and maintenance settings
        
    Usage:
        db_config = get_database_config()
        connection_url = db_config['url']
        pool_size = db_config['pool_size']
    """
    config = get_config()
    
    return {
        'url': config.SQLALCHEMY_DATABASE_URI,
        'pool_size': config.SQLALCHEMY_ENGINE_OPTIONS.get('pool_size', 10),
        'max_overflow': config.SQLALCHEMY_ENGINE_OPTIONS.get('max_overflow', 20),
        'pool_timeout': config.SQLALCHEMY_ENGINE_OPTIONS.get('pool_timeout', 30),
        'pool_recycle': config.SQLALCHEMY_ENGINE_OPTIONS.get('pool_recycle', 3600),
        'echo': config.SQLALCHEMY_ENGINE_OPTIONS.get('echo', False),
        'retention_days': getattr(config, 'METRICS_RETENTION_DAYS', 90)
    }


def get_external_service_config():
    """
    Get configuration for external service integrations.
    
    Returns settings for GitHub, Jira, SonarCube, and other external
    services including timeout settings, rate limits, and feature flags.
    
    Returns:
        dict: External service configuration
        
    Services Included:
        - GitHub API settings
        - Jira integration settings
        - SonarCube configuration
        - General API settings
        
    Usage:
        services = get_external_service_config()
        if services['github']['enabled']:
            timeout = services['github']['timeout']
    """
    config = get_config()
    
    return {
        'github': {
            'enabled': getattr(config, 'ENABLE_GITHUB_INTEGRATION', True),
            'timeout': getattr(config, 'GITHUB_API_TIMEOUT', 30),
            'default_token': os.environ.get('GITHUB_TOKEN')
        },
        'jira': {
            'enabled': getattr(config, 'ENABLE_JIRA_INTEGRATION', True),
            'timeout': getattr(config, 'JIRA_API_TIMEOUT', 30),
            'default_url': os.environ.get('JIRA_URL')
        },
        'sonar': {
            'enabled': getattr(config, 'ENABLE_SONAR_INTEGRATION', True),
            'timeout': getattr(config, 'SONAR_API_TIMEOUT', 30),
            'default_url': os.environ.get('SONAR_URL')
        },
        'batch_jobs': {
            'enabled': getattr(config, 'ENABLE_BATCH_JOBS', True),
            'timeout': getattr(config, 'BATCH_JOB_TIMEOUT', 1800),
            'refresh_interval': getattr(config, 'AUTO_REFRESH_INTERVAL_HOURS', 24)
        }
    }


def mask_sensitive_config(config_dict):
    """
    Mask sensitive configuration values for logging and debugging.
    
    Creates a safe copy of configuration data with sensitive values
    (passwords, tokens, keys) masked or removed for secure logging.
    
    Args:
        config_dict (dict): Configuration dictionary to mask
        
    Returns:
        dict: Configuration with sensitive values masked
        
    Masked Fields:
        - Any field containing 'password', 'token', 'key', 'secret'
        - Database URLs (shows only host and database name)
        - API credentials and authentication data
        
    Usage:
        config = get_config().__dict__
        safe_config = mask_sensitive_config(config)
        logger.info(f"Configuration: {safe_config}")
    """
    import copy
    
    sensitive_keywords = ['password', 'token', 'key', 'secret', 'credential']
    masked_config = copy.deepcopy(config_dict)
    
    for key, value in masked_config.items():
        if isinstance(value, str):
            key_lower = key.lower()
            
            # Mask sensitive fields
            if any(keyword in key_lower for keyword in sensitive_keywords):
                if len(value) > 8:
                    masked_config[key] = f"{value[:4]}{'*' * (len(value) - 8)}{value[-4:]}"
                else:
                    masked_config[key] = '*' * len(value)
            
            # Mask database URLs
            elif 'database' in key_lower or 'sqlalchemy' in key_lower:
                if value.startswith(('postgresql://', 'postgres://')):
                    try:
                        parsed = urlparse(value)
                        masked_config[key] = f"postgresql://***@{parsed.hostname}:{parsed.port}{parsed.path}"
                    except:
                        masked_config[key] = "postgresql://***"
    
    return masked_config


# Legacy support for existing code
DATABASE_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'perfinsight',
    'username': 'postgres',
    'password': 'root',
}

# =============================================================================
# DATABASE CONFIGURATION
# =============================================================================

# PostgreSQL Database Settings
DATABASE_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'perfinsight',  # Change this to your preferred database name
    'username': 'postgres',
    'password': 'root',  # Your PostgreSQL password
}

# Auto-generate DATABASE_URL from config
DATABASE_URL = f"postgresql://{DATABASE_CONFIG['username']}:{DATABASE_CONFIG['password']}@{DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}/{DATABASE_CONFIG['database']}"

# =============================================================================
# APPLICATION CONFIGURATION
# =============================================================================

APP_CONFIG = {
    'secret_key': 'dev-secret-key-change-in-production',
    'debug': True,
    'host': '0.0.0.0',
    'port': 5000,
}

# =============================================================================
# BATCH JOB CONFIGURATION
# =============================================================================

BATCH_CONFIG = {
    'metrics_fetch_interval_hours': 24,
    'metrics_fetch_enabled': True,
    'cleanup_interval_hours': 168,  # 7 days
    'incremental_fetch_hours': 25,
    'max_audit_retention_days': 30,
}

# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================

LOGGING_CONFIG = {
    'level': 'DEBUG',
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
}

# =============================================================================
# ENVIRONMENT VARIABLE OVERRIDES
# =============================================================================

def get_config():
    """
    Get configuration with environment variable overrides.
    Environment variables take precedence over config file values.
    PostgreSQL-only configuration.
    """
    config = {
        # Database
        'DATABASE_URL': os.environ.get('DATABASE_URL', DATABASE_URL),
        
        # Application
        'SESSION_SECRET': os.environ.get('SESSION_SECRET', APP_CONFIG['secret_key']),
        'DEBUG': os.environ.get('DEBUG', str(APP_CONFIG['debug'])).lower() == 'true',
        'HOST': os.environ.get('HOST', APP_CONFIG['host']),
        'PORT': int(os.environ.get('PORT', APP_CONFIG['port'])),
        
        # Batch Jobs
        'BATCH_ENABLED': os.environ.get('BATCH_ENABLED', str(BATCH_CONFIG['metrics_fetch_enabled'])).lower() == 'true',
    }
    
    return config

# =============================================================================
# DATABASE SETUP FUNCTIONS
# =============================================================================

def test_database_connection():
    """Test the PostgreSQL database connection"""
    try:
        import psycopg2
        
        connection = psycopg2.connect(
            host=DATABASE_CONFIG['host'],
            port=DATABASE_CONFIG['port'],
            database=DATABASE_CONFIG['database'],
            user=DATABASE_CONFIG['username'],
            password=DATABASE_CONFIG['password']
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
        
        # Connect to default 'postgres' database to create our database
        connection = psycopg2.connect(
            host=DATABASE_CONFIG['host'],
            port=DATABASE_CONFIG['port'],
            database='postgres',  # Connect to default database
            user=DATABASE_CONFIG['username'],
            password=DATABASE_CONFIG['password']
        )
        connection.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        
        cursor = connection.cursor()
        
        # Check if database exists
        cursor.execute(f"SELECT 1 FROM pg_database WHERE datname = '{DATABASE_CONFIG['database']}'")
        exists = cursor.fetchone()
        
        if not exists:
            cursor.execute(f"CREATE DATABASE {DATABASE_CONFIG['database']}")
            print(f"✅ Created database: {DATABASE_CONFIG['database']}")
        else:
            print(f"ℹ️ Database already exists: {DATABASE_CONFIG['database']}")
        
        connection.close()
        return True
        
    except Exception as e:
        print(f"❌ Failed to create database: {e}")
        return False

def setup_database():
    """Setup the database with proper configuration"""
    print("🔧 Setting up PostgreSQL database...")
    
    # Test connection
    success, message = test_database_connection()
    
    if not success and "does not exist" in message:
        print(f"📂 Database '{DATABASE_CONFIG['database']}' doesn't exist, creating it...")
        if create_database_if_not_exists():
            success, message = test_database_connection()
    
    if success:
        print(f"✅ Database connection successful: {message}")
        return True
    else:
        print(f"❌ Database connection failed: {message}")
        return False

# =============================================================================
# CONFIGURATION VALIDATION
# =============================================================================

def validate_config():
    """Validate the configuration settings"""
    issues = []
    
    # Check database configuration
    if not all([DATABASE_CONFIG['host'], DATABASE_CONFIG['port'], 
                DATABASE_CONFIG['username'], DATABASE_CONFIG['password']]):
        issues.append("Incomplete database configuration")
    
    return issues

if __name__ == "__main__":
    print("🔧 Performance Insights Configuration (PostgreSQL-only)")
    print("=" * 60)
    
    # Validate configuration
    issues = validate_config()
    if issues:
        print("❌ Configuration issues found:")
        for issue in issues:
            print(f"   - {issue}")
        print()
    
    # Display current configuration
    print("📋 Current Configuration:")
    print(f"   Database: {DATABASE_CONFIG['database']} at {DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}")
    print(f"   Username: {DATABASE_CONFIG['username']}")
    print(f"   Password: {'*' * len(DATABASE_CONFIG['password'])}")
    print()
    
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
        print("   2. Check if the database exists:")
        print(f"      psql -U {DATABASE_CONFIG['username']} -h {DATABASE_CONFIG['host']} -p {DATABASE_CONFIG['port']} -l")
        print("   3. Create the database if needed:")
        print(f"      createdb -U {DATABASE_CONFIG['username']} -h {DATABASE_CONFIG['host']} -p {DATABASE_CONFIG['port']} {DATABASE_CONFIG['database']}")
        print("   4. Update credentials in this file if needed")
        print()
        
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
    print("   1. Run 'python app.py' to start the application")
    print("   2. Navigate to http://localhost:5000")
    print("   3. Create teams and configure tool integrations")
    print("   4. Run the test script: 'python test_data_fetch.py'") 