"""
Rate Limiter Service

This service provides rate limiting functionality for external API calls.
It implements:
1. Token bucket algorithm for rate limiting
2. Circuit breaker pattern for API protection
3. Configurable limits per tool
"""

import time
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import Dict, Optional
from enum import Enum
from threading import Lock
from collections import defaultdict
import logging

class CircuitState(Enum):
    """Circuit breaker states"""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"         # No requests allowed
    HALF_OPEN = "half_open"  # Testing if service is back

@dataclass
class TokenBucket:
    """Token bucket for rate limiting"""
    capacity: int
    refill_rate: float  # tokens per second
    tokens: float = 0.0
    last_refill: float = 0.0
    lock: Lock = None

    def __post_init__(self):
        self.tokens = float(self.capacity)
        self.last_refill = time.time()
        self.lock = Lock()

    def refill(self):
        """Refill tokens based on elapsed time"""
        now = time.time()
        elapsed = now - self.last_refill
        self.tokens = min(
            self.capacity,
            self.tokens + elapsed * self.refill_rate
        )
        self.last_refill = now

    def try_consume(self, tokens: int = 1) -> bool:
        """Try to consume tokens"""
        with self.lock:
            self.refill()
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False

class CircuitBreaker:
    """Circuit breaker implementation"""
    def __init__(self, failure_threshold: int = 5, 
                 reset_timeout: int = 60, 
                 half_open_timeout: int = 30):
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout  # seconds
        self.half_open_timeout = half_open_timeout  # seconds
        self.failures = 0
        self.last_failure_time = None
        self.state = CircuitState.CLOSED
        self.lock = Lock()

    def record_failure(self):
        """Record a failure and potentially open the circuit"""
        with self.lock:
            self.failures += 1
            self.last_failure_time = datetime.utcnow()
            if self.failures >= self.failure_threshold:
                self.state = CircuitState.OPEN

    def record_success(self):
        """Record a success and potentially close the circuit"""
        with self.lock:
            self.failures = 0
            self.state = CircuitState.CLOSED

    def can_execute(self) -> bool:
        """Check if execution is allowed"""
        with self.lock:
            if self.state == CircuitState.CLOSED:
                return True

            if self.state == CircuitState.OPEN:
                if (datetime.utcnow() - self.last_failure_time) > timedelta(seconds=self.reset_timeout):
                    self.state = CircuitState.HALF_OPEN
                    return True
                return False

            # HALF_OPEN state
            if (datetime.utcnow() - self.last_failure_time) > timedelta(seconds=self.half_open_timeout):
                return True
            return False

class RateLimiter:
    logger = logging.getLogger("RateLimiter")
    """Rate limiter implementation"""
    def __init__(self):
        self.limits = {
            'github': {'max_requests': 50, 'window_seconds': 60},  # More lenient for development
            'jira': {'max_requests': 50, 'window_seconds': 60},
            'sonar': {'max_requests': 50, 'window_seconds': 60}
        }
        self.requests = defaultdict(list)
        self.failures = defaultdict(int)
        self.circuit_breakers = defaultdict(lambda: False)
        
    def reset(self, tool_name=None):
        """Reset rate limiter state"""
        if tool_name:
            self.requests[tool_name] = []
            self.failures[tool_name] = 0
            self.circuit_breakers[tool_name] = False
        else:
            self.requests.clear()
            self.failures.clear()
            self.circuit_breakers.clear()
            
    def can_execute(self, tool_name):
        """Check if execution is allowed"""
        # Reset if circuit breaker has been open for more than 5 minutes
        if self.circuit_breakers[tool_name]:
            last_failure = max(self.requests[tool_name]) if self.requests[tool_name] else 0
            if time.time() - last_failure > 300:  # 5 minutes
                self.reset(tool_name)
                
        # Clean old requests
        now = time.time()
        window = self.limits[tool_name]['window_seconds']
        self.requests[tool_name] = [t for t in self.requests[tool_name] if now - t < window]
        
        # Check limits
        if len(self.requests[tool_name]) >= self.limits[tool_name]['max_requests']:
            return False
            
        return not self.circuit_breakers[tool_name]

    def record_success(self, tool_name: str):
        """Record successful execution"""
        if tool_name in self.circuit_breakers:
            self.circuit_breakers[tool_name] = False

    def record_failure(self, tool_name: str):
        """Record failed execution"""
        if tool_name in self.circuit_breakers:
            self.circuit_breakers[tool_name] = True

    def get_status(self) -> Dict:
        """Get current rate limiter status"""
        status = {}
        for tool_name in self.limits:
            status[tool_name] = {
                'rate_limit': {
                    'max_requests': self.limits[tool_name]['max_requests'],
                    'window_seconds': self.limits[tool_name]['window_seconds']
                },
                'circuit_breaker': self.circuit_breakers[tool_name]
            }
        return status

# Global rate limiter instance
rate_limiter = RateLimiter() 