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
from models_new import Repository, Metric, db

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
        Metric.query.filter_by(team_id=team_id, source='github').delete()
        db.session.commit()
        
        total_lines = 0
        all_languages = {}
        all_commits = {}
        repo_count = 0
        
        for repo in repositories:
            try:
                owner, repo_name = self._parse_repo_url(repo.url)
                if not owner or not repo_name:
                    continue
                    
                base_api_url = self._get_api_url()
                
                print(f"Processing: {repo_name}")
                
                # Fetch languages (lines of code)
                languages = self._fetch_repo_languages(base_api_url, owner, repo_name)
                if languages:
                    for lang, lines in languages.items():
                        all_languages[lang] = all_languages.get(lang, 0) + lines
                        total_lines += lines
                
                # Fetch commits
                commits = self._fetch_repo_commits(base_api_url, owner, repo_name)
                if commits:
                    for dev, count in commits.items():
                        all_commits[dev] = all_commits.get(dev, 0) + count
                
                repo_count += 1
                
            except Exception as e:
                print(f"Error processing {repo.name}: {e}")
                continue
        
        # Store aggregated metrics
        self._store_metrics(team_id, {
            'total_lines_of_code': total_lines,
            'languages': all_languages,
            'commits_by_developer': all_commits,
            'repositories_processed': repo_count
        })
        
        print(f"Successfully processed {repo_count} repositories")
    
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
    
    def _store_metrics(self, team_id, data):
        """Store the aggregated metrics"""
        from models_new import Metric, db
        
        metrics = [
            Metric(team_id=team_id, source='github', metric_type='summary', 
                  metric_name='total_lines_of_code', value=str(data['total_lines_of_code'])),
            Metric(team_id=team_id, source='github', metric_type='summary',
                  metric_name='languages_breakdown', value=json.dumps(data['languages'])),
            Metric(team_id=team_id, source='github', metric_type='summary',
                  metric_name='developer_commits', value=json.dumps(data['commits_by_developer'])),
            Metric(team_id=team_id, source='github', metric_type='summary',
                  metric_name='repositories_count', value=str(data['repositories_processed']))
        ]
        
        for metric in metrics:
            db.session.add(metric)
        
        db.session.commit()