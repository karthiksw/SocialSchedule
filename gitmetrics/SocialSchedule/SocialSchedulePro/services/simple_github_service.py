import requests
import os
import json
from datetime import datetime, timedelta, UTC
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import logging
from requests.auth import HTTPBasicAuth
from sqlalchemy import and_, or_

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database imports
from models_new import Repository, Metric, db

class SimpleGitHubService:
    """Simplified service for GitHub metrics collection"""
    
    def __init__(self, access_token: str):
        self.access_token = access_token
        self.base_url = 'https://api.github.com'
        self.headers = {
            'Accept': 'application/vnd.github.v3+json',
            'Authorization': f'token {access_token}'
        }
    
    def refresh_metrics(self, team_id: int, repositories: List[Repository]) -> bool:
        """Refresh GitHub metrics for a team's repositories"""
        try:
            # Clear existing metrics
            Metric.query.filter_by(team_id=team_id, source='github').delete()
            
            for repo in repositories:
                self._collect_repository_metrics(team_id, repo)
            
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error refreshing metrics: {e}")
            return False
    
    def _make_request(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        """Make a request to GitHub API with error handling"""
        try:
            url = f"{self.base_url}/{endpoint}"
            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                auth=HTTPBasicAuth('token', self.access_token)
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"❌ GitHub API request failed: {e}")
            return None
    
    def _collect_repository_metrics(self, team_id: int, repo: Repository) -> None:
        """Collect and store metrics for a single repository"""
        try:
            # Get repository details
            repo_details = self._make_request(f'repos/{repo.owner}/{repo.name}')
            if not repo_details:
                return
            
            # Get pull requests
            prs = self._make_request(f'repos/{repo.owner}/{repo.name}/pulls', {'state': 'all'})
            if prs:
                pr_data = {
                    'total_prs': len(prs),
                    'pr_details': [
                        {
                            'number': pr['number'],
                            'title': pr['title'],
                            'state': pr['state'],
                            'created_at': pr['created_at'],
                            'author': pr['user']['login'] if pr['user'] else None
                        }
                        for pr in prs
                    ]
                }
            
            # Get commits
            commits = self._make_request(f'repos/{repo.owner}/{repo.name}/commits')
            if commits:
                commit_data = {
                    'total_commits': len(commits),
                    'commit_dates': [
                        commit['commit']['author']['date']
                        for commit in commits
                        if commit['commit']['author'] and commit['commit']['author']['date']
                    ]
                }
            
            # Store the aggregated metrics using Metric
            metrics = [
                Metric(
                    team_id=team_id,
                    source='github',
                    metric_type='repository',
                    metric_name=f'{repo.name}_details',
                    value=json.dumps(repo_details),
                    metadata=json.dumps({'repo': repo.name}),
                    timestamp=datetime.now(UTC)
                ),
                Metric(
                    team_id=team_id,
                    source='github',
                    metric_type='pull_requests',
                    metric_name=f'{repo.name}_prs',
                    value=json.dumps(pr_data),
                    metadata=json.dumps({'repo': repo.name}),
                    timestamp=datetime.now(UTC)
                ),
                Metric(
                    team_id=team_id,
                    source='github',
                    metric_type='commits',
                    metric_name=f'{repo.name}_commits',
                    value=json.dumps(commit_data),
                    metadata=json.dumps({'repo': repo.name}),
                    timestamp=datetime.now(UTC)
                ),
                Metric(
                    team_id=team_id,
                    source='github',
                    metric_type='code_statistics',
                    metric_name=f'{repo.name}_stats',
                    value=json.dumps({
                        'updated_at': repo_details['updated_at'],
                        'size': repo_details['size'],
                        'open_issues': repo_details['open_issues_count'],
                        'forks': repo_details['forks_count'],
                        'watchers': repo_details['watchers_count']
                    }),
                    metadata=json.dumps({'repo': repo.name}),
                    timestamp=datetime.now(UTC)
                )
            ]
            
            db.session.add_all(metrics)
            
        except Exception as e:
            print(f"❌ Error collecting metrics for {repo.name}: {e}")
            # Continue with other repositories