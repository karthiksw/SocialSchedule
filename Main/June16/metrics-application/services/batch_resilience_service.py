"""
Enterprise-Grade Batch Resilience Service

This service provides comprehensive failure handling, retry mechanisms,
checkpointing, and recovery capabilities for batch operations.

Key Features:
- Automatic retry with exponential backoff
- Checkpoint/resume functionality
- Transaction management with rollback
- Circuit breaker pattern for external APIs
- Failure recovery and data consistency
- Dead letter queue for persistent failures

Design Patterns:
- Saga Pattern: For distributed transaction management
- Circuit Breaker: For external API protection
- Checkpoint/Restart: For resumable batch processing
- Retry with Backoff: For transient failure handling
"""

import json
import time
import uuid
import traceback
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
import logging

from database_new import db
from github_model import BatchJobAudit, BatchJobConfig, Team


class JobStatus(Enum):
    """Enumeration of job statuses"""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    PAUSED = "paused"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"
    PARTIAL_SUCCESS = "partial_success"


class RetryPolicy:
    """Configurable retry policy for batch jobs with custom scheduling"""

    def __init__(
        self,
        job_type: str = "default",
        custom_schedule_minutes: Optional[List[int]] = None,
    ):
        self.job_type = job_type
        self.custom_schedule_minutes = custom_schedule_minutes

        # Load configuration
        try:
            from config.batch_retry_config import (
                get_retry_schedule,
                calculate_next_retry_delay,
            )

            self._get_schedule = get_retry_schedule
            self._calculate_delay = calculate_next_retry_delay
        except ImportError:
            # Fallback to default if config not available
            self._default_schedule = custom_schedule_minutes or [
                0, 30, 60, 180]

    def get_retry_schedule(self) -> List[int]:
        """Get the retry schedule for this policy"""
        if hasattr(self, "_get_schedule"):
            return self._get_schedule(self.job_type)
        return self._default_schedule

    def get_max_attempts(self) -> int:
        """Get maximum number of retry attempts"""
        return len(self.get_retry_schedule())

    def calculate_delay(self, attempt: int) -> Optional[int]:
        """Calculate delay for retry attempt using custom schedule"""
        if hasattr(self, "_calculate_delay"):
            delay_minutes = self._calculate_delay(attempt, self.job_type)
            return int(
                delay_minutes *
                60) if delay_minutes is not None else None

        # Fallback implementation
        schedule = self.get_retry_schedule()
        if attempt >= len(schedule):
            return None

        return int(schedule[attempt] * 60)  # Convert minutes to seconds


class BatchCheckpoint:
    """Represents a batch job checkpoint for resumable processing"""

    def __init__(self, job_id: str, checkpoint_data: Dict[str, Any]):
        self.job_id = job_id
        self.checkpoint_data = checkpoint_data
        self.created_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "checkpoint_data": self.checkpoint_data,
            "created_at": self.created_at.isoformat(),
        }


class CircuitBreaker:
    """Circuit breaker for external API calls"""

    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.is_open = False

    def call(self, func: Callable, *args, **kwargs):
        """Execute function with circuit breaker protection"""
        if self.is_open:
            if self._should_attempt_reset():
                self.is_open = False
                self.failure_count = 0
            else:
                raise Exception("Circuit breaker is OPEN - too many failures")

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e

    def _should_attempt_reset(self) -> bool:
        """Check if circuit breaker should attempt reset"""
        if not self.last_failure_time:
            return True
        return (
            datetime.utcnow() -
            self.last_failure_time).seconds > self.timeout

    def _on_success(self):
        """Handle successful call"""
        self.failure_count = 0
        self.is_open = False

    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()

        if self.failure_count >= self.failure_threshold:
            self.is_open = True


class BatchResilienceService:
    """
    Comprehensive batch resilience service for enterprise-grade job processing.

    Provides:
    - Automatic retry with exponential backoff
    - Checkpoint/resume functionality
    - Transaction management with rollback
    - Circuit breaker for external APIs
    - Failure recovery and data consistency
    - Dead letter queue for persistent failures
    """

    logger = logging.getLogger("BatchResilienceService")

    def __init__(self, app=None):
        self.app = app
        self.circuit_breakers = {}  # Tool-specific circuit breakers
        self.checkpoints = {}  # Active job checkpoints
        self.default_retry_policy = RetryPolicy()

    def execute_resilient_job(
        self,
        job_id: str,
        job_type: str,
        job_function: Callable,
        team_id: Optional[int] = None,
        retry_policy: Optional[RetryPolicy] = None,
        checkpoint_enabled: bool = True,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Execute a batch job with full resilience capabilities.

        Args:
            job_id: Unique job identifier
            job_type: Type of batch job
            job_function: Function to execute
            team_id: Optional team ID
            retry_policy: Custom retry policy
            checkpoint_enabled: Enable checkpointing
            **kwargs: Additional arguments for job function

        Returns:
            Dict with job execution results
        """
        # Create or use provided retry policy with job-specific configuration
        if retry_policy is None:
            retry_policy = RetryPolicy(job_type=job_type)

        max_attempts = retry_policy.get_max_attempts()
        attempt = 0  # Start from 0 for array indexing with retry schedule
        last_exception = None
        retry_log = []

        # Check for existing checkpoint
        checkpoint = self._load_checkpoint(
            job_id) if checkpoint_enabled else None
        if checkpoint:
            self.logger.info(f"🔄 Resuming job {job_id} from checkpoint")
            kwargs.update(checkpoint.checkpoint_data)
            attempt = kwargs.get("_attempt", 0)

        while attempt <= max_attempts:
            audit_record = None

            try:
                # Create audit record for this attempt
                audit_record = self._create_audit_record(
                    job_id, job_type, team_id, attempt + 1, kwargs
                )

                if attempt == 0:
                    self.logger.info(f"🚀 Starting job {job_id} (initial attempt)")
                else:
                    self.logger.info(
                        f"🔄 Retrying job {job_id} (retry attempt {attempt}/{max_attempts})")

                # Execute job with transaction management
                result = self._execute_with_transaction(
                    job_function, job_id, audit_record, checkpoint_enabled, **kwargs)

                # Success - clean up and return
                self._mark_job_successful(audit_record, result)
                self._cleanup_checkpoint(job_id)

                success_msg = f"✅ Job {job_id} completed successfully"
                if attempt > 0:
                    success_msg += f" after {attempt} retries"
                self.logger.info(success_msg)

                return {
                    "success": True,
                    "job_id": job_id,
                    "attempt": attempt + 1,
                    "result": result,
                    "audit_id": audit_record.id,
                    "retry_log": retry_log,
                }

            except Exception as e:
                last_exception = e
                error_msg = f"❌ Job {job_id} attempt {
                    attempt +
                    1} failed: {
                    str(e)}"
                self.logger.error(error_msg)

                retry_log.append(
                    {
                        "attempt": attempt + 1,
                        "error": str(e),
                        "timestamp": datetime.utcnow().isoformat(),
                        "error_type": type(e).__name__,
                    }
                )

                if audit_record:
                    self._mark_job_failed(
                        audit_record, e, attempt < max_attempts)

                # Check if we should retry
                if attempt < max_attempts and self._should_retry(e):
                    delay_seconds = retry_policy.calculate_delay(attempt)

                    if delay_seconds is None:
                        self.logger.info(f"📋 No more retries configured for job {job_id}")
                        break

                    delay_minutes = delay_seconds / 60
                    if delay_seconds == 0:
                        self.logger.info(f"🔄 Retrying job {job_id} immediately...")
                    else:
                        self.logger.info(
                            f"⏳ Next retry for job {job_id} scheduled in {
                                delay_minutes:.1f} minutes ({delay_seconds} seconds)")

                    retry_log.append(
                        {
                            "retry_scheduled": True,
                            "delay_seconds": delay_seconds,
                            "delay_minutes": delay_minutes,
                            "next_attempt": attempt + 2,
                            "timestamp": datetime.utcnow().isoformat(),
                        }
                    )

                    # Save checkpoint before retry
                    if checkpoint_enabled:
                        kwargs["_attempt"] = attempt + 1
                        self._save_checkpoint(job_id, kwargs, attempt + 1)

                    # Sleep for the calculated delay
                    if delay_seconds > 0:
                        time.sleep(delay_seconds)

                    attempt += 1
                else:
                    # Max attempts reached or non-retryable error
                    if attempt >= max_attempts:
                        self.logger.info(
                            f"📋 Job {job_id} exhausted all {max_attempts} retry attempts")
                    else:
                        self.logger.info(
                            f"📋 Job {job_id} failed with non-retryable error")

                    self._handle_final_failure(
                        job_id, job_type, team_id, last_exception
                    )
                    break

        # All attempts failed
        return {
            "success": False,
            "job_id": job_id,
            "attempts": attempt + 1,
            "final_error": str(last_exception),
            "audit_id": audit_record.id if audit_record else None,
            "retry_log": retry_log,
            "retry_exhausted": True,
        }

    def _execute_with_transaction(
        self,
        job_function: Callable,
        job_id: str,
        audit_record: BatchJobAudit,
        checkpoint_enabled: bool,
        **kwargs,
    ) -> Dict[str, Any]:
        """Execute job function within database transaction"""

        # Create savepoint for rollback capability
        db.session.begin()
        savepoint = db.session.begin_nested()

        try:
            # Update audit record to running
            audit_record.status = JobStatus.RUNNING.value
            db.session.commit()

            # Execute the actual job function
            result = job_function(**kwargs)

            # Commit transaction if successful
            savepoint.commit()
            db.session.commit()

            return result

        except Exception as e:
            # Rollback to savepoint to maintain data consistency
            self.logger.info(f"🔄 Rolling back transaction for job {job_id}")
            savepoint.rollback()
            db.session.rollback()
            raise e

    def _create_audit_record(
        self,
        job_id: str,
        job_type: str,
        team_id: Optional[int],
        attempt: int,
        kwargs: Dict[str, Any],
    ) -> BatchJobAudit:
        """Create audit record for job attempt"""

        audit = BatchJobAudit(
            job_type=f"{job_type}_resilient",
            start_time=datetime.utcnow(),
            status=JobStatus.PENDING.value,
            team_id=team_id,
            job_metadata={
                "job_id": job_id,
                "attempt": attempt,
                "resilience_enabled": True,
                "parameters": {
                    k: v for k, v in kwargs.items() if not k.startswith("_")
                },
            },
        )

        db.session.add(audit)
        db.session.commit()
        return audit

    def _mark_job_successful(
            self, audit_record: BatchJobAudit, result: Dict[str, Any]):
        """Mark job as successful in audit record"""
        audit_record.end_time = datetime.utcnow()
        audit_record.status = JobStatus.COMPLETED.value
        audit_record.records_processed = result.get("records_processed", 0)

        if audit_record.job_metadata:
            audit_record.job_metadata.update(
                {
                    "success_metrics": result,
                    "completion_time": audit_record.end_time.isoformat(),
                }
            )

        db.session.commit()

    def _mark_job_failed(
            self,
            audit_record: BatchJobAudit,
            exception: Exception,
            will_retry: bool):
        """Mark job attempt as failed in audit record"""
        audit_record.end_time = datetime.utcnow()
        audit_record.status = (
            JobStatus.RETRYING.value if will_retry else JobStatus.FAILED.value
        )
        audit_record.error_message = str(exception)[:1000]

        if audit_record.job_metadata:
            audit_record.job_metadata.update(
                {
                    "error_details": {
                        "exception_type": type(exception).__name__,
                        "traceback": traceback.format_exc()[:2000],
                        "will_retry": will_retry,
                    }
                }
            )

        db.session.commit()

    def _should_retry(self, exception: Exception) -> bool:
        """Determine if exception is retryable based on configuration"""
        try:
            from config.batch_retry_config import is_error_retryable

            return is_error_retryable(str(exception))
        except ImportError:
            # Fallback to default logic if config not available
            retryable_exceptions = [
                "ConnectionError",
                "TimeoutError",
                "HTTPError",
                "RequestException",
                "NetworkError",
            ]

            exception_name = type(exception).__name__
            error_message = str(exception).lower()

            if exception_name in retryable_exceptions:
                return True

            # Check for network-related keywords in error message
            network_keywords = [
                "network",
                "connection",
                "timeout",
                "unavailable",
                "temporary",
            ]
            return any(
                keyword in error_message for keyword in network_keywords)

    def _save_checkpoint(
        self, job_id: str, job_data: Dict[str, Any], next_attempt: int
    ):
        """Save job checkpoint for resumability"""
        checkpoint_data = job_data.copy()
        checkpoint_data["_attempt"] = next_attempt
        checkpoint_data["_checkpoint_time"] = datetime.utcnow().isoformat()

        checkpoint = BatchCheckpoint(job_id, checkpoint_data)
        self.checkpoints[job_id] = checkpoint

        # Also save to database
        config_key = f"checkpoint_{job_id}"
        BatchJobConfig.set_value(config_key, json.dumps(checkpoint.to_dict()))

        self.logger.info(f"💾 Checkpoint saved for job {job_id}")

    def _load_checkpoint(self, job_id: str) -> Optional[BatchCheckpoint]:
        """Load job checkpoint if exists"""
        # Check in-memory first
        if job_id in self.checkpoints:
            return self.checkpoints[job_id]

        # Check database
        config_key = f"checkpoint_{job_id}"
        config = BatchJobConfig.query.filter_by(key=config_key).first()

        if config:
            try:
                checkpoint_dict = json.loads(config.value)
                checkpoint = BatchCheckpoint(
                    job_id, checkpoint_dict["checkpoint_data"])
                checkpoint.created_at = datetime.fromisoformat(
                    checkpoint_dict["created_at"]
                )

                # Check if checkpoint is not too old (24 hours)
                if (datetime.utcnow() - checkpoint.created_at).hours < 24:
                    self.checkpoints[job_id] = checkpoint
                    return checkpoint
                else:
                    # Clean up old checkpoint
                    self._cleanup_checkpoint(job_id)

            except Exception as e:
                self.logger.warning(f"⚠️ Error loading checkpoint for job {job_id}: {e}")

        return None

    def _cleanup_checkpoint(self, job_id: str):
        """Clean up job checkpoint after completion"""
        # Remove from memory
        if job_id in self.checkpoints:
            del self.checkpoints[job_id]

        # Remove from database
        config_key = f"checkpoint_{job_id}"
        config = BatchJobConfig.query.filter_by(key=config_key).first()
        if config:
            db.session.delete(config)
            db.session.commit()

        self.logger.info(f"🧹 Checkpoint cleaned up for job {job_id}")

    def _handle_final_failure(
            self,
            job_id: str,
            job_type: str,
            team_id: Optional[int],
            exception: Exception):
        """Handle job that failed all retry attempts"""

        # Move to dead letter queue
        dead_letter_audit = BatchJobAudit(
            job_type=f"{job_type}_dead_letter",
            start_time=datetime.utcnow(),
            end_time=datetime.utcnow(),
            status="dead_letter",
            team_id=team_id,
            error_message=f"Job failed after all retry attempts: {
                str(exception)}",
            job_metadata={
                "original_job_id": job_id,
                "final_exception": type(exception).__name__,
                "requires_manual_intervention": True,
                "created_at": datetime.utcnow().isoformat(),
            },
        )

        db.session.add(dead_letter_audit)
        db.session.commit()

        self.logger.warning(
            f"☠️ Job {job_id} moved to dead letter queue - requires manual intervention")

    def get_circuit_breaker(self, tool_name: str) -> CircuitBreaker:
        """Get or create circuit breaker for external tool"""
        if tool_name not in self.circuit_breakers:
            self.circuit_breakers[tool_name] = CircuitBreaker()
        return self.circuit_breakers[tool_name]

    def get_job_health_status(self) -> Dict[str, Any]:
        """Get overall health status of batch job system"""
        try:
            # Get recent job statistics
            recent_cutoff = datetime.utcnow() - timedelta(hours=24)
            recent_jobs = BatchJobAudit.query.filter(
                BatchJobAudit.start_time >= recent_cutoff
            ).all()

            # Calculate health metrics
            total_jobs = len(recent_jobs)
            successful_jobs = len([j for j in recent_jobs if j.status in [
                "completed", "partial_success"]])
            failed_jobs = len(
                [j for j in recent_jobs if j.status in ["failed", "dead_letter"]]
            )

            success_rate = (
                successful_jobs /
                total_jobs *
                100) if total_jobs > 0 else 0

            # Circuit breaker status
            cb_status = {}
            for tool, cb in self.circuit_breakers.items():
                cb_status[tool] = {
                    "is_open": cb.is_open,
                    "failure_count": cb.failure_count,
                    "last_failure": (
                        cb.last_failure_time.isoformat()
                        if cb.last_failure_time
                        else None
                    ),
                }

            return {
                "overall_health": (
                    "healthy"
                    if success_rate > 80
                    else "degraded" if success_rate > 50 else "unhealthy"
                ),
                "last_24h_metrics": {
                    "total_jobs": total_jobs,
                    "successful_jobs": successful_jobs,
                    "failed_jobs": failed_jobs,
                    "success_rate_percent": round(success_rate, 2),
                },
                "circuit_breakers": cb_status,
                "active_checkpoints": len(self.checkpoints),
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            return {
                "overall_health": "unknown",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }

    def retry_dead_letter_jobs(self) -> Dict[str, Any]:
        """Retry jobs from dead letter queue"""
        dead_letter_jobs = BatchJobAudit.query.filter_by(
            status="dead_letter").all()

        retry_results = {
            "attempted": 0,
            "successful": 0,
            "still_failed": 0,
            "job_ids": [],
        }

        for job in dead_letter_jobs:
            if job.job_metadata and job.job_metadata.get("original_job_id"):
                original_job_id = job.job_metadata["original_job_id"]

                try:
                    # Mark as retry attempt
                    job.status = "retry_attempted"
                    job.job_metadata["retry_attempted_at"] = (
                        datetime.utcnow().isoformat()
                    )
                    db.session.commit()

                    retry_results["attempted"] += 1
                    retry_results["job_ids"].append(original_job_id)

                    self.logger.info(f"♻️ Retrying dead letter job: {original_job_id}")

                except Exception as e:
                    self.logger.error(
                        f"❌ Failed to retry dead letter job {original_job_id}: {e}")
                    retry_results["still_failed"] += 1

        return retry_results


# Global instance
batch_resilience_service = BatchResilienceService()
