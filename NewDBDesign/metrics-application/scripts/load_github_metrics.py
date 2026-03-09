import os
import sys

# Add the parent directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timedelta
import requests
from database_new import db, create_app
from models_new import Configuration, Team
from models_github_metrics import (
    GitHubOrganization, GitHubRepository, GitHubPullRequest,
    GitHubPRReview, GitHubCommit, GitHubFileChange,
    GitHubContributor, GitHubMetricsSnapshot
)

class GitHubDataLoader:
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
    
    def _get_headers(self) -> dict:
        """Get GitHub API headers"""
        return {
            'Authorization': f"token {self.config.api_token}",
            'Accept': 'application/vnd.github.v3+json'
        }
    
    def load_data(self, days: int = 30) -> dict:
        """Load GitHub data for the specified time period"""
        try:
            print(f"Loading GitHub data for team {self.team_id}...")
            
            # Create organization
            org = self._create_organization()
            print(f"Created organization: {org.name}")
            
            # Create repository
            repo = self._create_repository(org)
            print(f"Created repository: {repo.name}")
            
            # Load pull requests
            self._load_pull_requests(repo, days)
            print("Loaded pull requests")
            
            # Load commits
            self._load_commits(repo, days)
            print("Loaded commits")
            
            # Load contributors
            self._load_contributors(repo)
            print("Loaded contributors")
            
            # Create initial snapshot
            self._create_snapshot(repo)
            print("Created initial snapshot")
            
            db.session.commit()
            return {'status': 'success', 'message': 'Data loaded successfully'}
            
        except Exception as e:
            db.session.rollback()
            print(f"Data loading failed: {str(e)}")
            return {'status': 'error', 'message': str(e)}
    
    def _create_organization(self) -> GitHubOrganization:
        """Create or get GitHub organization"""
        org = GitHubOrganization.query.filter_by(
            team_id=self.team_id,
            name=self.config.organization or 'Default Organization'
        ).first()
        
        if not org:
            org = GitHubOrganization(
                team_id=self.team_id,
                name=self.config.organization or 'Default Organization',
                url=self.config.url
            )
            db.session.add(org)
            db.session.flush()
        
        return org
    
    def _create_repository(self, org: GitHubOrganization) -> GitHubRepository:
        """Create or get GitHub repository"""
        repo = GitHubRepository.query.filter_by(
            organization_id=org.id,
            name=self.config.repository or 'Default Repository'
        ).first()
        
        if not repo:
            repo = GitHubRepository(
                name=self.config.repository or 'Default Repository',
                full_name=f"{org.name}/{self.config.repository or 'Default Repository'}",
                url=self.config.url,
                organization_id=org.id
            )
            db.session.add(repo)
            db.session.flush()
        
        return repo
    
    def _load_pull_requests(self, repo: GitHubRepository, days: int) -> None:
        """Load pull request data"""
        # Get PRs from GitHub API
        prs_url = f"{self.config.url}/repos/{repo.full_name}/pulls"
        response = requests.get(prs_url, headers=self.headers)
        prs_data = response.json()
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        for pr_data in prs_data:
            created_at = datetime.strptime(pr_data['created_at'], '%Y-%m-%dT%H:%M:%SZ')
            if created_at < cutoff_date:
                continue
            
            # Create or update PR
            pr = GitHubPullRequest.query.filter_by(
                repository_id=repo.id,
                pr_number=pr_data['number']
            ).first() or GitHubPullRequest(
                repository_id=repo.id,
                pr_number=pr_data['number']
            )
            
            # Update PR data
            pr.title = pr_data['title']
            pr.author = pr_data['user']['login']
            pr.state = pr_data['state']
            pr.created_at = created_at
            pr.updated_at = datetime.strptime(pr_data['updated_at'], '%Y-%m-%dT%H:%M:%SZ')
            
            if pr_data['closed_at']:
                pr.closed_at = datetime.strptime(pr_data['closed_at'], '%Y-%m-%dT%H:%M:%SZ')
            if pr_data['merged_at']:
                pr.merged_at = datetime.strptime(pr_data['merged_at'], '%Y-%m-%dT%H:%M:%SZ')
            
            # Get PR details
            pr_details_url = f"{self.config.url}/repos/{repo.full_name}/pulls/{pr_data['number']}"
            pr_details = requests.get(pr_details_url, headers=self.headers).json()
            
            pr.additions = pr_details['additions']
            pr.deletions = pr_details['deletions']
            pr.changed_files = pr_details['changed_files']
            
            # Calculate PR size category
            total_changes = pr.additions + pr.deletions
            if total_changes < 100:
                pr.size_category = 'small'
            elif total_changes < 500:
                pr.size_category = 'medium'
            else:
                pr.size_category = 'large'
            
            db.session.add(pr)
            db.session.flush()
            
            # Load PR reviews
            self._load_pr_reviews(pr)
    
    def _load_pr_reviews(self, pr: GitHubPullRequest) -> None:
        """Load PR review data"""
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
    
    def _load_commits(self, repo: GitHubRepository, days: int) -> None:
        """Load commit data"""
        commits_url = f"{self.config.url}/repos/{repo.full_name}/commits"
        response = requests.get(commits_url, headers=self.headers)
        commits_data = response.json()
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        for commit_data in commits_data:
            committed_at = datetime.strptime(
                commit_data['commit']['author']['date'],
                '%Y-%m-%dT%H:%M:%SZ'
            )
            if committed_at < cutoff_date:
                continue
            
            # Create or update commit
            commit = GitHubCommit.query.filter_by(
                repository_id=repo.id,
                sha=commit_data['sha']
            ).first() or GitHubCommit(
                repository_id=repo.id,
                sha=commit_data['sha']
            )
            
            commit.author = commit_data['commit']['author']['name']
            commit.message = commit_data['commit']['message']
            commit.committed_at = committed_at
            
            # Get commit details
            commit_details_url = f"{self.config.url}/repos/{repo.full_name}/commits/{commit_data['sha']}"
            commit_details = requests.get(commit_details_url, headers=self.headers).json()
            
            commit.additions = commit_details['stats']['additions']
            commit.deletions = commit_details['stats']['deletions']
            commit.changed_files = len(commit_details['files'])
            
            db.session.add(commit)
            db.session.flush()
            
            # Load file changes
            self._load_file_changes(commit, commit_details['files'])
    
    def _load_file_changes(self, commit: GitHubCommit, files_data: list) -> None:
        """Load file change data"""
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
    
    def _load_contributors(self, repo: GitHubRepository) -> None:
        """Load contributor data"""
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
    
    def _create_snapshot(self, repo: GitHubRepository) -> None:
        """Create initial metrics snapshot"""
        snapshot = GitHubMetricsSnapshot(
            repository_id=repo.id,
            snapshot_date=datetime.utcnow(),
            total_prs=GitHubPullRequest.query.filter_by(repository_id=repo.id).count(),
            approved_prs=GitHubPullRequest.query.filter_by(
                repository_id=repo.id,
                state='merged'
            ).count(),
            rejected_prs=GitHubPullRequest.query.filter_by(
                repository_id=repo.id,
                state='closed'
            ).count(),
            developer_prs=len(set(pr.author for pr in GitHubPullRequest.query.filter_by(
                repository_id=repo.id
            ).all())),
            total_commits=GitHubCommit.query.filter_by(repository_id=repo.id).count(),
            developer_commits=len(set(commit.author for commit in GitHubCommit.query.filter_by(
                repository_id=repo.id
            ).all())),
            total_contributors=GitHubContributor.query.filter_by(repository_id=repo.id).count(),
            active_contributors=GitHubContributor.query.filter_by(
                repository_id=repo.id,
                is_active=True
            ).count()
        )
        
        db.session.add(snapshot)

def main():
    """Main function to load GitHub data for all teams"""
    app = create_app()
    
    with app.app_context():
        try:
            # Get all teams with GitHub configuration
            teams = Team.query.join(Configuration).filter(
                Configuration.tool_name == 'github'
            ).all()
            
            if not teams:
                print("No teams found with GitHub configuration")
                return
            
            for team in teams:
                print(f"\nProcessing team {team.id}: {team.name}")
                loader = GitHubDataLoader(team.id)
                result = loader.load_data(days=30)  # Load last 30 days of data
                
                if result['status'] == 'success':
                    print(f"Successfully loaded data for team {team.id}")
                else:
                    print(f"Failed to load data for team {team.id}: {result['message']}")
            
        except Exception as e:
            print(f"Script failed: {str(e)}")
            raise

if __name__ == '__main__':
    main() 