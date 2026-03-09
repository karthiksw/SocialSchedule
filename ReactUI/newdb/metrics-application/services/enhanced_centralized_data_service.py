"""
Enhanced Centralized Data Service with Batch Resilience

This service extends the original CentralizedDataService with:
- Comprehensive error handling and recovery
- Checkpoint/resume functionality
- Retry mechanisms with exponential backoff
- Transaction management with rollback
- Circuit breaker protection for external APIs
- Dead letter queue for persistent failures

Usage:
- Replaces original centralized_data_service for resilient batch processing
- Maintains same interface but adds resilience capabilities
- Provides detailed failure analysis and recovery options
"""

import json
import traceback
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

from database_new import db
from github_model import Team, Configuration, BatchJobAudit
from services.github_service import GitHubService
from services.jira_service import JiraService
from services.sonar_service import SonarService
from services.postgresql_metrics_service import postgresql_metrics_service
from services.batch_resilience_service import (
    BatchResilienceService,
    RetryPolicy,
    JobStatus,
)


class EnhancedCentralizedDataService:
    """
    Enhanced centralized data service with comprehensive resilience capabilities.

    Key Features:
    - Automatic retry with exponential backoff
    - Checkpoint/resume for long-running jobs
    - Transaction rollback on failure
    - Circuit breaker for external APIs
    - Detailed failure analysis
    - Recovery mechanisms for partial failures
    """

    def __init__(self):
        self.github_service = None
        self.jira_service = None
        self.sonar_service = None
        self.resilience_service = BatchResilienceService()

        # Configure retry policies for different job types
        self.retry_policies = {
            "full_historical_sync": RetryPolicy(
                max_attempts=3,
                base_delay=10,
                max_delay=600,
                exponential_multiplier=2.0),
            "incremental_sync": RetryPolicy(
                max_attempts=5,
                base_delay=5,
                max_delay=300,
                exponential_multiplier=1.5),
            "team_data_collection": RetryPolicy(
                max_attempts=3,
                base_delay=3,
                max_delay=180,
                exponential_multiplier=2.0),
        }

    def collect_all_team_data_resilient(
        self, full_historical_sync: bool = False
    ) -> Dict[str, Any]:
        """
        Resilient version of collect_all_team_data with comprehensive error handling.

        Features:
        - Automatic retry on network failures
        - Checkpoint/resume for interrupted jobs
        - Partial success handling
        - Detailed failure analysis
        - Transaction consistency

        Args:
            full_historical_sync: If True, performs comprehensive historical data collection

        Returns:
            Dict with collection results, retry information, and recovery details
        """
        job_id = str(uuid.uuid4())
        job_type = (
            "full_historical_sync" if full_historical_sync else "incremental_sync")

        print(f"🚀 Starting resilient batch job: {job_id} ({job_type})")

        def _execute_collection(**kwargs) -> Dict[str, Any]:
            return self._execute_resilient_collection(
                job_id=job_id, full_historical_sync=full_historical_sync, **kwargs)

        # Execute with resilience service
        result = self.resilience_service.execute_resilient_job(
            job_id=job_id,
            job_type=job_type,
            job_function=_execute_collection,
            retry_policy=self.retry_policies[job_type],
            checkpoint_enabled=True,
            full_historical_sync=full_historical_sync,
        )

        return result

    def _execute_resilient_collection(
        self, job_id: str, full_historical_sync: bool, **kwargs
    ) -> Dict[str, Any]:
        """
        Execute the actual data collection with resilience features.

        This method handles:
        - Team processing with checkpoints
        - Individual tool failures
        - Partial success scenarios
        - Progress tracking
        """
        collection_start = datetime.utcnow()

        # Initialize or resume from checkpoint
        checkpoint_data = kwargs.get("_checkpoint_data", {})
        processed_teams = checkpoint_data.get("processed_teams", [])
        failed_teams = checkpoint_data.get("failed_teams", [])

        results = {
            "job_id": job_id,
            "start_time": collection_start,
            "teams_processed": len(processed_teams),
            "teams_successful": 0,
            "teams_failed": len(failed_teams),
            "total_metrics_collected": checkpoint_data.get(
                "total_metrics_collected", 0
            ),
            "collection_mode": (
                "full_historical" if full_historical_sync else "incremental"
            ),
            "errors": failed_teams.copy(),
            "checkpoint_enabled": True,
            "recovery_info": {
                "resumed_from_checkpoint": bool(checkpoint_data),
                "previously_processed": len(processed_teams),
                "previously_failed": len(failed_teams),
            },
            "summary_by_tool": checkpoint_data.get(
                "summary_by_tool",
                {
                    "github": {"teams": 0, "metrics": 0, "errors": 0},
                    "jira": {"teams": 0, "metrics": 0, "errors": 0},
                    "sonar": {"teams": 0, "metrics": 0, "errors": 0},
                },
            ),
        }

        try:
            teams = Team.query.all()
            remaining_teams = [t for t in teams if t.id not in processed_teams]

            if checkpoint_data:
                print(
                    f"📄 Resuming from checkpoint: {
                        len(processed_teams)} teams already processed")
                print(f"🔄 Processing remaining {len(remaining_teams)} teams")

            total_teams = len(teams)
            print(
                f"📊 Processing {
                    len(remaining_teams)} teams (total: {total_teams})")

            # Process each remaining team with individual error handling
            for i, team in enumerate(remaining_teams):
                try:
                    print(
                        f"📈 Processing team {team.id} ({team.name}) - {i + 1}/{len(remaining_teams)}"
                    )

                    # Process individual team with resilience
                    team_result = self._process_team_resilient(
                        team.id, full_historical_sync, job_id
                    )

                    results["teams_processed"] += 1
                    processed_teams.append(team.id)

                    if team_result["success"]:
                        results["teams_successful"] += 1
                        results["total_metrics_collected"] += team_result[
                            "metrics_collected"
                        ]

                        # Update tool-specific statistics
                        for tool, stats in team_result["tool_stats"].items():
                            if tool in results["summary_by_tool"]:
                                results["summary_by_tool"][tool]["teams"] += 1
                                results["summary_by_tool"][tool][
                                    "metrics"
                                ] += stats.get("metrics", 0)
                    else:
                        results["teams_failed"] += 1
                        results["errors"].extend(team_result["errors"])
                        failed_teams.append(
                            {
                                "team_id": team.id,
                                "team_name": team.name,
                                "errors": team_result["errors"],
                                "failed_at": datetime.utcnow().isoformat(),
                            }
                        )

                    # Create checkpoint every 5 teams or on failures
                    if (i + 1) % 5 == 0 or not team_result["success"]:
                        self._create_progress_checkpoint(
                            job_id,
                            processed_teams,
                            failed_teams,
                            results["total_metrics_collected"],
                            results["summary_by_tool"],
                        )

                except Exception as e:
                    error_info = {
                        "team_id": team.id,
                        "team_name": team.name,
                        "error": str(e),
                        "exception_type": type(e).__name__,
                        "failed_at": datetime.utcnow().isoformat(),
                    }

                    results["errors"].append(error_info)
                    results["teams_failed"] += 1
                    failed_teams.append(error_info)

                    print(f"❌ Critical error processing team {team.id}: {e}")

                    # Continue with next team instead of failing entire job
                    continue

            # Final results
            results["end_time"] = datetime.utcnow()
            results["duration_seconds"] = (
                results["end_time"] - collection_start
            ).total_seconds()
            results["success"] = results["teams_successful"] > 0
            results["partial_success"] = (
                results["teams_failed"] > 0 and results["teams_successful"] > 0
            )

            # Determine final status
            if results["teams_successful"] == 0:
                results["final_status"] = "failed"
            elif results["teams_failed"] == 0:
                results["final_status"] = "completed"
            else:
                results["final_status"] = "partial_success"

            print(f"✅ Resilient data collection completed")
            print(
                f"📈 Results: {
                    results['teams_successful']}/{
                    results['teams_processed']} teams successful")
            print(
                f"📊 Total metrics collected: {
                    results['total_metrics_collected']}")

            if results["teams_failed"] > 0:
                print(
                    f"⚠️ {
                        results['teams_failed']} teams failed - see error details")

            return results

        except Exception as e:
            results["end_time"] = datetime.utcnow()
            results["duration_seconds"] = (
                results["end_time"] - collection_start
            ).total_seconds()
            results["critical_error"] = str(e)
            results["success"] = False
            results["final_status"] = "failed"

            print(f"💥 Critical error in resilient data collection: {e}")
            traceback.print_exc()

            # Re-raise for resilience service to handle
            raise e

    def _process_team_resilient(
        self, team_id: int, full_historical_sync: bool, parent_job_id: str
    ) -> Dict[str, Any]:
        """
        Process individual team with resilience and circuit breaker protection.

        Features:
        - Circuit breaker for each external tool
        - Individual tool failure isolation
        - Partial success handling
        - Retry logic for network issues
        """
        team_job_id = f"{parent_job_id}_team_{team_id}"

        def _execute_team_collection(**kwargs) -> Dict[str, Any]:
            return self._collect_team_data_protected(
                team_id=team_id, full_historical_sync=full_historical_sync, **kwargs)

        # Execute team processing with resilience
        result = self.resilience_service.execute_resilient_job(
            job_id=team_job_id,
            job_type="team_data_collection",
            job_function=_execute_team_collection,
            team_id=team_id,
            retry_policy=self.retry_policies["team_data_collection"],
            checkpoint_enabled=False,  # Team-level checkpoints not needed
            team_id=team_id,
            full_historical_sync=full_historical_sync,
        )

        return (
            result.get("result", {})
            if result.get("success")
            else {
                "success": False,
                "errors": [result.get("final_error", "Unknown error")],
                "metrics_collected": 0,
                "tool_stats": {},
            }
        )

    def _collect_team_data_protected(
        self, team_id: int, full_historical_sync: bool, **kwargs
    ) -> Dict[str, Any]:
        """
        Collect team data with circuit breaker protection for external APIs.
        """
        team_start = datetime.utcnow()
        result = {
            "team_id": team_id,
            "start_time": team_start,
            "success": False,
            "metrics_collected": 0,
            "collection_mode": (
                "full_historical" if full_historical_sync else "incremental"
            ),
            "errors": [],
            "tool_stats": {
                "github": {
                    "attempted": False,
                    "success": False,
                    "metrics": 0,
                    "error": None,
                    "circuit_breaker_status": "closed",
                },
                "jira": {
                    "attempted": False,
                    "success": False,
                    "metrics": 0,
                    "error": None,
                    "circuit_breaker_status": "closed",
                },
                "sonar": {
                    "attempted": False,
                    "success": False,
                    "metrics": 0,
                    "error": None,
                    "circuit_breaker_status": "closed",
                },
            },
        }

        try:
            # Get team configurations
            configs = Configuration.query.filter_by(team_id=team_id).all()
            if not configs:
                result["errors"].append(
                    f"No configurations found for team {team_id}")
                return result

            config_dict = {config.tool_name: config for config in configs}
            tools_attempted = 0
            tools_successful = 0

            # Process each tool with circuit breaker protection
            for tool_name, config in config_dict.items():
                if not (config.url and config.api_token):
                    continue

                try:
                    # Get circuit breaker for this tool
                    circuit_breaker = self.resilience_service.get_circuit_breaker(
                        tool_name)
                    result["tool_stats"][tool_name]["circuit_breaker_status"] = (
                        "open" if circuit_breaker.is_open else "closed")

                    # Execute tool collection with circuit breaker protection
                    def _collect_tool():
                        return self._collect_tool_data(
                            team_id, tool_name, config, full_historical_sync
                        )

                    tool_result = circuit_breaker.call(_collect_tool)

                    result["tool_stats"][tool_name] = tool_result
                    result["tool_stats"][tool_name]["circuit_breaker_status"] = "closed"
                    tools_attempted += 1

                    if tool_result["success"]:
                        tools_successful += 1
                        result["metrics_collected"] += tool_result["metrics"]
                    else:
                        result["errors"].append(
                            f"{tool_name}: {tool_result['error']}")

                except Exception as e:
                    error_msg = (
                        f"Circuit breaker or tool error for {tool_name}: {
                            str(e)}")
                    result["errors"].append(error_msg)
                    result["tool_stats"][tool_name]["error"] = error_msg
                    result["tool_stats"][tool_name]["circuit_breaker_status"] = "error"

                    # Don't fail entire team for one tool failure
                    continue

            # Team is successful if at least one tool succeeded
            result["success"] = tools_successful > 0
            result["partial_success"] = (
                tools_successful > 0 and tools_successful < tools_attempted
            )
            result["end_time"] = datetime.utcnow()
            result["duration_seconds"] = (
                result["end_time"] - team_start
            ).total_seconds()

            return result

        except Exception as e:
            result["end_time"] = datetime.utcnow()
            result["duration_seconds"] = (
                result["end_time"] - team_start
            ).total_seconds()
            result["errors"].append(
                f"Critical team collection error: {
                    str(e)}")

            # Re-raise for resilience service to handle
            raise e

    def _collect_tool_data(
        self,
        team_id: int,
        tool_name: str,
        config: Configuration,
        full_historical_sync: bool,
    ) -> Dict[str, Any]:
        """
        Collect data from specific tool - same as original but with better error reporting.
        """
        tool_start = datetime.utcnow()
        result = {
            "attempted": True,
            "success": False,
            "metrics": 0,
            "error": None,
            "tool_name": tool_name,
            "start_time": tool_start,
        }

        try:
            if tool_name == "github":
                if not self.github_service:
                    self.github_service = GitHubService(
                        config.url, config.api_token)
                else:
                    self.github_service.base_url = config.url
                    self.github_service.token = config.api_token

                data = self.github_service.fetch_comprehensive_data()
                stored_count = postgresql_metrics_service.store_github_metrics(
                    team_id, data
                )
                result["metrics"] = stored_count

            elif tool_name == "jira":
                if not self.jira_service:
                    self.jira_service = JiraService(
                        config.url, config.api_token)
                else:
                    self.jira_service.server_url = config.url
                    self.jira_service.api_token = config.api_token

                data = self.jira_service.fetch_comprehensive_data()
                stored_count = postgresql_metrics_service.store_jira_metrics(
                    team_id, data
                )
                result["metrics"] = stored_count

            elif tool_name == "sonar":
                if not self.sonar_service:
                    self.sonar_service = SonarService(
                        config.url, config.api_token)
                else:
                    self.sonar_service.server_url = config.url
                    self.sonar_service.token = config.api_token

                data = self.sonar_service.fetch_comprehensive_data()
                stored_count = postgresql_metrics_service.store_sonar_metrics(
                    team_id, data
                )
                result["metrics"] = stored_count

            else:
                result["error"] = f"Unknown tool: {tool_name}"
                return result

            result["success"] = True
            result["end_time"] = datetime.utcnow()
            result["duration_seconds"] = (
                result["end_time"] - tool_start
            ).total_seconds()

            print(
                f"✅ {tool_name} data collected for team {team_id}: {
                    result['metrics']} metrics")
            return result

        except Exception as e:
            result["error"] = str(e)
            result["end_time"] = datetime.utcnow()
            result["duration_seconds"] = (
                result["end_time"] - tool_start
            ).total_seconds()
            result["exception_type"] = type(e).__name__

            print(
                f"❌ Error collecting {tool_name} data for team {team_id}: {e}")

            # Re-raise for circuit breaker to handle
            raise e

    def _create_progress_checkpoint(
        self,
        job_id: str,
        processed_teams: List[int],
        failed_teams: List[Dict],
        total_metrics: int,
        tool_summary: Dict,
    ) -> None:
        """Create progress checkpoint for resumable processing"""

        checkpoint_data = {
            "processed_teams": processed_teams,
            "failed_teams": failed_teams,
            "total_metrics_collected": total_metrics,
            "summary_by_tool": tool_summary,
            "checkpoint_created_at": datetime.utcnow().isoformat(),
        }

        self.resilience_service._save_checkpoint(job_id, checkpoint_data, 1)
        print(
            f"💾 Progress checkpoint created: {
                len(processed_teams)} teams processed")

    def get_recovery_recommendations(self, job_id: str) -> Dict[str, Any]:
        """
        Analyze failed job and provide recovery recommendations.
        """
        try:
            # Get job audit records
            job_audits = (
                BatchJobAudit.query.filter(
                    BatchJobAudit.job_metadata["job_id"].astext == job_id
                )
                .order_by(BatchJobAudit.start_time.desc())
                .all()
            )

            if not job_audits:
                return {"error": f"No audit records found for job {job_id}"}

            latest_audit = job_audits[0]

            # Analyze failure patterns
            recommendations = {
                "job_id": job_id,
                "job_status": latest_audit.status,
                "failure_analysis": {},
                "recovery_options": [],
                "immediate_actions": [],
                "prevention_measures": [],
            }

            # Analyze error patterns
            if latest_audit.error_message:
                error_msg = latest_audit.error_message.lower()

                if any(
                    keyword in error_msg
                    for keyword in ["network", "connection", "timeout"]
                ):
                    recommendations["failure_analysis"]["type"] = "network_failure"
                    recommendations["recovery_options"].append(
                        "Automatic retry with exponential backoff"
                    )
                    recommendations["immediate_actions"].append(
                        "Check network connectivity to external tools"
                    )

                elif any(
                    keyword in error_msg
                    for keyword in ["authentication", "unauthorized", "token"]
                ):
                    recommendations["failure_analysis"][
                        "type"
                    ] = "authentication_failure"
                    recommendations["recovery_options"].append(
                        "Update API tokens in configuration"
                    )
                    recommendations["immediate_actions"].append(
                        "Verify API token validity"
                    )

                elif any(
                    keyword in error_msg for keyword in ["rate limit", "quota", "429"]
                ):
                    recommendations["failure_analysis"]["type"] = "rate_limit_failure"
                    recommendations["recovery_options"].append(
                        "Retry with longer delays"
                    )
                    recommendations["immediate_actions"].append(
                        "Check API rate limits")

                else:
                    recommendations["failure_analysis"]["type"] = "unknown_failure"
                    recommendations["recovery_options"].append(
                        "Manual investigation required"
                    )

            # Check for partial success
            if latest_audit.job_metadata:
                metadata = latest_audit.job_metadata
                if metadata.get("teams_successful", 0) > 0:
                    recommendations["failure_analysis"]["partial_success"] = True
                    recommendations["recovery_options"].append(
                        "Resume from checkpoint to process failed teams only"
                    )

            # Add general recommendations
            recommendations["prevention_measures"].extend(
                [
                    "Implement health checks for external tool connectivity",
                    "Set up monitoring alerts for batch job failures",
                    "Consider reducing batch size to minimize impact of failures",
                    "Implement circuit breaker patterns for external API calls",
                ])

            return recommendations

        except Exception as e:
            return {
                "error": f"Error analyzing job {job_id}: {str(e)}",
                "timestamp": datetime.utcnow().isoformat(),
            }


# Global instance
enhanced_centralized_data_service = EnhancedCentralizedDataService()
