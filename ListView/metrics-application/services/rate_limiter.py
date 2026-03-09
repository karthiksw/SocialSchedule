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
    """Rate limiter implementation"""
    def __init__(self):
        # Default rate limits per tool
        self.rate_limits = {
            'github': TokenBucket(capacity=5000, refill_rate=1.0),  # GitHub API typically has 5000/hour limit
            'jira': TokenBucket(capacity=1000, refill_rate=0.5),    # Conservative Jira limit
            'sonar': TokenBucket(capacity=500, refill_rate=0.2)     # Conservative SonarQube limit
        }

        # Circuit breakers per tool
        self.circuit_breakers = {
            'github': CircuitBreaker(failure_threshold=5, reset_timeout=300),  # 5 failures, 5 min reset
            'jira': CircuitBreaker(failure_threshold=3, reset_timeout=180),    # 3 failures, 3 min reset
            'sonar': CircuitBreaker(failure_threshold=3, reset_timeout=180)    # 3 failures, 3 min reset
        }

    def can_execute(self, tool_name: str, tokens: int = 1) -> bool:
        """Check if execution is allowed for a tool"""
        if tool_name not in self.rate_limits:
            return True  # No rate limiting for unknown tools

        # Check circuit breaker first
        circuit_breaker = self.circuit_breakers.get(tool_name)
        if circuit_breaker and not circuit_breaker.can_execute():
            return False

        # Then check rate limit
        return self.rate_limits[tool_name].try_consume(tokens)

    def record_success(self, tool_name: str):
        """Record successful execution"""
        if tool_name in self.circuit_breakers:
            self.circuit_breakers[tool_name].record_success()

    def record_failure(self, tool_name: str):
        """Record failed execution"""
        if tool_name in self.circuit_breakers:
            self.circuit_breakers[tool_name].record_failure()

    def get_status(self) -> Dict:
        """Get current rate limiter status"""
        status = {}
        for tool_name in self.rate_limits:
            bucket = self.rate_limits[tool_name]
            circuit = self.circuit_breakers[tool_name]
            status[tool_name] = {
                'rate_limit': {
                    'remaining_tokens': bucket.tokens,
                    'capacity': bucket.capacity,
                    'refill_rate': bucket.refill_rate
                },
                'circuit_breaker': {
                    'state': circuit.state.value,
                    'failures': circuit.failures,
                    'last_failure': circuit.last_failure_time.isoformat() if circuit.last_failure_time else None
                }
            }
        return status

# Global rate limiter instance
rate_limiter = RateLimiter() 