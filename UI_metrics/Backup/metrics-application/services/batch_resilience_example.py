"""
Batch Resilience System Demo

This module demonstrates the comprehensive batch resilience capabilities:
- Automatic retry with exponential backoff
- Checkpoint/resume functionality
- Circuit breaker protection
- Transaction rollback
- Dead letter queue
- Recovery mechanisms

Usage Examples and Failure Scenarios:
1. Network failure during batch processing
2. Partial team processing failures
3. API rate limiting
4. Authentication failures
5. Recovery from checkpoints
"""

import time
import uuid
from datetime import datetime
from typing import Dict, Any

from database_new import db
from github_model import BatchJobAudit, Team
from services.batch_resilience_service import (
    BatchResilienceService,
    RetryPolicy,
    JobStatus,
)


class BatchResilienceDemo:
    """
    Demonstration of batch resilience capabilities with real-world scenarios.
    """

    def __init__(self):
        self.resilience_service = BatchResilienceService()

    def demo_network_failure_recovery(self) -> Dict[str, Any]:
        """
        Demonstrates automatic recovery from network failures with retry and checkpointing.

        Scenario:
        - Job starts processing teams
        - Network failure occurs after processing 3 teams
        - System automatically retries with exponential backoff
        - Job resumes from checkpoint after network is restored
        """
        print("\n🎯 DEMO: Network Failure Recovery")
        print("=" * 50)

        job_id = f"network_demo_{uuid.uuid4().hex[:8]}"

        def simulate_network_failure_job(**kwargs):
            """Simulates a job that fails due to network issues"""
            processed_teams = kwargs.get("processed_teams", [])
            attempt = kwargs.get("_attempt", 1)

            print(f"📡 Processing job (attempt {attempt})")
            print(f"📋 Previously processed teams: {processed_teams}")

            # Simulate processing teams
            teams_to_process = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
            remaining_teams = [
                t for t in teams_to_process if t not in processed_teams]

            for i, team_id in enumerate(remaining_teams):
                print(f"  ✅ Processing team {team_id}...")
                processed_teams.append(team_id)
                time.sleep(0.1)  # Simulate processing time

                # Simulate network failure after processing 3 teams on first
                # attempt
                if attempt == 1 and len(processed_teams) == 3:
                    print("  💥 NETWORK FAILURE OCCURRED!")
                    raise ConnectionError(
                        "Network unreachable - connection timeout")

                # Simulate temporary failure on second attempt
                if attempt == 2 and len(processed_teams) == 6:
                    print("  ⚠️ Temporary API error...")
                    raise Exception("API temporarily unavailable")

            return {
                "processed_teams": processed_teams,
                "total_processed": len(processed_teams),
                "success": True,
            }

        # Execute with resilience
        retry_policy = RetryPolicy(max_attempts=3, base_delay=2, max_delay=30)

        result = self.resilience_service.execute_resilient_job(
            job_id=job_id,
            job_type="network_demo",
            job_function=simulate_network_failure_job,
            retry_policy=retry_policy,
            checkpoint_enabled=True,
            processed_teams=[],
        )

        print(f"\n📊 Final Result:")
        print(f"  Success: {result['success']}")
        print(f"  Attempts: {result.get('attempt', 'Unknown')}")
        print(
            f"  Final Status: {
                result.get(
                    'result',
                    {}).get(
                    'success',
                    False)}")

        return result

    def demo_partial_failure_handling(self) -> Dict[str, Any]:
        """
        Demonstrates handling of partial failures where some teams succeed and others fail.

        Scenario:
        - Processing 10 teams
        - Teams 3, 7, and 9 have configuration issues
        - System continues processing other teams
        - Provides detailed failure analysis
        """
        print("\n🎯 DEMO: Partial Failure Handling")
        print("=" * 50)

        job_id = f"partial_demo_{uuid.uuid4().hex[:8]}"

        def simulate_partial_failure_job(**kwargs):
            """Simulates job with partial team failures"""

            teams_to_process = list(range(1, 11))  # Teams 1-10
            failed_teams = [3, 7, 9]  # These teams will fail
            results = {
                "successful_teams": [],
                "failed_teams": [],
                "total_metrics": 0,
                "errors": [],
            }

            for team_id in teams_to_process:
                print(f"  📈 Processing team {team_id}...")

                if team_id in failed_teams:
                    error_msg = f"Team {team_id}: Missing API configuration"
                    print(f"    ❌ {error_msg}")
                    results["failed_teams"].append(team_id)
                    results["errors"].append(error_msg)
                else:
                    # Simulate successful processing
                    metrics_collected = team_id * 10  # Simulate variable metrics
                    results["successful_teams"].append(team_id)
                    results["total_metrics"] += metrics_collected
                    print(
                        f"    ✅ Success: {metrics_collected} metrics collected")

                time.sleep(0.1)  # Simulate processing time

            # Determine if job should be considered successful
            success_rate = len(
                results["successful_teams"]) / len(teams_to_process)
            results["success"] = success_rate >= 0.7  # 70% success threshold
            results["partial_success"] = success_rate > 0 and success_rate < 1.0

            return results

        result = self.resilience_service.execute_resilient_job(
            job_id=job_id,
            job_type="partial_failure_demo",
            job_function=simulate_partial_failure_job,
            # No retry for config issues
            retry_policy=RetryPolicy(max_attempts=1),
            checkpoint_enabled=False,
        )

        print(f"\n📊 Partial Failure Results:")
        if result["success"]:
            job_result = result["result"]
            print(f"  ✅ Job Success: {job_result['success']}")
            print(
                f"  📈 Successful Teams: {len(job_result['successful_teams'])}")
            print(f"  ❌ Failed Teams: {len(job_result['failed_teams'])}")
            print(f"  📊 Total Metrics: {job_result['total_metrics']}")
            print(
                f"  ⚠️ Partial Success: {
                    job_result.get(
                        'partial_success',
                        False)}")

        return result

    def demo_circuit_breaker_protection(self) -> Dict[str, Any]:
        """
        Demonstrates circuit breaker protection for external API calls.

        Scenario:
        - Multiple teams using the same external tool (GitHub)
        - GitHub API starts failing consistently
        - Circuit breaker opens after threshold failures
        - Subsequent calls fail fast until circuit breaker resets
        """
        print("\n🎯 DEMO: Circuit Breaker Protection")
        print("=" * 50)

        # Simulate multiple API calls to GitHub
        github_circuit_breaker = self.resilience_service.get_circuit_breaker(
            "github")

        def simulate_github_api_call(team_id):
            """Simulates GitHub API call that may fail"""
            if team_id <= 3:
                # First 3 calls succeed
                print(f"  ✅ GitHub API call for team {team_id}: Success")
                return f"Data for team {team_id}"
            elif team_id <= 8:
                # Next 5 calls fail (will trigger circuit breaker)
                print(
                    f"  ❌ GitHub API call for team {team_id}: Network timeout")
                raise ConnectionError(f"GitHub API timeout for team {team_id}")
            else:
                # Later calls would succeed, but circuit breaker is open
                print(f"  ✅ GitHub API call for team {team_id}: Would succeed")
                return f"Data for team {team_id}"

        results = {
            "successful_calls": 0,
            "failed_calls": 0,
            "circuit_open_calls": 0}

        # Simulate 10 API calls
        for team_id in range(1, 11):
            try:
                result = github_circuit_breaker.call(
                    simulate_github_api_call, team_id)
                results["successful_calls"] += 1

            except Exception as e:
                if "Circuit breaker is OPEN" in str(e):
                    print(
                        f"  🚫 Circuit breaker OPEN - call to team {team_id} blocked")
                    results["circuit_open_calls"] += 1
                else:
                    results["failed_calls"] += 1

        print(f"\n🔌 Circuit Breaker Demo Results:")
        print(f"  ✅ Successful calls: {results['successful_calls']}")
        print(f"  ❌ Failed calls: {results['failed_calls']}")
        print(f"  🚫 Circuit blocked calls: {results['circuit_open_calls']}")
        print(
            f"  🔌 Circuit breaker is {
                'OPEN' if github_circuit_breaker.is_open else 'CLOSED'}")

        return results

    def demo_checkpoint_resume(self) -> Dict[str, Any]:
        """
        Demonstrates checkpoint and resume functionality for long-running jobs.

        Scenario:
        - Long-running job processing 20 teams
        - Job fails after processing 12 teams
        - System saves checkpoint with progress
        - Job resumes from checkpoint processing remaining 8 teams
        """
        print("\n🎯 DEMO: Checkpoint and Resume")
        print("=" * 50)

        job_id = f"checkpoint_demo_{uuid.uuid4().hex[:8]}"

        def simulate_long_running_job(**kwargs):
            """Simulates long-running job with checkpoint capability"""

            # Check for checkpoint data
            processed_teams = kwargs.get("processed_teams", [])
            total_teams = 20
            teams_to_process = list(range(1, total_teams + 1))
            remaining_teams = [
                t for t in teams_to_process if t not in processed_teams]

            if processed_teams:
                print(
                    f"📄 Resuming from checkpoint: {
                        len(processed_teams)} teams already processed")
                print(f"🔄 Processing remaining {len(remaining_teams)} teams")
            else:
                print(f"🚀 Starting fresh: processing all {total_teams} teams")

            results = {
                "processed_teams": processed_teams.copy(),
                "total_metrics": kwargs.get("total_metrics", 0),
                "processing_log": [],
            }

            for team_id in remaining_teams:
                print(f"  📈 Processing team {team_id}...")

                # Simulate processing time and metrics collection
                time.sleep(0.1)
                metrics = team_id * 5

                results["processed_teams"].append(team_id)
                results["total_metrics"] += metrics
                results["processing_log"].append(
                    f"Team {team_id}: {metrics} metrics")

                # Simulate failure after processing 12 total teams (on first
                # run)
                if len(results["processed_teams"]) == 12 and len(
                        processed_teams) == 0:
                    print(
                        f"  💥 SYSTEM FAILURE after processing {len(results['processed_teams'])} teams!"
                    )
                    # Update kwargs with current progress for checkpoint
                    kwargs.update(results)
                    raise Exception("System failure - disk space full")

            results["success"] = True
            return results

        # Execute with checkpoint enabled
        retry_policy = RetryPolicy(max_attempts=2, base_delay=3)

        result = self.resilience_service.execute_resilient_job(
            job_id=job_id,
            job_type="checkpoint_demo",
            job_function=simulate_long_running_job,
            retry_policy=retry_policy,
            checkpoint_enabled=True,
            processed_teams=[],
            total_metrics=0,
        )

        print(f"\n📋 Checkpoint Demo Results:")
        print(f"  Success: {result['success']}")
        print(f"  Total Attempts: {result.get('attempt', 'Unknown')}")

        if result["success"]:
            job_result = result["result"]
            print(f"  📈 Teams Processed: {len(job_result['processed_teams'])}")
            print(f"  📊 Total Metrics: {job_result['total_metrics']}")
            print(f"  ✅ Job Completed Successfully!")

        return result

    def demo_dead_letter_queue(self) -> Dict[str, Any]:
        """
        Demonstrates dead letter queue for jobs that fail all retry attempts.

        Scenario:
        - Job has persistent configuration error
        - All retry attempts fail
        - Job is moved to dead letter queue
        - Manual intervention flagged
        """
        print("\n🎯 DEMO: Dead Letter Queue")
        print("=" * 50)

        job_id = f"deadletter_demo_{uuid.uuid4().hex[:8]}"

        def simulate_persistent_failure(**kwargs):
            """Simulates job with persistent failure that can't be retried"""
            attempt = kwargs.get("_attempt", 1)
            print(
                f"  💥 Attempt {attempt}: Invalid API token - authentication failed")

            # This type of error shouldn't be retried
            raise Exception("Invalid API token: authentication failed")

        # Execute with retry policy
        retry_policy = RetryPolicy(max_attempts=3, base_delay=1)

        result = self.resilience_service.execute_resilient_job(
            job_id=job_id,
            job_type="dead_letter_demo",
            job_function=simulate_persistent_failure,
            team_id=1,
            retry_policy=retry_policy,
            checkpoint_enabled=False,
        )

        print(f"\n☠️ Dead Letter Queue Demo Results:")
        print(f"  Success: {result['success']}")
        print(f"  Total Attempts: {result.get('attempts', 'Unknown')}")
        print(f"  Final Error: {result.get('final_error', 'Unknown')}")

        # Check if job was moved to dead letter queue
        dead_letter_jobs = BatchJobAudit.query.filter_by(
            status="dead_letter").all()
        recent_dead_letter = [
            j
            for j in dead_letter_jobs
            if j.job_metadata and j.job_metadata.get("original_job_id") == job_id
        ]

        if recent_dead_letter:
            print(
                f"  ☠️ Job moved to dead letter queue - manual intervention required")

        return result

    def run_all_demos(self) -> Dict[str, Any]:
        """Run all resilience demonstrations"""
        print("\n🎪 BATCH RESILIENCE SYSTEM DEMONSTRATION")
        print("=" * 60)
        print("This demo shows enterprise-grade batch processing resilience:")
        print("- Automatic retry with exponential backoff")
        print("- Checkpoint/resume for interrupted jobs")
        print("- Circuit breaker protection for external APIs")
        print("- Partial failure handling")
        print("- Dead letter queue for persistent failures")
        print("- Transaction rollback and data consistency")

        demos = {
            "network_failure": self.demo_network_failure_recovery(),
            "partial_failure": self.demo_partial_failure_handling(),
            "circuit_breaker": self.demo_circuit_breaker_protection(),
            "checkpoint_resume": self.demo_checkpoint_resume(),
            "dead_letter_queue": self.demo_dead_letter_queue(),
        }

        # Generate summary report
        summary = {
            "total_demos": len(demos),
            "successful_demos": sum(
                1 for d in demos.values() if d.get("success")),
            "demo_results": demos,
            "system_health": self.resilience_service.get_job_health_status(),
            "timestamp": datetime.utcnow().isoformat(),
        }

        print(f"\n📋 DEMONSTRATION SUMMARY")
        print("=" * 40)
        print(f"Total Demos Run: {summary['total_demos']}")
        print(f"Successful Demos: {summary['successful_demos']}")
        print(f"System Health: {summary['system_health']['overall_health']}")

        return summary


def run_batch_resilience_demo():
    """Entry point for running the batch resilience demonstration"""
    demo = BatchResilienceDemo()
    return demo.run_all_demos()


if __name__ == "__main__":
    # Run demonstration
    with db.app.app_context():
        results = run_batch_resilience_demo()
        print(f"\n🎯 Demo completed! Check results for detailed analysis.")
