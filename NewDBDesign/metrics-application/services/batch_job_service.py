from datetime import datetime, timedelta
from typing import Dict, Any, List
from models_new import BatchJobConfig, Configuration
from models_github_metrics import (
    GitHubRepository, GitHubPullRequest, GitHubPRReview,
    GitHubCommit, GitHubFileChange, GitHubContributor
)
from database_new import db
import requests
import json

class GitHubBatchJobService:
    def __init__(self, team_id: int):
        self.team_id = team_id
        self.config = self._get_github_config()
        self.headers = self._get_headers()
        
    def _get_github_config(self) -> Configuration:
        """Get GitHub configuration for the team"""
        return Configuration.query.filter_by(
            team_id=self.team_id,
            tool_name='github'
        ).first()
    
    def _get_headers(self) -> Dict[str, str]:
        """Get GitHub API headers"""
        return {
            'Authorization': f"token {self.config.api_token}",
            'Accept': 'application/vnd.github.v3+json'
        }
    
    def _get_repository(self) -> GitHubRepository:
        """Get repository from batch job config"""
        batch_job = BatchJobConfig.query.filter_by(
            team_id=self.team_id,
            tool_name='github'
        ).first()
        
        if not batch_job or not batch_job.repository_id:
            raise ValueError("No repository configured for batch job")
            
        return GitHubRepository.query.get(batch_job.repository_id)
    
    def collect_metrics(self) -> Dict[str, Any]:
        """Collect all GitHub metrics for all repositories for the team (delta ingestion)"""
        try:
            repos = GitHubRepository.query.filter_by(team_id=self.team_id).all()
            for repo in repos:
                self._collect_pull_requests(repo)
                self._collect_commits(repo)
                self._collect_contributors(repo)  # Placeholder for similar delta logic
                self._update_repository_metadata(repo)
            db.session.commit()
            return {'status': 'success', 'message': 'Metrics collected successfully'}
        except Exception as e:
            db.session.rollback()
            return {'status': 'error', 'message': str(e)}
    
    def _collect_pull_requests(self, repo: GitHubRepository) -> None:
        """Collect pull request data with delta ingestion"""
        since = repo.last_fetched_at.isoformat() if repo.last_fetched_at else None
        prs_url = f"{self.config.url}/repos/{repo.full_name}/pulls"
        params = {'state': 'all'}
        if since:
            params['since'] = since
        response = requests.get(prs_url, headers=self.headers, params=params)
        prs_data = response.json()

        latest_pr_date = repo.last_fetched_at
        for pr_data in prs_data:
            pr_created_at = datetime.strptime(pr_data['created_at'], '%Y-%m-%dT%H:%M:%SZ')
            if not latest_pr_date or pr_created_at > latest_pr_date:
                latest_pr_date = pr_created_at
            pr = GitHubPullRequest.query.filter_by(
                repository_id=repo.id,
                pr_number=pr_data['number']
            ).first() or GitHubPullRequest(
                repository_id=repo.id,
                pr_number=pr_data['number']
            )
            pr.title = pr_data['title']
            pr.author = pr_data['user']['login']
            pr.state = pr_data['state']
            pr.created_at = pr_created_at
            pr.updated_at = datetime.strptime(pr_data['updated_at'], '%Y-%m-%dT%H:%M:%SZ')
            if pr_data['closed_at']:
                pr.closed_at = datetime.strptime(pr_data['closed_at'], '%Y-%m-%dT%H:%M:%SZ')
            if pr_data['merged_at']:
                pr.merged_at = datetime.strptime(pr_data['merged_at'], '%Y-%m-%dT%H:%M:%SZ')
            pr_details_url = f"{self.config.url}/repos/{repo.full_name}/pulls/{pr_data['number']}"
            pr_details = requests.get(pr_details_url, headers=self.headers).json()
            pr.additions = pr_details['additions']
            pr.deletions = pr_details['deletions']
            pr.changed_files = pr_details['changed_files']
            total_changes = pr.additions + pr.deletions
            if total_changes < 100:
                pr.size_category = 'small'
            elif total_changes < 500:
                pr.size_category = 'medium'
            else:
                pr.size_category = 'large'
            db.session.add(pr)
            db.session.flush()
            self._collect_pr_reviews(pr)
        # Update last_fetched_at if new PRs were found
        if latest_pr_date and (not repo.last_fetched_at or latest_pr_date > repo.last_fetched_at):
            repo.last_fetched_at = latest_pr_date
            db.session.add(repo)
    
    def _collect_pr_reviews(self, pr: GitHubPullRequest) -> None:
        """Collect PR review data"""
        reviews_url = f"{self.config.url}/repos/{pr.repository.full_name}/pulls/{pr.pr_number}/reviews"
        response = requests.get(reviews_url, headers=self.headers)
        reviews_data = response.json()
        
        pr.review_count = len(reviews_data)
        
        for review_data in reviews_data:
            review = GitHubPRReview.query.filter_by(
                pr_id=pr.id,
                reviewer=review_data['user']['login']
            ).first() or GitHubPRReview(
                pr_id=pr.id,
                reviewer=review_data['user']['login']
            )
            
            review.state = review_data['state']
            review.submitted_at = datetime.strptime(review_data['submitted_at'], '%Y-%m-%dT%H:%M:%SZ')
            review.body = review_data['body']
            
            db.session.add(review)
    
    def _collect_commits(self, repo: GitHubRepository) -> None:
        """Collect commit data with delta ingestion"""
        since = repo.last_fetched_at.isoformat() if repo.last_fetched_at else None
        commits_url = f"{self.config.url}/repos/{repo.full_name}/commits"
        params = {}
        if since:
            params['since'] = since
        response = requests.get(commits_url, headers=self.headers, params=params)
        commits_data = response.json()

        latest_commit_date = repo.last_fetched_at
        for commit_data in commits_data:
            commit_date = datetime.strptime(commit_data['commit']['author']['date'], '%Y-%m-%dT%H:%M:%SZ')
            if not latest_commit_date or commit_date > latest_commit_date:
                latest_commit_date = commit_date

            commit = GitHubCommit.query.filter_by(
                repository_id=repo.id,
                sha=commit_data['sha']
            ).first() or GitHubCommit(
                repository_id=repo.id,
                sha=commit_data['sha']
            )
            commit.author = commit_data['commit']['author']['name']
            commit.message = commit_data['commit']['message']
            commit.committed_at = commit_date
            # Get commit details
            commit_details_url = f"{self.config.url}/repos/{repo.full_name}/commits/{commit_data['sha']}"
            commit_details = requests.get(commit_details_url, headers=self.headers).json()
            commit.additions = commit_details['stats']['additions']
            commit.deletions = commit_details['stats']['deletions']
            commit.changed_files = len(commit_details['files'])
            db.session.add(commit)
            db.session.flush()
            self._collect_file_changes(commit, commit_details['files'])
        # Update last_fetched_at if new commits were found
        if latest_commit_date and (not repo.last_fetched_at or latest_commit_date > repo.last_fetched_at):
            repo.last_fetched_at = latest_commit_date
            db.session.add(repo)
    
    def _collect_file_changes(self, commit: GitHubCommit, files_data: List[Dict[str, Any]]) -> None:
        """Collect file change data"""
        for file_data in files_data:
            file_change = GitHubFileChange.query.filter_by(
                commit_id=commit.id,
                filename=file_data['filename']
            ).first() or GitHubFileChange(
                commit_id=commit.id,
                filename=file_data['filename']
            )
            
            file_change.status = file_data['status']
            file_change.additions = file_data['additions']
            file_change.deletions = file_data['deletions']
            file_change.changes = file_data['changes']
            
            # Try to determine language from filename
            if '.' in file_data['filename']:
                file_change.language = file_data['filename'].split('.')[-1]
            
            # Calculate complexity (simplified)
            file_change.complexity = (file_data['additions'] + file_data['deletions']) / 100
            
            db.session.add(file_change)
    
    def _collect_contributors(self, repo: GitHubRepository) -> None:
        """Collect contributor data"""
        contributors_url = f"{self.config.url}/repos/{repo.full_name}/contributors"
        response = requests.get(contributors_url, headers=self.headers)
        contributors_data = response.json()
        
        for contributor_data in contributors_data:
            contributor = GitHubContributor.query.filter_by(
                repository_id=repo.id,
                username=contributor_data['login']
            ).first() or GitHubContributor(
                repository_id=repo.id,
                username=contributor_data['login']
            )
            
            contributor.contributions = contributor_data['contributions']
            
            # Get contributor's PRs
            prs_url = f"{self.config.url}/repos/{repo.full_name}/pulls"
            prs_response = requests.get(prs_url, headers=self.headers)
            prs_data = prs_response.json()
            
            contributor.total_prs = sum(1 for pr in prs_data if pr['user']['login'] == contributor.username)
            
            # Get contributor's commits
            commits_url = f"{self.config.url}/repos/{repo.full_name}/commits"
            commits_response = requests.get(commits_url, headers=self.headers)
            commits_data = commits_response.json()
            
            contributor.total_commits = sum(1 for commit in commits_data 
                                         if commit['commit']['author']['name'] == contributor.username)
            
            # Calculate total changes
            contributor.total_additions = sum(pr['additions'] for pr in prs_data 
                                           if pr['user']['login'] == contributor.username)
            contributor.total_deletions = sum(pr['deletions'] for pr in prs_data 
                                           if pr['user']['login'] == contributor.username)
            
            # Update last contribution
            if commits_data:
                last_commit = next((c for c in commits_data 
                                  if c['commit']['author']['name'] == contributor.username), None)
                if last_commit:
                    contributor.last_contribution = datetime.strptime(
                        last_commit['commit']['author']['date'],
                        '%Y-%m-%dT%H:%M:%SZ'
                    )
            
            # Update active status
            contributor.is_active = (
                contributor.last_contribution and
                (datetime.utcnow() - contributor.last_contribution).days < 30
            )
            
            db.session.add(contributor)
    
    def _update_repository_metadata(self, repo: GitHubRepository) -> None:
        """Update repository metadata"""
        repo_url = f"{self.config.url}/repos/{repo.full_name}"
        response = requests.get(repo_url, headers=self.headers)
        repo_data = response.json()
        
        repo.language = repo_data['language']
        repo.size = repo_data['size']
        repo.stars_count = repo_data['stargazers_count']
        repo.forks_count = repo_data['forks_count']
        repo.default_branch = repo_data['default_branch']
        
        db.session.add(repo) 