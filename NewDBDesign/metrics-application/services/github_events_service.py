#!/usr/bin/env python3
"""
GitHub Events Service
Fetches and stores individual GitHub events (commits, PRs, etc.)
Shows real data from GitHub API instead of cumulative values
"""

import json
import requests
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse
from database_new import db
from models_github_events import (
    GitHubCommit, GitHubPullRequest, GitHubContributor, 
    GitHubRepository, GitHubLanguage, GitHubEvent
)

class GitHubEventsService:
    """
    Service to fetch and store individual GitHub events.
    Each event represents a real occurrence (commit, PR, etc.) from GitHub.
    """
    
    def __init__(self, base_url: str, api_token: str):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.headers = {
            'Authorization': f'Bearer {api_token}',
            'Accept': 'application/vnd.github.v3+json'
        }
        
        # Build API base URL
        if 'github.ibm.com' in base_url:
            self.api_base = base_url.replace('github.ibm.com', 'github.ibm.com/api/v3')
        else:
            self.api_base = base_url.replace('github.com', 'api.github.com')
    
    def collect_repository_events(self, team_id: int, repository_name: str, 
                                repository_url: str, days: int = 30) -> Dict[str, int]:
        """
        Collect all events for a repository within the specified days.
        Returns count of events collected by type.
        """
        print(f"🔄 Collecting GitHub events for {repository_name} (last {days} days)")
        
        results = {
            'commits': 0,
            'pull_requests': 0,
            'contributors': 0,
            'languages': 0,
            'errors': []
        }
        
        try:
            # Parse repository URL to get owner and repo
            owner, repo = self._parse_repository_url(repository_url)
            if not owner or not repo:
                results['errors'].append(f"Could not parse repository URL: {repository_url}")
                return results
            
            # Update repository metadata
            self._update_repository_metadata(team_id, repository_name, repository_url, owner, repo)
            
            # Collect individual commits
            commits_collected = self._collect_commits(team_id, repository_name, repository_url, owner, repo, days)
            results['commits'] = commits_collected
            
            # Collect individual pull requests  
            prs_collected = self._collect_pull_requests(team_id, repository_name, repository_url, owner, repo, days)
            results['pull_requests'] = prs_collected
            
            # Collect language statistics
            languages_collected = self._collect_languages(team_id, repository_name, owner, repo)
            results['languages'] = languages_collected
            
            # Update contributor activity
            contributors_updated = self._update_contributor_activity(team_id, repository_name, days)
            results['contributors'] = contributors_updated
            
            print(f"✅ Collection completed for {repository_name}:")
            print(f"   📝 Commits: {results['commits']}")
            print(f"   🔀 Pull Requests: {results['pull_requests']}")
            print(f"   💻 Languages: {results['languages']}")
            print(f"   👥 Contributors: {results['contributors']}")
            
            return results
            
        except Exception as e:
            error_msg = f"Error collecting events for {repository_name}: {str(e)}"
            print(f"❌ {error_msg}")
            results['errors'].append(error_msg)
            return results
    
    def _parse_repository_url(self, repo_url: str) -> tuple:
        """Parse repository URL to extract owner and repository name"""
        try:
            if repo_url.endswith('.git'):
                repo_url = repo_url[:-4]
            
            parts = repo_url.replace('https://', '').replace('http://', '').split('/')
            
            if len(parts) >= 3:
                owner = parts[-2]
                repo = parts[-1]
                return owner, repo
            
            return None, None
            
        except Exception as e:
            print(f"❌ Error parsing repository URL {repo_url}: {e}")
            return None, None
    
    def _collect_commits(self, team_id: int, repository_name: str, repository_url: str,
                        owner: str, repo: str, days: int) -> int:
        """
        Collect individual commits from GitHub API.
        Each commit is stored as a separate row.
        """
        try:
            url = f'{self.api_base}/repos/{owner}/{repo}/commits'
            
            # Get commits from the specified days
            since_date = (datetime.utcnow() - timedelta(days=days)).isoformat()
            params = {
                'since': since_date,
                'per_page': 100  # GitHub API limit
            }
            
            response = requests.get(url, headers=self.headers, params=params, timeout=30, verify=False)
            response.raise_for_status()
            
            commits = response.json()
            commits_stored = 0
            
            for commit_data in commits:
                try:
                    # Parse commit information
                    sha = commit_data.get('sha')
                    commit_info = commit_data.get('commit', {})
                    author_info = commit_info.get('author', {})
                    committer_info = commit_info.get('committer', {})
                    
                    # Parse commit date
                    commit_date_str = author_info.get('date')
                    if not commit_date_str:
                        continue
                        
                    commit_date = datetime.fromisoformat(commit_date_str.replace('Z', '+00:00'))
                    
                    # Check if commit already exists
                    existing = GitHubCommit.query.filter_by(commit_sha=sha).first()
                    if existing:
                        continue  # Skip duplicates
                    
                    # Get additional commit details (stats)
                    commit_stats = self._get_commit_stats(owner, repo, sha)
                    
                    # Create commit record
                    commit_record = GitHubCommit(
                        team_id=team_id,
                        repository_name=repository_name,
                        repository_url=repository_url,
                        commit_sha=sha,
                        commit_message=commit_info.get('message', ''),
                        author_name=author_info.get('name'),
                        author_email=author_info.get('email'),
                        committer_name=committer_info.get('name'),
                        committer_email=committer_info.get('email'),
                        commit_date=commit_date,
                        additions=commit_stats.get('additions', 0),
                        deletions=commit_stats.get('deletions', 0),
                        total_changes=commit_stats.get('total', 0),
                        files_changed=len(commit_stats.get('files', []))
                    )
                    
                    db.session.add(commit_record)
                    commits_stored += 1
                    
                except Exception as e:
                    print(f"⚠️ Error processing commit {commit_data.get('sha', 'unknown')}: {e}")
                    continue
            
            db.session.commit()
            print(f"📝 Stored {commits_stored} individual commits for {repository_name}")
            return commits_stored
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error collecting commits for {repository_name}: {e}")
            return 0
    
    def _get_commit_stats(self, owner: str, repo: str, sha: str) -> Dict:
        """Get detailed stats for a specific commit"""
        try:
            url = f'{self.api_base}/repos/{owner}/{repo}/commits/{sha}'
            response = requests.get(url, headers=self.headers, timeout=15, verify=False)
            
            if response.status_code == 200:
                commit_details = response.json()
                stats = commit_details.get('stats', {})
                files = commit_details.get('files', [])
                return {
                    'additions': stats.get('additions', 0),
                    'deletions': stats.get('deletions', 0), 
                    'total': stats.get('total', 0),
                    'files': files
                }
            
            return {}
            
        except Exception as e:
            print(f"⚠️ Could not get stats for commit {sha}: {e}")
            return {}
    
    def _collect_pull_requests(self, team_id: int, repository_name: str, repository_url: str,
                              owner: str, repo: str, days: int) -> int:
        """
        Collect individual pull requests from GitHub API.
        Each PR is stored as a separate row.
        """
        try:
            url = f'{self.api_base}/repos/{owner}/{repo}/pulls'
            prs_stored = 0
            
            # Get both open and closed PRs
            for state in ['open', 'closed']:
                params = {
                    'state': state,
                    'per_page': 50,
                    'sort': 'updated',
                    'direction': 'desc'
                }
                
                response = requests.get(url, headers=self.headers, params=params, timeout=30, verify=False)
                response.raise_for_status()
                
                prs = response.json()
                
                for pr_data in prs:
                    try:
                        pr_number = pr_data.get('number')
                        
                        # Parse dates
                        created_date = datetime.fromisoformat(pr_data.get('created_at').replace('Z', '+00:00'))
                        updated_date = datetime.fromisoformat(pr_data.get('updated_at').replace('Z', '+00:00')) if pr_data.get('updated_at') else None
                        closed_date = datetime.fromisoformat(pr_data.get('closed_at').replace('Z', '+00:00')) if pr_data.get('closed_at') else None
                        merged_date = datetime.fromisoformat(pr_data.get('merged_at').replace('Z', '+00:00')) if pr_data.get('merged_at') else None
                        
                        # Filter by date range
                        cutoff_date = datetime.utcnow() - timedelta(days=days)
                        if created_date.replace(tzinfo=None) < cutoff_date:
                            continue
                        
                        # Check if PR already exists
                        existing = GitHubPullRequest.query.filter_by(
                            repository_name=repository_name,
                            pr_number=pr_number
                        ).first()
                        
                        if existing:
                            # Update existing PR
                            existing.state = pr_data.get('state')
                            existing.updated_date = updated_date
                            existing.closed_date = closed_date
                            existing.merged_date = merged_date
                        else:
                            # Create new PR record
                            pr_record = GitHubPullRequest(
                                team_id=team_id,
                                repository_name=repository_name,
                                repository_url=repository_url,
                                pr_number=pr_number,
                                pr_title=pr_data.get('title', ''),
                                pr_body=pr_data.get('body', ''),
                                author_name=pr_data.get('user', {}).get('login'),
                                state=pr_data.get('state'),
                                created_date=created_date,
                                updated_date=updated_date,
                                closed_date=closed_date,
                                merged_date=merged_date,
                                additions=pr_data.get('additions', 0),
                                deletions=pr_data.get('deletions', 0),
                                changed_files=pr_data.get('changed_files', 0),
                                commits_count=pr_data.get('commits', 0),
                                review_comments=pr_data.get('review_comments', 0),
                                comments=pr_data.get('comments', 0)
                            )
                            
                            db.session.add(pr_record)
                            prs_stored += 1
                        
                    except Exception as e:
                        print(f"⚠️ Error processing PR {pr_data.get('number', 'unknown')}: {e}")
                        continue
            
            db.session.commit()
            print(f"🔀 Stored {prs_stored} individual pull requests for {repository_name}")
            return prs_stored
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error collecting pull requests for {repository_name}: {e}")
            return 0
    
    def _collect_languages(self, team_id: int, repository_name: str, owner: str, repo: str) -> int:
        """Collect current language statistics"""
        try:
            url = f'{self.api_base}/repos/{owner}/{repo}/languages'
            
            response = requests.get(url, headers=self.headers, timeout=15, verify=False)
            response.raise_for_status()
            
            languages = response.json()
            snapshot_date = datetime.utcnow()
            languages_stored = 0
            
            # Calculate total bytes
            total_bytes = sum(languages.values())
            
            for language, bytes_count in languages.items():
                percentage = (bytes_count / total_bytes * 100) if total_bytes > 0 else 0
                
                language_record = GitHubLanguage(
                    team_id=team_id,
                    repository_name=repository_name,
                    language_name=language,
                    bytes_count=bytes_count,
                    percentage=percentage,
                    snapshot_date=snapshot_date
                )
                
                db.session.add(language_record)
                languages_stored += 1
            
            db.session.commit()
            print(f"💻 Stored {languages_stored} language statistics for {repository_name}")
            return languages_stored
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error collecting languages for {repository_name}: {e}")
            return 0
    
    def _update_repository_metadata(self, team_id: int, repository_name: str, 
                                  repository_url: str, owner: str, repo: str):
        """Update repository metadata"""
        try:
            url = f'{self.api_base}/repos/{owner}/{repo}'
            
            response = requests.get(url, headers=self.headers, timeout=15, verify=False)
            response.raise_for_status()
            
            repo_data = response.json()
            
            # Check if repository record exists
            repo_record = GitHubRepository.query.filter_by(
                team_id=team_id,
                repository_name=repository_name
            ).first()
            
            if repo_record:
                # Update existing
                repo_record.description = repo_data.get('description', '')
                repo_record.primary_language = repo_data.get('language')
                repo_record.is_private = repo_data.get('private', False)
                repo_record.is_fork = repo_data.get('fork', False)
                repo_record.default_branch = repo_data.get('default_branch', 'main')
                repo_record.github_updated_at = datetime.fromisoformat(repo_data.get('updated_at').replace('Z', '+00:00')) if repo_data.get('updated_at') else None
                repo_record.github_pushed_at = datetime.fromisoformat(repo_data.get('pushed_at').replace('Z', '+00:00')) if repo_data.get('pushed_at') else None
                repo_record.stars_count = repo_data.get('stargazers_count', 0)
                repo_record.forks_count = repo_data.get('forks_count', 0)
                repo_record.open_issues_count = repo_data.get('open_issues_count', 0)
                repo_record.last_synced = datetime.utcnow()
            else:
                # Create new
                repo_record = GitHubRepository(
                    team_id=team_id,
                    repository_name=repository_name,
                    repository_url=repository_url,
                    full_name=repo_data.get('full_name'),
                    description=repo_data.get('description', ''),
                    primary_language=repo_data.get('language'),
                    is_private=repo_data.get('private', False),
                    is_fork=repo_data.get('fork', False),
                    default_branch=repo_data.get('default_branch', 'main'),
                    github_created_at=datetime.fromisoformat(repo_data.get('created_at').replace('Z', '+00:00')) if repo_data.get('created_at') else None,
                    github_updated_at=datetime.fromisoformat(repo_data.get('updated_at').replace('Z', '+00:00')) if repo_data.get('updated_at') else None,
                    github_pushed_at=datetime.fromisoformat(repo_data.get('pushed_at').replace('Z', '+00:00')) if repo_data.get('pushed_at') else None,
                    stars_count=repo_data.get('stargazers_count', 0),
                    forks_count=repo_data.get('forks_count', 0),
                    open_issues_count=repo_data.get('open_issues_count', 0)
                )
                
                db.session.add(repo_record)
            
            db.session.commit()
            
        except Exception as e:
            db.session.rollback()
            print(f"⚠️ Error updating repository metadata: {e}")
    
    def _update_contributor_activity(self, team_id: int, repository_name: str, days: int) -> int:
        """Calculate and store contributor activity from collected commits and PRs"""
        try:
            # Get activity period
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)
            
            # Query commits for this period
            commits = GitHubCommit.query.filter(
                GitHubCommit.team_id == team_id,
                GitHubCommit.repository_name == repository_name,
                GitHubCommit.commit_date.between(start_date, end_date)
            ).all()
            
            # Query PRs for this period
            prs = GitHubPullRequest.query.filter(
                GitHubPullRequest.team_id == team_id,
                GitHubPullRequest.repository_name == repository_name,
                GitHubPullRequest.created_date.between(start_date, end_date)
            ).all()
            
            # Calculate contributor activity
            contributor_stats = {}
            
            # Count commits per contributor
            for commit in commits:
                author = commit.author_name
                if author not in contributor_stats:
                    contributor_stats[author] = {
                        'commits_count': 0,
                        'prs_count': 0,
                        'lines_added': 0,
                        'lines_deleted': 0
                    }
                
                contributor_stats[author]['commits_count'] += 1
                contributor_stats[author]['lines_added'] += commit.additions
                contributor_stats[author]['lines_deleted'] += commit.deletions
            
            # Count PRs per contributor
            for pr in prs:
                author = pr.author_name
                if author not in contributor_stats:
                    contributor_stats[author] = {
                        'commits_count': 0,
                        'prs_count': 0,
                        'lines_added': 0,
                        'lines_deleted': 0
                    }
                
                contributor_stats[author]['prs_count'] += 1
                contributor_stats[author]['lines_added'] += pr.additions
                contributor_stats[author]['lines_deleted'] += pr.deletions
            
            # Store contributor activity records
            contributors_updated = 0
            for contributor, stats in contributor_stats.items():
                contributor_record = GitHubContributor(
                    team_id=team_id,
                    repository_name=repository_name,
                    contributor_name=contributor,
                    commits_count=stats['commits_count'],
                    prs_count=stats['prs_count'],
                    lines_added=stats['lines_added'],
                    lines_deleted=stats['lines_deleted'],
                    activity_start=start_date,
                    activity_end=end_date
                )
                
                db.session.add(contributor_record)
                contributors_updated += 1
            
            db.session.commit()
            print(f"👥 Updated activity for {contributors_updated} contributors")
            return contributors_updated
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error updating contributor activity: {e}")
            return 0

# Create global instance
github_events_service = None

def create_github_events_service(base_url: str, api_token: str) -> GitHubEventsService:
    """Factory function to create GitHub Events Service instance"""
    global github_events_service
    github_events_service = GitHubEventsService(base_url, api_token)
    return github_events_service 