"""
Centralized Data Service - Single Point for External API Calls

This service is the ONLY place in the application that fetches data from external tools.
All other parts of the application should read data from PostgreSQL database only.

Design Pattern: ETL (Extract, Transform, Load) with Parallel Processing
- Extract: Fetch data from GitHub, Jira, SonarCube APIs in parallel
- Transform: Process and normalize the data
- Load: Store in PostgreSQL using postgresql_metrics_service

Usage:
- Called ONLY by batch_scheduler.py for scheduled data collection
- Called ONLY by test/seed endpoints for development/testing
- Never called directly by routes, dashboard, or other APIs
"""

import json
import time
import traceback
import concurrent.futures
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from collections import defaultdict

from database_new import db
from github_model import Team, Configuration, BatchJobAudit
from services.github_service import GitHubService
from services.jira_service import JiraService  
from services.sonar_service import SonarService
from services.postgresql_metrics_service import postgresql_metrics_service
from services.rate_limiter import rate_limiter
from services.batch_retry_config import get_parallel_config

@dataclass
class ToolPerformanceMetrics:
    """Performance metrics for tool data collection"""
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    total_duration_seconds: float = 0.0
    avg_duration_seconds: float = 0.0
    timeout_count: int = 0
    error_counts: Dict[str, int] = None
    
    def __post_init__(self):
        self.error_counts = defaultdict(int)
    
    def record_success(self, duration_seconds: float):
        """Record a successful tool execution"""
        self.total_calls += 1
        self.successful_calls += 1
        self.total_duration_seconds += duration_seconds
        self.avg_duration_seconds = self.total_duration_seconds / self.total_calls
    
    def record_failure(self, duration_seconds: float, error_type: str):
        """Record a failed tool execution"""
        self.total_calls += 1
        self.failed_calls += 1
        self.total_duration_seconds += duration_seconds
        self.avg_duration_seconds = self.total_duration_seconds / self.total_calls
        self.error_counts[error_type] += 1
    
    def record_timeout(self):
        """Record a tool execution timeout"""
        self.timeout_count += 1
        self.failed_calls += 1
        self.total_calls += 1

class CentralizedDataService:
    """
    Single point for all external API data collection.
    
    This service ensures:
    1. Only one place makes external API calls
    2. Consistent error handling and rate limiting
    3. Centralized monitoring and logging
    4. Clean separation between data collection and data consumption
    5. Parallel processing for improved performance
    6. Performance metrics and monitoring
    """
    
    def __init__(self):
        self.github_service = None
        self.jira_service = None
        self.sonar_service = None
        self.parallel_config = get_parallel_config()
        self.performance_metrics = {
            'github': ToolPerformanceMetrics(),
            'jira': ToolPerformanceMetrics(),
            'sonar': ToolPerformanceMetrics()
        }
        self.app = None
        self._initialize_services()
    
    def init_app(self, app):
        """Initialize with Flask application"""
        self.app = app
        print("✅ CentralizedDataService initialized with Flask app")
        
    def _initialize_services(self):
        """Initialize service instances with default configuration"""
        # Initialize services as None - they will be properly configured when needed
        self.github_service = None
        self.jira_service = None
        self.sonar_service = None
    
    def get_performance_metrics(self) -> Dict[str, Dict]:
        """Get current performance metrics for all tools"""
        metrics = {}
        for tool_name, tool_metrics in self.performance_metrics.items():
            metrics[tool_name] = {
                'total_calls': tool_metrics.total_calls,
                'success_rate': (tool_metrics.successful_calls / tool_metrics.total_calls * 100) if tool_metrics.total_calls > 0 else 0,
                'avg_duration': tool_metrics.avg_duration_seconds,
                'timeout_count': tool_metrics.timeout_count,
                'error_distribution': dict(tool_metrics.error_counts)
            }
        return metrics
    
    # def _store_execution_metrics(self, team_id: int, tool_name: str, start_time: datetime, 
    #                            end_time: datetime, success: bool, metrics_count: int, error: Optional[str] = None):
    #     """Store execution metrics for analysis"""
    #     try:
    #         metric = MetricEnhanced(
    #             team_id=team_id,
    #             source=tool_name,
    #             metric_type='execution_metrics',
    #             metric_name='tool_execution',
    #             value={
    #                 'duration_seconds': (end_time - start_time).total_seconds(),
    #                 'success': success,
    #                 'metrics_collected': metrics_count,
    #                 'error': error,
    #                 'parallel_enabled': self.parallel_config['enabled'],
    #                 'max_workers': self.parallel_config['max_workers']
    #             },
    #             timestamp=end_time
    #         )
    #         db.session.add(metric)
    #         db.session.commit()
    #     except Exception as e:
    #         print(f"Failed to store execution metrics: {e}")
    
    def collect_all_team_data(self, full_historical_sync: bool = False) -> Dict[str, Any]:
        """
        Collect data from all external tools for all teams.
        
        Args:
            full_historical_sync: If True, performs comprehensive historical data collection
                                 If False, performs incremental/recent data collection
            
        Returns:
            Dict with collection results and statistics
        """
        collection_start = datetime.utcnow()
        results = {
            'start_time': collection_start,
            'teams_processed': 0,
            'teams_successful': 0,
            'total_metrics_collected': 0,
            'collection_mode': 'full_historical' if full_historical_sync else 'incremental',
            'errors': [],
            'summary_by_tool': {
                'github': {'teams': 0, 'metrics': 0, 'errors': 0},
                'jira': {'teams': 0, 'metrics': 0, 'errors': 0},
                'sonar': {'teams': 0, 'metrics': 0, 'errors': 0}
            }
        }
        
        print(f"🚀 Starting centralized data collection for all teams ({results['collection_mode']} mode)")
        
        try:
            teams = Team.query.all()
            total_teams = len(teams)
            
            print(f"📊 Found {total_teams} teams to process")
            
            for team in teams:
                try:
                    team_result = self.collect_team_data(team.id, full_historical_sync=full_historical_sync)
                    results['teams_processed'] += 1
                    
                    if team_result['success']:
                        results['teams_successful'] += 1
                        results['total_metrics_collected'] += team_result['metrics_collected']
                        
                        # Update tool-specific statistics
                        for tool, stats in team_result['tool_stats'].items():
                            if tool in results['summary_by_tool']:
                                results['summary_by_tool'][tool]['teams'] += 1
                                results['summary_by_tool'][tool]['metrics'] += stats.get('metrics', 0)
                    else:
                        results['errors'].extend(team_result['errors'])
                        
                except Exception as e:
                    error_msg = f"Team {team.id} ({team.name}): {str(e)}"
                    results['errors'].append(error_msg)
                    print(f"❌ {error_msg}")
            
            results['end_time'] = datetime.utcnow()
            results['duration_seconds'] = (results['end_time'] - collection_start).total_seconds()
            
            print(f"✅ Centralized data collection completed")
            print(f"📈 Results: {results['teams_successful']}/{results['teams_processed']} teams successful")
            print(f"📊 Total metrics collected: {results['total_metrics_collected']}")
            
            return results
            
        except Exception as e:
            results['end_time'] = datetime.utcnow()
            results['duration_seconds'] = (results['end_time'] - collection_start).total_seconds()
            results['critical_error'] = str(e)
            results['success'] = False
            
            print(f"💥 Critical error in centralized data collection: {e}")
            traceback.print_exc()
            
            return results
    
    def collect_team_data(self, team_id: int, full_historical_sync: bool = False) -> Dict[str, Any]:
        """
        Collect data from all configured tools for a specific team.
        Implements special handling for GitHub credential errors: if a credential error is detected for GitHub, stop further processing for GitHub for that team.
        """
        team_start = datetime.utcnow()
        result = {
            'team_id': team_id,
            'start_time': team_start,
            'success': False,
            'metrics_collected': 0,
            'collection_mode': 'full_historical' if full_historical_sync else 'incremental',
            'errors': [],
            'tool_stats': {
                'github': {'attempted': False, 'success': False, 'metrics': 0, 'error': None},
                'jira': {'attempted': False, 'success': False, 'metrics': 0, 'error': None},
                'sonar': {'attempted': False, 'success': False, 'metrics': 0, 'error': None}
            }
        }

        github_credential_error = False
        try:
            # Get team configurations
            configs = Configuration.query.filter_by(team_id=team_id).all()
            if not configs:
                result['errors'].append(f"No configurations found for team {team_id}")
                return result

            config_dict = {config.tool_name: config for config in configs}
            tools_attempted = 0
            tools_successful = 0

            # Store the current application context
            ctx = None
            if hasattr(self, 'app') and self.app:
                ctx = self.app.app_context()

            # Collect data from all configured tools in parallel
            if self.parallel_config['enabled']:
                print(f"🔄 Starting parallel data collection for team {team_id}")
                with concurrent.futures.ThreadPoolExecutor(max_workers=self.parallel_config['max_workers']) as executor:
                    future_to_tool = {}
                    for tool_name, config in config_dict.items():
                        if config.url and config.api_token:
                            if tool_name == 'github' and github_credential_error:
                                continue  # Skip GitHub if credential error detected
                            def collect_with_context(t_name=tool_name, t_config=config):
                                if ctx:
                                    with ctx:
                                        return self._collect_tool_data_safe(team_id, t_name, t_config, full_historical_sync)
                                return self._collect_tool_data_safe(team_id, t_name, t_config, full_historical_sync)
                            future = executor.submit(collect_with_context)
                            future_to_tool[future] = tool_name
                    completed_tools = set()
                    try:
                        for future in concurrent.futures.as_completed(future_to_tool, timeout=self.parallel_config['timeout_seconds']):
                            tool_name = future_to_tool[future]
                            completed_tools.add(tool_name)
                            tools_attempted += 1
                            try:
                                tool_result = future.result()
                                result['tool_stats'][tool_name] = tool_result
                                if tool_result['success']:
                                    tools_successful += 1
                                    result['metrics_collected'] += tool_result['metrics']
                                else:
                                    result['errors'].append(f"{tool_name}: {tool_result['error']}")
                                    # Check for GitHub credential error
                                    if tool_name == 'github' and self._is_github_credential_error(tool_result['error']):
                                        github_credential_error = True
                            except concurrent.futures.TimeoutError:
                                error_msg = f"{tool_name} collection timed out"
                                print(f"[ERROR] {error_msg}")
                                result['errors'].append(error_msg)
                                result['tool_stats'][tool_name]['error'] = error_msg
                            except Exception as e:
                                error_msg = f"Unexpected error collecting {tool_name} data: {str(e)}"
                                print(f"[ERROR] {error_msg}")
                                result['errors'].append(error_msg)
                                result['tool_stats'][tool_name]['error'] = error_msg
                    except concurrent.futures.TimeoutError as te:
                        # Log which tools did not finish
                        unfinished_tools = set(future_to_tool.values()) - completed_tools
                        error_msg = f"Timeout waiting for futures to complete. Unfinished tools: {', '.join(unfinished_tools)}"
                        print(f"[ERROR] {error_msg}")
                        result['errors'].append(error_msg)
                        for tool in unfinished_tools:
                            if tool in result['tool_stats']:
                                result['tool_stats'][tool]['error'] = 'Future did not complete (timeout)'
                            else:
                                result['tool_stats'][tool] = {'attempted': True, 'success': False, 'metrics': 0, 'error': 'Future did not complete (timeout)'}
                    except Exception as e:
                        error_msg = f"Unexpected error in futures completion: {str(e)}"
                        print(f"[ERROR] {error_msg}")
                        result['errors'].append(error_msg)
            else:
                # Sequential processing with proper context
                # To test sequential mode for debugging, set self.parallel_config['enabled'] to False
                print(f"🔄 Starting sequential data collection for team {team_id}")
                if ctx:
                    with ctx:
                        for tool_name, config in config_dict.items():
                            if not (config.url and config.api_token):
                                continue
                            if tool_name == 'github' and github_credential_error:
                                continue  # Skip GitHub if credential error detected
                            try:
                                tool_result = self._collect_tool_data(team_id, tool_name, config, full_historical_sync)
                                result['tool_stats'][tool_name] = tool_result
                                tools_attempted += 1
                                if tool_result['success']:
                                    tools_successful += 1
                                    result['metrics_collected'] += tool_result['metrics']
                                else:
                                    result['errors'].append(f"{tool_name}: {tool_result['error']}")
                                    # Check for GitHub credential error
                                    if tool_name == 'github' and self._is_github_credential_error(tool_result['error']):
                                        github_credential_error = True
                            except Exception as e:
                                error_msg = f"Unexpected error collecting {tool_name} data: {str(e)}"
                                result['errors'].append(error_msg)
                                result['tool_stats'][tool_name]['error'] = error_msg
            result['success'] = tools_successful > 0
            result['end_time'] = datetime.utcnow()
            result['duration_seconds'] = (result['end_time'] - team_start).total_seconds()
        except Exception as e:
            result['errors'].append(f"Unexpected error in team data collection: {str(e)}")
            result['end_time'] = datetime.utcnow()
            result['duration_seconds'] = (result['end_time'] - team_start).total_seconds()
        return result

    def _is_github_credential_error(self, error_msg: str) -> bool:
        """
        Detect if the error message indicates a GitHub credential error.
        """
        if not error_msg:
            return False
        error_msg_lower = error_msg.lower()
        credential_keywords = [
            'authentication failed',
            'unauthorized',
            'invalid token',
            'access forbidden',
            'token validation failed',
            '401',
            '403',
            '400',
            'invalid host',
            'invalid github organization url',
            'organization not found or no access'
        ]
        return any(keyword in error_msg_lower for keyword in credential_keywords)
    
    def _collect_tool_data_safe(self, team_id: int, tool_name: str, config: Configuration, full_historical_sync: bool) -> Dict[str, Any]:
        """Safe wrapper for tool data collection that ensures proper error handling in threads."""
        start_time = datetime.utcnow()
        
        # Check rate limits and circuit breaker
        if not rate_limiter.can_execute(tool_name):
            error_msg = f"Rate limit exceeded or circuit breaker open for {tool_name}"
            print(f"⚠️ {error_msg}")
            return {
                'attempted': True,
                'success': False,
                'metrics': 0,
                'error': error_msg,
                'exception_type': 'RateLimitExceeded'
            }
        
        try:
            result = self._collect_tool_data(team_id, tool_name, config, full_historical_sync)
            end_time = datetime.utcnow()
            duration = (end_time - start_time).total_seconds()
            
            # Record success in rate limiter
            if result['success']:
                rate_limiter.record_success(tool_name)
                self.performance_metrics[tool_name].record_success(duration)
            else:
                rate_limiter.record_failure(tool_name)
                self.performance_metrics[tool_name].record_failure(duration, result.get('exception_type', 'UnknownError'))
            
            # Store execution metrics
            # self._store_execution_metrics(
            #     team_id=team_id,
            #     tool_name=tool_name,
            #     start_time=start_time,
            #     end_time=end_time,
            #     success=result['success'],
            #     metrics_count=result.get('metrics', 0),
            #     error=result.get('error')
            # )
            
            return result
            
        except Exception as e:
            end_time = datetime.utcnow()
            duration = (end_time - start_time).total_seconds()
            
            # Record failure in rate limiter
            rate_limiter.record_failure(tool_name)
            
            # Record failure metrics
            self.performance_metrics[tool_name].record_failure(duration, type(e).__name__)
            
            # Store execution metrics
            # self._store_execution_metrics(
            #     team_id=team_id,
            #     tool_name=tool_name,
            #     start_time=start_time,
            #     end_time=end_time,
            #     success=False,
            #     metrics_count=0,
            #     error=str(e)
            # )
            
            return {
                'attempted': True,
                'success': False,
                'metrics': 0,
                'error': str(e),
                'exception_type': type(e).__name__
            }
    
    def _collect_tool_data(self, team_id: int, tool_name: str, config: Configuration, full_historical_sync: bool) -> Dict[str, Any]:
        """
        Collect data from a specific external tool.
        
        Args:
            team_id: Team ID
            tool_name: Tool name (github, jira, sonar)
            config: Tool configuration
            full_historical_sync: Whether to collect full historical data or incremental
            
        Returns:
            Dict with tool collection results
        """
        tool_start = datetime.utcnow()
        result = {
            'attempted': True,
            'success': False,
            'metrics': 0,
            'start_time': tool_start,
            'collection_mode': 'full_historical' if full_historical_sync else 'incremental',
            'error': None
        }
        
        try:
            print(f"🔄 Collecting {tool_name} data for team {team_id} ({result['collection_mode']} mode)")
            
            if tool_name == 'github':
                # Initialize or update GitHub service
                if not self.github_service:
                    self.github_service = GitHubService(config.url.rstrip("/"), config.api_token)
                else:
                    self.github_service.base_url = config.url.rstrip("/")
                    self.github_service.token = config.api_token
                
                service = self.github_service
                service.fetch_metrics(team_id)
                result['success'] = True
                result['metrics'] = self._count_recent_metrics(team_id, 'github')
                
            elif tool_name == 'jira':
                # Initialize or update Jira service
                service = JiraService(config.url.rstrip("/"), config.username, config.api_token)
                service.fetch_metrics(team_id)
                result['success'] = True
                result['metrics'] = self._count_recent_metrics(team_id, 'jira')
                
            elif tool_name == 'sonar':
                # Initialize or update SonarQube service
                if not self.sonar_service:
                    self.sonar_service = SonarService(config.url.rstrip("/"), config.project_key, config.api_token)
                else:
                    self.sonar_service.server_url = config.url.rstrip("/")
                    self.sonar_service.project_key = config.project_key
                    self.sonar_service.token = config.api_token
                
                service = self.sonar_service
                service.fetch_metrics(team_id)
                result['success'] = True
                result['metrics'] = self._count_recent_metrics(team_id, 'sonar')
            
            else:
                result['error'] = f"Unknown tool: {tool_name}"
                return result
            
            result['end_time'] = datetime.utcnow()
            result['duration_seconds'] = (result['end_time'] - tool_start).total_seconds()
            
            print(f"✅ {tool_name} collection completed for team {team_id}: {result['metrics']} metrics")
            
        except Exception as e:
            result['end_time'] = datetime.utcnow()
            result['duration_seconds'] = (result['end_time'] - tool_start).total_seconds()
            result['error'] = str(e)
            result['success'] = False
            
            print(f"❌ {tool_name} collection failed for team {team_id}: {e}")
        
        return result
    
    def _count_recent_metrics(self, team_id: int, source: str, hours: int = 1) -> int:
        """Count metrics collected in the last few hours for a team and source."""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours)
            recent_metrics = postgresql_metrics_service.get_team_metrics(
                team_id=team_id,
                source=source,
                days=1  # Last day to capture recent metrics
            )
            
            # Filter to only very recent metrics (last hour)
            recent_count = len([
                m for m in recent_metrics 
                if datetime.fromisoformat(m['timestamp'].replace('Z', '+00:00')).replace(tzinfo=None) >= cutoff_time
            ])
            
            return recent_count
        except Exception:
            return 0
    
    def create_test_data(self, team_id: int) -> Dict[str, Any]:
        """
        Create realistic test data for development and testing.
        
        This method populates the database with sample metrics without
        making any external API calls. Useful for:
        - Development when external APIs are not available
        - Testing the dashboard functionality
        - Demos and presentations
        
        Args:
            team_id: Team to create test data for
            
        Returns:
            Dict with test data creation results
        """
        print(f"🧪 Creating test data for team {team_id}")
        
        test_start = datetime.utcnow()
        result = {
            'team_id': team_id,
            'start_time': test_start,
            'success': False,
            'metrics_created': 0,
            'test_data_types': []
        }
        
        try:
            # Create realistic GitHub test metrics
            github_metrics = self._create_github_test_data(team_id)
            result['metrics_created'] += len(github_metrics)
            result['test_data_types'].append('github')
            
            # Create realistic Jira test metrics
            jira_metrics = self._create_jira_test_data(team_id)
            result['metrics_created'] += len(jira_metrics)
            result['test_data_types'].append('jira')
            
            # Create realistic SonarCube test metrics
            sonar_metrics = self._create_sonar_test_data(team_id)
            result['metrics_created'] += len(sonar_metrics)
            result['test_data_types'].append('sonar')
            
            result['success'] = True
            result['end_time'] = datetime.utcnow()
            result['duration_seconds'] = (result['end_time'] - test_start).total_seconds()
            
            print(f"✅ Test data created: {result['metrics_created']} metrics for team {team_id}")
            
        except Exception as e:
            result['error'] = str(e)
            result['success'] = False
            result['end_time'] = datetime.utcnow()
            result['duration_seconds'] = (result['end_time'] - test_start).total_seconds()
            
            print(f"❌ Failed to create test data for team {team_id}: {e}")
        
        return result
    
    def _create_github_test_data(self, team_id: int) -> List[str]:
        """Create realistic GitHub test metrics."""
        metrics_created = []
        
        # Simulate GitHub metrics for the last 30 days
        for days_ago in range(30):
            timestamp = datetime.utcnow() - timedelta(days=days_ago)
            
            # Commits metric
            postgresql_metrics_service.store_metric(
                team_id=team_id,
                source='github',
                metric_type='commits',
                metric_name='daily_commits',
                value={
                    'total_commits': 5 + (days_ago % 10),
                    'developer_commits': {
                        'john_doe': 2 + (days_ago % 5),
                        'jane_smith': 3 + (days_ago % 5)
                    }
                },
                metadata={'repository': 'test-repo', 'test_data': True},
                timestamp=timestamp
            )
            metrics_created.append(f'github_commits_{days_ago}')
            
            # Pull requests metric (every few days)
            if days_ago % 3 == 0:
                postgresql_metrics_service.store_metric(
                    team_id=team_id,
                    source='github',
                    metric_type='pull_requests',
                    metric_name='weekly_prs',
                    value={
                        'total_prs': 2 + (days_ago % 4),
                        'merged_prs': 1 + (days_ago % 3),
                        'open_prs': days_ago % 2
                    },
                    metadata={'repository': 'test-repo', 'test_data': True},
                    timestamp=timestamp
                )
                metrics_created.append(f'github_prs_{days_ago}')
        
        return metrics_created
    
    def _create_jira_test_data(self, team_id: int) -> List[str]:
        """Create realistic Jira test metrics."""
        metrics_created = []
        
        # Simulate Jira metrics
        for weeks_ago in range(8):  # 8 weeks of data
            timestamp = datetime.utcnow() - timedelta(weeks=weeks_ago)
            
            # Story points completed
            postgresql_metrics_service.store_metric(
                team_id=team_id,
                source='jira',
                metric_type='story_points',
                metric_name='weekly_story_points',
                value={
                    'total_points': 25 + (weeks_ago % 15),
                    'by_developer': {
                        'john_doe': 12 + (weeks_ago % 8),
                        'jane_smith': 13 + (weeks_ago % 7)
                    }
                },
                metadata={'sprint': f'SPRINT-{100 + weeks_ago}', 'test_data': True},
                timestamp=timestamp
            )
            metrics_created.append(f'jira_story_points_{weeks_ago}')
            
            # Issues by type
            postgresql_metrics_service.store_metric(
                team_id=team_id,
                source='jira',
                metric_type='issues',
                metric_name='weekly_issues',
                value={
                    'stories': 5 + (weeks_ago % 5),
                    'bugs': 2 + (weeks_ago % 3),
                    'tasks': 3 + (weeks_ago % 4)
                },
                metadata={'project': 'TEST', 'test_data': True},
                timestamp=timestamp
            )
            metrics_created.append(f'jira_issues_{weeks_ago}')
        
        return metrics_created
    
    def _create_sonar_test_data(self, team_id: int) -> List[str]:
        """Create realistic SonarCube test metrics."""
        metrics_created = []
        
        # Simulate SonarCube metrics
        for days_ago in range(0, 30, 7):  # Weekly data for 4 weeks
            timestamp = datetime.utcnow() - timedelta(days=days_ago)
            
            # Code quality metrics
            postgresql_metrics_service.store_metric(
                team_id=team_id,
                source='sonar',
                metric_type='quality',
                metric_name='code_quality_overview',
                value={
                    'code_smells': 45 - days_ago,
                    'coverage': 85.5 + (days_ago % 10),
                    'vulnerabilities': max(0, 5 - days_ago // 7),
                    'technical_debt': 120 - days_ago * 2
                },
                metadata={'project': 'test-project', 'test_data': True},
                timestamp=timestamp
            )
            metrics_created.append(f'sonar_quality_{days_ago}')
        
        return metrics_created

    def get_service_status(self) -> Dict[str, Any]:
        """Get comprehensive service status including rate limits and performance metrics"""
        return {
            'rate_limits': rate_limiter.get_status(),
            'performance_metrics': self.get_performance_metrics(),
            'parallel_config': self.parallel_config
        }

# Global instance for use throughout the application
centralized_data_service = CentralizedDataService() 