import requests
import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database imports
from models_new import Repository, MetricEnhanced, db

class SimpleGitHubService:
    def __init__(self, base_url, api_token):
        self.base_url = base_url
        self.headers = {
            'Authorization': f'token {api_token}',
            'Accept': 'application/vnd.github.v3+json'
        }
    
    def fetch_essential_metrics(self, team_id):
        """Fetch only essential metrics that the dashboard actually uses"""
        # Get selected repositories
        repositories = Repository.query.filter_by(team_id=team_id, selected=True).all()
        
        # Clear existing metrics
        MetricEnhanced.query.filter_by(team_id=team_id, source='github').delete()
        db.session.commit()
        
        total_lines = 0
        all_languages = {}
        all_commits = {}
        repo_count = 0
        
        for repository in repositories:
            try:
                logger.info(f"Processing repository: {repository.name}")
                
                # Extract owner and repo from name or URL
                if '/' in repository.name:
                    owner, repo_name = repository.name.split('/', 1)
                else:
                    owner = 'unknown'
                    repo_name = repository.name
                
                # Fetch languages (for lines of code approximation)
                languages = self._fetch_repository_languages(owner, repo_name)
                if languages:
                    repo_lines = sum(languages.values())
                    total_lines += repo_lines
                    
                    # Merge languages
                    for lang, lines in languages.items():
                        all_languages[lang] = all_languages.get(lang, 0) + lines
                
                # Fetch commits for developer contribution
                commits = self._fetch_repository_commits(owner, repo_name)
                for dev, count in commits.items():
                    all_commits[dev] = all_commits.get(dev, 0) + count
                
                repo_count += 1
                
            except Exception as e:
                logger.error(f"Error processing repository {repository.name}: {e}")
                continue
        
        # Store aggregated metrics
        data = {
            'total_lines_of_code': total_lines,
            'languages': all_languages,
            'commits_by_developer': all_commits,
            'repositories_processed': repo_count
        }
        
        self._store_metrics_enhanced(team_id, data)
        
        logger.info(f"Completed processing {repo_count} repositories")
        return data
    
    def _parse_repo_url(self, url):
        """Extract owner and repo name from GitHub URL"""
        parts = url.rstrip('/').split('/')
        if len(parts) >= 2:
            return parts[-2], parts[-1]
        return None, None
    
    def _get_api_url(self):
        """Convert base URL to API URL"""
        if 'github.ibm.com' in self.base_url:
            return 'https://github.ibm.com/api/v3'
        return 'https://api.github.com'
    
    def _fetch_repo_languages(self, api_url, owner, repo):
        """Fetch language breakdown for a repository"""
        try:
            url = f"{api_url}/repos/{owner}/{repo}/languages"
            response = requests.get(url, headers=self.headers, timeout=15)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"Failed to fetch languages for {repo}: {e}")
        return {}
    
    def _fetch_repo_commits(self, api_url, owner, repo):
        """Fetch commit counts by developer"""
        try:
            url = f"{api_url}/repos/{owner}/{repo}/commits"
            response = requests.get(url, headers=self.headers, timeout=15)
            if response.status_code == 200:
                commits = response.json()
                commit_counts = {}
                for commit in commits[:50]:  # Limit to recent 50 commits
                    author = commit.get('commit', {}).get('author', {}).get('name', 'Unknown')
                    commit_counts[author] = commit_counts.get(author, 0) + 1
                return commit_counts
        except Exception as e:
            print(f"Failed to fetch commits for {repo}: {e}")
        return {}
    
    def _store_metrics_enhanced(self, team_id, data):
        """Store the aggregated metrics in MetricEnhanced table"""
        try:
            # Store comprehensive summary metric
            summary_metric = MetricEnhanced(
                team_id=team_id,
                source='github',
                metric_type='summary',
                metric_name='aggregated_metrics',
                value={
                    'total_lines_of_code': data['total_lines_of_code'],
                    'languages_breakdown': data['languages'],
                    'developer_commits': data['commits_by_developer'],
                    'repositories_count': data['repositories_processed']
                },
                metric_metadata={
                    'collection_method': 'simple_api',
                    'api_version': 'v3',
                    'aggregation_type': 'all_selected_repositories'
                },
                timestamp=datetime.utcnow()
            )
            db.session.add(summary_metric)
            
            # Store individual metric types for granular access
            individual_metrics = [
                ('lines_of_code', 'total_lines_of_code', {'count': data['total_lines_of_code']}),
                ('languages', 'languages_breakdown', data['languages']),
                ('commits', 'developer_commits', data['commits_by_developer']),
                ('repositories', 'repositories_count', {'count': data['repositories_processed']})
            ]
            
            for metric_type, metric_name, value in individual_metrics:
                metric = MetricEnhanced(
                    team_id=team_id,
                    source='github',
                    metric_type=metric_type,
                    metric_name=metric_name,
                    value=value,
                    metric_metadata={
                        'collection_method': 'simple_api',
                        'api_version': 'v3'
                    },
                    timestamp=datetime.utcnow()
                )
                db.session.add(metric)
            
            db.session.commit()
            logger.info(f"✅ Stored enhanced GitHub metrics for team {team_id}")
            
        except Exception as e:
            logger.error(f"❌ Error storing enhanced metrics: {e}")
            db.session.rollback()