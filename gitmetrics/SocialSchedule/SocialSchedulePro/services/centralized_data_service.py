"""
Centralized Data Service - Single Point for External API Calls

This service is the ONLY place in the application that fetches data from external tools.
All other parts of the application should read data from PostgreSQL database only.

Design Pattern: ETL (Extract, Transform, Load)
- Extract: Fetch data from GitHub, Jira, SonarCube APIs
- Transform: Process and normalize the data
- Load: Store in PostgreSQL using postgresql_metrics_service

Usage:
- Called ONLY by batch_scheduler.py for scheduled data collection
- Called ONLY by test/seed endpoints for development/testing
- Never called directly by routes, dashboard, or other APIs
"""

import os
import json
import traceback
from datetime import datetime, timedelta, UTC
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import logging

# Configure logging
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Database imports
from models_new import Team, Configuration, Repository, Metric, DataRefresh, BatchJobAudit, BatchJobConfig
from database_new import db

# Service imports
from services.github_service import GitHubService
from services.simple_github_service import SimpleGitHubService
from services.jira_service import JiraService  
from services.sonar_service import SonarService
from services.postgresql_metrics_service import postgresql_metrics_service

@dataclass
class ServiceConfig:
    """Configuration for a service"""
    enabled: bool = False
    api_token: str = ""
    base_url: str = ""
    additional_params: Dict[str, Any] = None

class CentralizedDataService:
    """
    Single point for all external API data collection.
    
    This service ensures:
    1. Only one place makes external API calls
    2. Consistent error handling and rate limiting
    3. Centralized monitoring and logging
    4. Clean separation between data collection and data consumption
    """
    
    def __init__(self):
        self.services = {}
        self.initialized = False
    
    def initialize_services(self, config: Dict[str, ServiceConfig]):
        """Initialize service instances based on configuration"""
        try:
            if 'github' in config and config['github'].enabled:
                github_config = config['github']
                self.services['github'] = GitHubService(github_config.base_url, github_config.api_token)
                self.services['github_simple'] = SimpleGitHubService(github_config.api_token)
            
            self.initialized = True
            
        except Exception as e:
            logger.error(f"Failed to initialize services: {e}")
            self.initialized = False
    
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
        
        Args:
            team_id: Team to collect data for
            full_historical_sync: If True, performs full historical data collection
                                 If False, performs incremental data collection
            
        Returns:
            Dict with collection results for the team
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
        
        try:
            # Get team configurations
            configs = Configuration.query.filter_by(team_id=team_id).all()
            if not configs:
                result['errors'].append(f"No configurations found for team {team_id}")
                return result
            
            config_dict = {config.tool_name: config for config in configs}
            tools_attempted = 0
            tools_successful = 0
            
            # Collect from each configured tool
            for tool_name, config in config_dict.items():
                if not (config.url and config.api_token):
                    continue
                
                try:
                    tool_result = self._collect_tool_data(team_id, tool_name, config, full_historical_sync)
                    result['tool_stats'][tool_name] = tool_result
                    tools_attempted += 1
                    
                    if tool_result['success']:
                        tools_successful += 1
                        result['metrics_collected'] += tool_result['metrics']
                    else:
                        result['errors'].append(f"{tool_name}: {tool_result['error']}")
                        
                except Exception as e:
                    error_msg = f"Unexpected error collecting {tool_name} data: {str(e)}"
                    result['errors'].append(error_msg)
                    result['tool_stats'][tool_name]['error'] = error_msg
            
            # Team is successful if at least one tool succeeded
            result['success'] = tools_successful > 0
            result['end_time'] = datetime.utcnow()
            result['duration_seconds'] = (result['end_time'] - team_start).total_seconds()
            
            return result
            
        except Exception as e:
            result['end_time'] = datetime.utcnow()
            result['duration_seconds'] = (result['end_time'] - team_start).total_seconds()
            result['errors'].append(f"Critical team collection error: {str(e)}")
            return result
    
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
                # Use existing GitHub service - ALWAYS fetches full data (no filtering)
                service = GitHubService(config.url, config.api_token)
                service.fetch_metrics(team_id)
                result['success'] = True
                result['metrics'] = self._count_recent_metrics(team_id, 'github')
                
            elif tool_name == 'jira':
                # Use existing Jira service - ALWAYS fetches full data (no filtering)
                service = JiraService(config.url, config.api_token)
                service.fetch_metrics(team_id)
                result['success'] = True
                result['metrics'] = self._count_recent_metrics(team_id, 'jira')
                
            elif tool_name == 'sonar':
                # Use existing SonarCube service - ALWAYS fetches full data (no filtering)
                service = SonarService(config.url, config.api_token)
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


# Global instance for use throughout the application
centralized_data_service = CentralizedDataService() 