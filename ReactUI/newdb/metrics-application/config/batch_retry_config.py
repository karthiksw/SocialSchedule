"""
Batch Retry Configuration

This file contains configurable retry policies for batch processing.
Modify these values to adjust retry behavior without code changes.

Retry Schedule Format:
- Values in minutes (0 = immediate retry)
- Each retry attempt uses the next value in the schedule
- After all attempts exhausted, job goes to dead letter queue

Usage:
- Edit values in this file
- Restart application for changes to take effect
- Or use /admin/reload-retry-config endpoint for hot reload
"""

# =============================================================================
# RETRY SCHEDULE CONFIGURATION
# =============================================================================

# Default retry schedule: immediate, 30min, 1hr, 3hr
DEFAULT_RETRY_SCHEDULE_MINUTES = [
    0,      # 1st retry: immediate (0 minutes)
    30,     # 2nd retry: after 30 minutes
    60,     # 3rd retry: after 1 hour (60 minutes)
    180     # 4th retry: after 3 hours (180 minutes)
]

# Job-specific retry schedules (override default for specific job types)
JOB_SPECIFIC_RETRY_SCHEDULES = {
    # Full historical sync - longer delays due to heavy processing
    'full_historical_sync': [
        0,      # immediate
        45,     # 45 minutes  
        120,    # 2 hours
        360     # 6 hours
    ],
    
    # Incremental sync - shorter delays for regular updates
    'incremental_sync': [
        0,      # immediate
        15,     # 15 minutes
        30,     # 30 minutes
        120     # 2 hours
    ],
    
    # Team data collection - moderate delays
    'team_data_collection': [
        0,      # immediate
        10,     # 10 minutes
        30,     # 30 minutes
        90      # 1.5 hours
    ],
    
    # API calls - quick retries for transient network issues
    'api_call': [
        0,      # immediate
        5,      # 5 minutes
        15,     # 15 minutes
        45      # 45 minutes
    ]
}

# =============================================================================
# RETRY CONDITION CONFIGURATION
# =============================================================================

# Define which errors should trigger retries
RETRYABLE_ERROR_PATTERNS = [
    # Network-related errors
    'network',
    'connection',
    'timeout',
    'unreachable',
    'dns',
    
    # HTTP status codes that should be retried
    'http 429',  # Rate limit
    'http 502',  # Bad gateway
    'http 503',  # Service unavailable
    'http 504',  # Gateway timeout
    
    # Temporary API issues
    'temporary',
    'temporarily',
    'rate limit',
    'quota exceeded',
    'throttled',
    
    # Infrastructure issues
    'disk space',
    'memory',
    'resource',
]

# Errors that should NOT be retried (go straight to dead letter queue)
NON_RETRYABLE_ERROR_PATTERNS = [
    # Authentication/authorization errors
    'unauthorized',
    'authentication failed',
    'invalid token',
    'access denied',
    'forbidden',
    
    # Configuration errors
    'configuration',
    'missing required',
    'invalid configuration',
    
    # Data validation errors
    'validation error',
    'invalid data',
    'malformed',
    
    # Not found errors
    'not found',
    'does not exist',
    
    # HTTP status codes that should not be retried
    'http 400',  # Bad request
    'http 401',  # Unauthorized
    'http 403',  # Forbidden
    'http 404',  # Not found
    'http 422',  # Unprocessable entity
]

# =============================================================================
# ADVANCED RETRY CONFIGURATION
# =============================================================================

# Maximum total retry time (in hours) - prevents infinite retries
MAX_TOTAL_RETRY_TIME_HOURS = 12

# Jitter configuration (adds randomness to prevent thundering herd)
RETRY_JITTER_ENABLED = True
RETRY_JITTER_PERCENT = 0.1  # ±10% randomness

# =============================================================================
# HELPER FUNCTIONS FOR CONFIGURATION VALIDATION
# =============================================================================

def validate_retry_schedule(schedule):
    """Validate retry schedule configuration"""
    if not isinstance(schedule, list):
        raise ValueError("Retry schedule must be a list")
    
    if len(schedule) == 0:
        raise ValueError("Retry schedule cannot be empty")
    
    for i, delay in enumerate(schedule):
        if not isinstance(delay, (int, float)):
            raise ValueError(f"Retry delay at index {i} must be a number")
        
        if delay < 0:
            raise ValueError(f"Retry delay at index {i} cannot be negative")
    
    return True

def get_retry_schedule(job_type):
    """Get retry schedule for specific job type"""
    return JOB_SPECIFIC_RETRY_SCHEDULES.get(job_type, DEFAULT_RETRY_SCHEDULE_MINUTES)

def is_error_retryable(error_message):
    """Check if error should trigger retry based on error message"""
    error_lower = error_message.lower()
    
    # Check non-retryable patterns first
    for pattern in NON_RETRYABLE_ERROR_PATTERNS:
        if pattern in error_lower:
            return False
    
    # Check retryable patterns
    for pattern in RETRYABLE_ERROR_PATTERNS:
        if pattern in error_lower:
            return True
    
    # Default to non-retryable for unknown errors
    return False

def calculate_next_retry_delay(attempt_number, job_type='default'):
    """Calculate delay for next retry attempt"""
    schedule = get_retry_schedule(job_type)
    
    # If we've exhausted the schedule, no more retries
    if attempt_number >= len(schedule):
        return None
    
    base_delay = schedule[attempt_number]
    
    # Apply jitter if enabled
    if RETRY_JITTER_ENABLED and base_delay > 0:
        import random
        jitter = base_delay * RETRY_JITTER_PERCENT
        delay = base_delay + random.uniform(-jitter, jitter)
        return max(0, delay)  # Ensure non-negative
    
    return base_delay

def export_current_config():
    """Export current configuration for admin interface"""
    return {
        'default_retry_schedule': DEFAULT_RETRY_SCHEDULE_MINUTES,
        'job_specific_schedules': JOB_SPECIFIC_RETRY_SCHEDULES,
        'retryable_patterns': RETRYABLE_ERROR_PATTERNS,
        'non_retryable_patterns': NON_RETRYABLE_ERROR_PATTERNS,
        'max_total_retry_time_hours': MAX_TOTAL_RETRY_TIME_HOURS,
        'jitter_enabled': RETRY_JITTER_ENABLED,
        'jitter_percent': RETRY_JITTER_PERCENT
    }

# Validate configuration on module load
try:
    validate_retry_schedule(DEFAULT_RETRY_SCHEDULE_MINUTES)
    for job_type, schedule in JOB_SPECIFIC_RETRY_SCHEDULES.items():
        validate_retry_schedule(schedule)
    print("✅ Batch retry configuration validated successfully")
except ValueError as e:
    print(f"❌ Configuration validation error: {e}")
    raise 