from github_model import Repository, GitHubCommit, GitHubLanguage, db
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

# Import the new GitHub events service
try:
    from services.github_events_service import github_events_service, GitHubEvent
    GITHUB_EVENTS_AVAILABLE = True
except ImportError:
    GITHUB_EVENTS_AVAILABLE = False
    logger.warning("GitHub events service not available, using legacy methods")


class SimpleGitHubService:
    def __init__(self, base_url, api_token):
        self.base_url = base_url
        self.headers = {
            "Authorization": f"token {api_token}",
            "Accept": "application/vnd.github.v3+json",
        }

    def fetch_essential_metrics(self, team_id):
        """Fetch only essential metrics that the dashboard actually uses"""
        repositories = Repository.query.filter_by(
            team_id=team_id, selected=True).all()
        
        # Clear existing GitHub data for this team
        for repo in repositories:
            GitHubCommit.query.filter_by(repo_id=repo.id).delete()
            GitHubLanguage.query.filter_by(repo_id=repo.id).delete()
        
        # Clear events if available
        if GITHUB_EVENTS_AVAILABLE:
            github_events_service.clear_events_for_team(team_id, batch_id="manual")
        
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

                api_url = self._get_api_url()
                
                # Fetch commits
                commits = self._fetch_commits(api_url, owner, repo_name)
                if commits:
                    for dev, count in commits.items():
                        all_commits[dev] = all_commits.get(dev, 0) + count
                        # Store commit data
                        db.session.add(
                            GitHubCommit(
                                repo_id=repo.id,
                                sha=None,
                                author_name=dev,
                                author_email=None,
                                commit_date=datetime.utcnow(),
                                message=None,
                                additions=None,
                                deletions=None,
                                total_changes=count,
                                batch_id="manual",
                            )
                        )
                
                # Fetch languages
                languages = self._fetch_languages(api_url, owner, repo_name)
                if languages:
                    for lang, bytes_count in languages.items():
                        all_languages[lang] = all_languages.get(lang, 0) + bytes_count
                        total_lines += bytes_count
                        
                        # Store language data
                        db.session.add(
                            GitHubLanguage(
                                repo_id=repo.id,
                                language_name=lang,
                                bytes_of_code=bytes_count,
                                percentage=None,
                                batch_id="manual",
                            )
                        )
                
                # Store events if available
                if GITHUB_EVENTS_AVAILABLE:
                    self._store_repository_events(team_id, repo, owner, repo_name)
                
                repo_count += 1
                
            except Exception as e:
                logger.error(f"Error processing {repo.name}: {e}")
                continue
        
        db.session.commit()
        logger.info(f"Successfully processed {repo_count} repositories")
        
        return {
            'total_lines': total_lines,
            'languages': all_languages,
            'commits': all_commits,
            'repo_count': repo_count
        }

    def _store_repository_events(self, team_id, repo, owner, repo_name):
        """Store repository events in the events table."""
        try:
            api_url = self._get_api_url()
            batch_id = f"manual_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
            
            # Fetch and store commits
            commits_url = f"{api_url}/repos/{owner}/{repo_name}/commits"
            response = requests.get(commits_url, headers=self.headers, timeout=30)
            if response.status_code == 200:
                commits_data = response.json()
                for commit_data in commits_data[:50]:  # Limit to recent commits
                    github_events_service.store_commit_event(
                        team_id=team_id,
                        repo_id=repo.id,
                        commit_data=commit_data,
                        batch_id=batch_id
                    )
            
            # Fetch and store pull requests
            prs_url = f"{api_url}/repos/{owner}/{repo_name}/pulls?state=all"
            response = requests.get(prs_url, headers=self.headers, timeout=30)
            if response.status_code == 200:
                prs_data = response.json()
                for pr_data in prs_data[:20]:  # Limit to recent PRs
                    github_events_service.store_pull_request_event(
                        team_id=team_id,
                        repo_id=repo.id,
                        pr_data=pr_data,
                        batch_id=batch_id
                    )
                    
                    # Fetch and store reviews for this PR
                    reviews_url = f"{api_url}/repos/{owner}/{repo_name}/pulls/{pr_data['number']}/reviews"
                    reviews_response = requests.get(reviews_url, headers=self.headers, timeout=30)
                    if reviews_response.status_code == 200:
                        reviews_data = reviews_response.json()
                        for review_data in reviews_data:
                            github_events_service.store_review_event(
                                team_id=team_id,
                                repo_id=repo.id,
                                review_data=review_data,
                                pr_number=pr_data['number'],
                                batch_id=batch_id
                            )
            
            # Fetch and store languages
            languages_url = f"{api_url}/repos/{owner}/{repo_name}/languages"
            response = requests.get(languages_url, headers=self.headers, timeout=30)
            if response.status_code == 200:
                languages_data = response.json()
                for lang_name, bytes_count in languages_data.items():
                    github_events_service.store_language_event(
                        team_id=team_id,
                        repo_id=repo.id,
                        language_data={
                            'language_name': lang_name,
                            'bytes_of_code': bytes_count
                        },
                        batch_id=batch_id
                    )
            
            db.session.commit()
            logger.info(f"Stored events for repository {repo_name}")
            
        except Exception as e:
            logger.error(f"Error storing events for repository {repo.name}: {e}")
            db.session.rollback()

    def _parse_repo_url(self, url):
        """Extract owner and repo name from GitHub URL"""
        parts = url.rstrip("/").split("/")
        if len(parts) >= 2:
            return parts[-2], parts[-1]
        return None, None

    def _get_api_url(self):
        """Convert base URL to API URL"""
        if "github.ibm.com" in self.base_url:
            return "https://github.ibm.com/api/v3"
        return "https://api.github.com"

    def _fetch_commits(self, api_url, owner, repo_name):
        """Fetch commit statistics for a repository"""
        try:
            url = f"{api_url}/repos/{owner}/{repo_name}/commits"
            response = requests.get(url, headers=self.headers, timeout=30)
            
            if response.status_code == 200:
                commits = response.json()
                commit_counts = {}
                
                for commit in commits[:50]:  # Limit to recent commits
                    author = commit.get('commit', {}).get('author', {}).get('name', 'Unknown')
                    commit_counts[author] = commit_counts.get(author, 0) + 1
                
                return commit_counts
            else:
                logger.warning(f"Failed to fetch commits for {owner}/{repo_name}: {response.status_code}")
                return {}
                
        except Exception as e:
            logger.error(f"Error fetching commits for {owner}/{repo_name}: {e}")
            return {}

    def _fetch_languages(self, api_url, owner, repo_name):
        """Fetch language statistics for a repository"""
        try:
            url = f"{api_url}/repos/{owner}/{repo_name}/languages"
            response = requests.get(url, headers=self.headers, timeout=30)
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"Failed to fetch languages for {owner}/{repo_name}: {response.status_code}")
                return {}
                
        except Exception as e:
            logger.error(f"Error fetching languages for {owner}/{repo_name}: {e}")
            return {}

    def get_events_statistics(self, team_id):
        """Get statistics about stored events for a team."""
        if not GITHUB_EVENTS_AVAILABLE:
            return {"error": "GitHub events service not available"}
        
        try:
            return github_events_service.get_event_statistics(team_id)
        except Exception as e:
            logger.error(f"Error getting events statistics: {e}")
            return {"error": str(e)}

    def clear_team_events(self, team_id, batch_id=None):
        """Clear events for a team."""
        if not GITHUB_EVENTS_AVAILABLE:
            return {"error": "GitHub events service not available"}
        
        try:
            success = github_events_service.clear_events_for_team(team_id, batch_id)
            return {"success": success}
        except Exception as e:
            logger.error(f"Error clearing team events: {e}")
            return {"error": str(e)}
