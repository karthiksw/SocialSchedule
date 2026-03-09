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

# Database imports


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
        # Clear existing GitHub commit and language data for this team
        for repo in repositories:
            GitHubCommit.query.filter_by(repo_id=repo.id).delete()
            GitHubLanguage.query.filter_by(repo_id=repo.id).delete()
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
                languages = self._fetch_repo_languages(
                    base_api_url, owner, repo_name)
                if languages:
                    for lang, lines in languages.items():
                        all_languages[lang] = all_languages.get(
                            lang, 0) + lines
                        total_lines += lines
                        db.session.add(
                            GitHubLanguage(
                                repo_id=repo.id,
                                language_name=lang,
                                bytes_of_code=lines,
                                percentage=None,
                                batch_id="manual",
                            )
                        )
                # Fetch commits
                commits = self._fetch_repo_commits(
                    base_api_url, owner, repo_name)
                if commits:
                    for dev, count in commits.items():
                        all_commits[dev] = all_commits.get(dev, 0) + count
                        # For demonstration, only store commit count per author
                        # (not individual commit rows)
                        db.session.add(
                            GitHubCommit(
                                repo_id=repo.id,
                                sha=None,
                                author_name=dev,
                                author_email=None,
                                commit_date=None,
                                message=None,
                                additions=None,
                                deletions=None,
                                total_changes=count,
                                batch_id="manual",
                            )
                        )
                repo_count += 1
            except Exception as e:
                print(f"Error processing {repo.name}: {e}")
                continue
        db.session.commit()
        print(f"Successfully processed {repo_count} repositories")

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
                    author = (
                        commit.get("commit", {})
                        .get("author", {})
                        .get("name", "Unknown")
                    )
                    commit_counts[author] = commit_counts.get(author, 0) + 1
                return commit_counts
        except Exception as e:
            print(f"Failed to fetch commits for {repo}: {e}")
        return {}
