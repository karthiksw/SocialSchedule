"""
Batch Job Retry and Parallel Processing Configuration

This module provides configuration settings for:
1. Retry schedules and policies for batch jobs
2. Parallel processing settings for data collection
"""

import os
from typing import List, Optional, Dict

# Retry schedule configuration
DEFAULT_RETRY_SCHEDULE = [0, 30, 60, 180]  # Minutes between retries

# Tool-specific retry schedules (in minutes)
TOOL_RETRY_SCHEDULES = {
    'github': [0, 30, 60, 120],  # Longer intervals for large repos
    'jira': [0, 30, 60, 120],    # Standard for Jira
    'sonar': [0, 30, 60, 180],   # Standard for SonarQube
}

# Parallel processing configuration
PARALLEL_PROCESSING = {
    'enabled': True,  # Enable/disable parallel processing
    'max_workers': 2,  # Reduced workers to avoid API rate limits
    'timeout_seconds': 1800,  # 30 minutes timeout for large repos
}

def get_retry_schedule(job_type: str = 'default') -> List[int]:
    """Get retry schedule for a specific job type"""
    return TOOL_RETRY_SCHEDULES.get(job_type, DEFAULT_RETRY_SCHEDULE)

def calculate_next_retry_delay(attempt: int, job_type: str = 'default') -> Optional[int]:
    """Calculate delay for next retry attempt"""
    schedule = get_retry_schedule(job_type)
    if attempt >= len(schedule):
        return None
    return schedule[attempt]

def get_parallel_config() -> Dict:
    """Get parallel processing configuration"""
    return {
        'enabled': os.getenv('BATCH_PARALLEL_ENABLED', 'true').lower() == 'true',
        'max_workers': int(os.getenv('BATCH_MAX_WORKERS', PARALLEL_PROCESSING['max_workers'])),
        'timeout_seconds': int(os.getenv('BATCH_TIMEOUT_SECONDS', PARALLEL_PROCESSING['timeout_seconds']))
    } 