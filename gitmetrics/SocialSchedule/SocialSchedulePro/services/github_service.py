import json
import requests
import time
from datetime import datetime, timedelta, UTC
from urllib.parse import urlparse
from database_new import db
from flask import current_app
from models_new import Metric, Repository
from services.postgresql_metrics_service import postgresql_metrics_service
from requests.auth import HTTPBasicAuth
from sqlalchemy import and_, or_
from typing import Dict, List, Optional
import urllib3

# Disable SSL warning for enterprise GitHub
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class GitHubService:
    """Service for interacting with GitHub API and storing metrics"""
    
    def __init__(self, base_url: str, api_token: str):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.headers = {
            'Authorization': f'Bearer {api_token}',
            'Accept': 'application/vnd.github.v3+json'
        }
        print(f"🔍 Initialized GitHub service with token: {api_token[:10]}...")
    
    def _make_request(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        """Make a request to GitHub API with error handling"""
        try:
            url = f"{self.base_url}/{endpoint}"
            print(f"📡 Making GitHub API request to: {url}")
            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                verify=False  # Added for enterprise certificates
            )
            print(f"📡 Response status: {response.status_code}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"❌ GitHub API request failed: {e}")
            if isinstance(e, requests.exceptions.RequestException) and hasattr(e, 'response'):
                print(f"Response content: {e.response.content}")
            return None
    
    def get_repositories(self) -> List[Dict]:
        """Fetch repositories from GitHub API"""
        try:
            # Extract organization/user from URL
            url_parts = self.base_url.split('/')
            print(f"🔍 Parsing GitHub URL: {self.base_url}")
            print(f"🔍 URL parts: {url_parts}")
            
            if 'github.com' in self.base_url and 'github.ibm.com' not in self.base_url and len(url_parts) >= 4:
                # Public GitHub: https://github.com/username or https://github.com/org
                org_or_user = url_parts[-1]  # Get the username/org name
                if not org_or_user:
                    raise Exception("Invalid GitHub URL. Please provide complete URL like: https://github.com/YOUR_ORGANIZATION")
                
                print(f"🔍 Detected public GitHub for: {org_or_user}")
                
                # Try organization repos first, then fallback to user repos
                try:
                    url = f'https://api.github.com/orgs/{org_or_user}/repos'
                    print(f"🔍 Trying organization API: {url}")
                    response = requests.get(
                        url,
                        headers=self.headers,
                        params={'per_page': 100, 'sort': 'updated', 'direction': 'desc'},
                        verify=True
                    )
                    if response.status_code != 200:
                        url = f'https://api.github.com/users/{org_or_user}/repos'
                        print(f"🔍 Using user API: {url}")
                        response = requests.get(
                            url,
                            headers=self.headers,
                            params={'per_page': 100, 'sort': 'updated', 'direction': 'desc'},
                            verify=True
                        )
                except Exception as e:
                    print(f"❌ Error with org API, trying user API: {e}")
                    url = f'https://api.github.com/users/{org_or_user}/repos'
                    print(f"🔍 Using user API: {url}")
                    response = requests.get(
                        url,
                        headers=self.headers,
                        params={'per_page': 100, 'sort': 'updated', 'direction': 'desc'},
                        verify=True
                    )
            
            elif 'github.ibm.com' in self.base_url or 'github.enterprise' in self.base_url:
                # Enterprise GitHub: Use user/repos endpoint
                print("🔍 Detected Enterprise GitHub")
                url = f"{self.base_url}/user/repos"
                print(f"🔍 Using Enterprise API: {url}")
                response = requests.get(
                    url,
                    headers=self.headers,
                    params={'per_page': 100, 'sort': 'updated', 'direction': 'desc'},
                    verify=False
                )
            else:
                raise Exception("Invalid GitHub URL. Please provide a valid GitHub.com or Enterprise GitHub URL")
            
            print(f"📡 Response status: {response.status_code}")
            if response.status_code != 200:
                print(f"❌ GitHub API error: {response.status_code}")
                print(f"Response content: {response.content}")
                return []
            
            repos = response.json()
            if not repos:
                print("⚠️ No repositories found in initial response")
                return []
            
            print(f"✅ Found {len(repos)} repositories in initial response")
            all_repos = repos
            
            # Handle pagination
            while 'next' in response.links:
                next_url = response.links['next']['url']
                print(f"📡 Fetching next page: {next_url}")
                response = requests.get(
                    next_url,
                    headers=self.headers,
                    verify=False if 'github.ibm.com' in next_url or 'github.enterprise' in next_url else True
                )
                response.raise_for_status()
                repos = response.json()
                all_repos.extend(repos)
                print(f"✅ Added {len(repos)} more repositories from next page")
            
            # Format repository data
            formatted_repos = []
            for repo in all_repos:
                formatted_repos.append({
                    'name': repo['name'],
                    'url': repo['html_url'],
                    'owner': repo['owner']['login'],
                    'description': repo['description'],
                    'updated_at': repo['updated_at']
                })
            
            print(f"✅ Successfully formatted {len(formatted_repos)} repositories")
            return formatted_repos
            
        except Exception as e:
            print(f"❌ Error fetching repositories: {str(e)}")
            if isinstance(e, requests.exceptions.RequestException) and hasattr(e, 'response'):
                print(f"Response content: {e.response.content}")
            return []
    
    def get_pull_requests(self, owner: str, repo: str, state: str = 'all') -> List[Dict]:
        """Get pull requests for a repository"""
        try:
            endpoint = f'repos/{owner}/{repo}/pulls'
            params = {'state': state, 'per_page': 100}
            
            # Get initial page
            prs = self._make_request(endpoint, params)
            if not prs:
                return []
            
            all_prs = prs
            
            # Handle pagination
            while 'next' in response.links:
                response = requests.get(
                    response.links['next']['url'],
                    headers=self.headers,
                    verify=False  # Added for enterprise certificates
                )
                response.raise_for_status()
                prs = response.json()
                all_prs.extend(prs)
            
            return all_prs
            
        except Exception as e:
            print(f"❌ Error fetching pull requests: {e}")
            return []
    
    def get_commits(self, owner: str, repo: str) -> List[Dict]:
        """Get commits for a repository"""
        try:
            endpoint = f'repos/{owner}/{repo}/commits'
            params = {'per_page': 100}
            
            # Get initial page
            commits = self._make_request(endpoint, params)
            if not commits:
                return []
            
            all_commits = commits
            
            # Handle pagination
            while 'next' in response.links:
                response = requests.get(
                    response.links['next']['url'],
                    headers=self.headers,
                    verify=False  # Added for enterprise certificates
                )
                response.raise_for_status()
                commits = response.json()
                all_commits.extend(commits)
            
            return all_commits
            
        except Exception as e:
            print(f"❌ Error fetching commits: {e}")
            return []
    
    def get_contributors(self, owner: str, repo: str) -> List[Dict]:
        """Get contributors for a repository"""
        try:
            endpoint = f'repos/{owner}/{repo}/contributors'
            params = {'per_page': 100}
            
            # Get initial page
            contributors = self._make_request(endpoint, params)
            if not contributors:
                return []
            
            all_contributors = contributors
            
            # Handle pagination
            while 'next' in response.links:
                response = requests.get(
                    response.links['next']['url'],
                    headers=self.headers,
                    verify=False  # Added for enterprise certificates
                )
                response.raise_for_status()
                contributors = response.json()
                all_contributors.extend(contributors)
            
            return all_contributors
            
        except Exception as e:
            print(f"❌ Error fetching contributors: {e}")
            return []
    
    def get_languages(self, owner: str, repo: str) -> Dict:
        """Get language statistics for a repository"""
        try:
            endpoint = f'repos/{owner}/{repo}/languages'
            return self._make_request(endpoint) or {}
            
        except Exception as e:
            print(f"❌ Error fetching languages: {e}")
            return {}
    
    def get_code_frequency(self, owner: str, repo: str) -> List[List[int]]:
        """Get code frequency statistics"""
        try:
            endpoint = f'repos/{owner}/{repo}/stats/code_frequency'
            return self._make_request(endpoint) or []
            
        except Exception as e:
            print(f"❌ Error fetching code frequency: {e}")
            return []
    
    def store_pull_request_metrics(self, team_id: int, repo: Repository) -> bool:
        """Store pull request metrics for a repository"""
        try:
            prs = self.get_pull_requests(repo.owner, repo.name)
            if not prs:
                return False
            
            # Process pull request data
            pr_data = {
                'total_prs': len(prs),
                'pr_details': []
            }
            
            for pr in prs:
                pr_details = {
                    'number': pr['number'],
                    'title': pr['title'],
                    'state': pr['state'],
                    'created_at': pr['created_at'],
                    'updated_at': pr['updated_at'],
                    'closed_at': pr['closed_at'],
                    'merged_at': pr['merged_at'],
                    'author': pr['user']['login'] if pr['user'] else None,
                    'labels': [label['name'] for label in pr['labels']]
                }
                pr_data['pr_details'].append(pr_details)
            
            # Save metrics using Metric
            metric = Metric(
                team_id=team_id,
                source='github',
                metric_type='pull_requests',
                metric_name=f'{repo.name}_prs',
                value=json.dumps(pr_data),
                metadata=json.dumps({'repo': repo.name}),
                timestamp=datetime.now(UTC)
            )
            
            db.session.add(metric)
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error storing PR metrics: {e}")
            return False
    
    def store_commit_metrics(self, team_id: int, repo: Repository) -> bool:
        """Store commit metrics for a repository"""
        try:
            commits = self.get_commits(repo.owner, repo.name)
            if not commits:
                return False
            
            # Process commit data
            developer_commits = {}
            commit_dates = []
            
            for commit in commits:
                author = commit['author']['login'] if commit['author'] else 'unknown'
                developer_commits[author] = developer_commits.get(author, 0) + 1
                if commit['commit']['author'] and commit['commit']['author']['date']:
                    commit_dates.append(commit['commit']['author']['date'])
            
            commit_data = {
                'total_commits': len(commits),
                'developer_commits': developer_commits,
                'commit_dates': commit_dates
            }
            
            # Save metrics using Metric
            metric = Metric(
                team_id=team_id,
                source='github',
                metric_type='commits',
                metric_name=f'{repo.name}_commits',
                value=json.dumps(commit_data),
                metadata=json.dumps({'repo': repo.name}),
                timestamp=datetime.now(UTC)
            )
            
            db.session.add(metric)
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error storing commit metrics: {e}")
            return False
    
    def store_contributor_metrics(self, team_id: int, repo: Repository) -> bool:
        """Store contributor metrics for a repository"""
        try:
            contributors = self.get_contributors(repo.owner, repo.name)
            if not contributors:
                return False
            
            # Process contributor data
            contributor_data = {
                'total_contributors': len(contributors),
                'contributors': [
                    {
                        'username': c['login'],
                        'contributions': c['contributions']
                    }
                    for c in contributors
                ]
            }
            
            # Save metrics using Metric
            metric = Metric(
                team_id=team_id,
                source='github',
                metric_type='contributors',
                metric_name=f'{repo.name}_contributors',
                value=json.dumps(contributor_data),
                metadata=json.dumps({'repo': repo.name}),
                timestamp=datetime.now(UTC)
            )
            
            db.session.add(metric)
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error storing contributor metrics: {e}")
            return False
    
    def store_language_metrics(self, team_id: int, repo: Repository) -> bool:
        """Store language metrics for a repository"""
        try:
            languages = self.get_languages(repo.owner, repo.name)
            if not languages:
                return False
            
            # Save metrics using Metric
            metric = Metric(
                team_id=team_id,
                source='github',
                metric_type='languages',
                metric_name=f'{repo.name}_languages',
                value=json.dumps(languages),
                metadata=json.dumps({'repo': repo.name}),
                timestamp=datetime.now(UTC)
            )
            
            db.session.add(metric)
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error storing language metrics: {e}")
            return False
    
    def store_code_statistics(self, team_id: int, repo: Repository) -> bool:
        """Store code statistics for a repository"""
        try:
            code_freq = self.get_code_frequency(repo.owner, repo.name)
            
            # Get repository details for last update time
            repo_details = self._make_request(f'repos/{repo.owner}/{repo.name}')
            if not repo_details:
                return False
            
            code_stats = {
                'code_frequency': code_freq,
                'updated_at': repo_details['updated_at'],
                'size': repo_details['size'],
                'open_issues': repo_details['open_issues_count'],
                'forks': repo_details['forks_count'],
                'watchers': repo_details['watchers_count']
            }
            
            # Save metrics using Metric
            metric = Metric(
                team_id=team_id,
                source='github',
                metric_type='code_statistics',
                metric_name=f'{repo.name}_stats',
                value=json.dumps(code_stats),
                metadata=json.dumps({'repo': repo.name}),
                timestamp=datetime.now(UTC)
            )
            
            db.session.add(metric)
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error storing code statistics: {e}")
            return False
    
    def store_repository_metrics(self, team_id: int, repo: Repository) -> bool:
        """Store all metrics for a repository"""
        try:
            success = True
            success &= self.store_pull_request_metrics(team_id, repo)
            success &= self.store_commit_metrics(team_id, repo)
            success &= self.store_contributor_metrics(team_id, repo)
            success &= self.store_language_metrics(team_id, repo)
            success &= self.store_code_statistics(team_id, repo)
            return success
        except Exception as e:
            print(f"❌ Error storing repository metrics: {e}")
            return False
    
    def fetch_metrics(self, team_id: int, incremental: bool = True) -> Dict:
        """Fetch all metrics for a team's repositories"""
        try:
            print(f"🔄 Fetching GitHub metrics for team {team_id}")
            
            # Get selected repositories for the team
            repositories = Repository.query.filter_by(team_id=team_id, selected=True).all()
            if not repositories:
                print(f"⚠️ No repositories selected for team {team_id}")
                return {'success': True, 'message': 'No repositories selected'}
            
            success_count = 0
            failed_count = 0
            
            for repo in repositories:
                try:
                    print(f"📊 Processing repository: {repo.name}")
                    if self.store_repository_metrics(team_id, repo):
                        success_count += 1
                    else:
                        failed_count += 1
                except Exception as e:
                    print(f"❌ Error processing repository {repo.name}: {e}")
                    failed_count += 1
            
            message = f"Processed {success_count + failed_count} repositories. Success: {success_count}, Failed: {failed_count}"
            print(f"✅ {message}")
            
            return {
                'success': failed_count == 0,
                'message': message,
                'details': {
                    'total_repositories': len(repositories),
                    'success_count': success_count,
                    'failed_count': failed_count
                }
            }
            
        except Exception as e:
            error_message = f"Failed to fetch GitHub metrics: {str(e)}"
            print(f"❌ {error_message}")
            return {'success': False, 'error': error_message}
