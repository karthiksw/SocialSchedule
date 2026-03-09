from services.github_service import GitHubService
from database_new import db
from github_model import Repository, GitHubCommit, GitHubPullRequest, GitHubPullRequestReview, Configuration
import os
from datetime import datetime, timedelta
from app import create_app

def fetch_github_metrics():
    # Get all repositories
    repositories = Repository.query.all()
    print(f"Found {len(repositories)} repositories")
    
    # Fetch metrics for each repository
    for repo in repositories:
        print(f"\nProcessing repository: {repo.name}")
        
        # Get GitHub configuration for the team
        github_config = Configuration.query.filter_by(
            team_id=repo.team_id,
            tool_name='github'
        ).first()
        
        if not github_config or not github_config.api_token:
            print(f"❌ No GitHub configuration found for team {repo.team_id}")
            continue
            
        # Initialize GitHub service with team's configuration
        github_service = GitHubService(
            base_url=github_config.url,
            api_token=github_config.api_token
        )
        
        # Extract owner and repo name from URL
        url_parts = repo.url.split('/')
        owner = url_parts[-2]
        repo_name = url_parts[-1].replace('.git', '')
        
        # Fetch commits
        try:
            commits_url = f"https://api.github.com/repos/{owner}/{repo_name}/commits"
            response = github_service._make_request(commits_url)
            if response and isinstance(response, list):
                for commit_data in response:
                    commit = commit_data.get('commit', {})
                    author = commit.get('author', {})
                    
                    # Calculate changes
                    stats = commit_data.get('stats', {})
                    additions = stats.get('additions', 0)
                    deletions = stats.get('deletions', 0)
                    total_changes = additions + deletions
                    
                    # Create commit record
                    commit_obj = GitHubCommit(
                        repo_id=repo.id,
                        sha=commit_data.get('sha'),
                        author_name=author.get('name'),
                        author_email=author.get('email'),
                        commit_date=author.get('date'),
                        message=commit.get('message'),
                        additions=additions,
                        deletions=deletions,
                        total_changes=total_changes,
                        batch_id='manual'
                    )
                    db.session.add(commit_obj)
                
                db.session.commit()
                print(f"✅ Successfully fetched commits for {repo.name}")
            else:
                print(f"❌ No commits found for {repo.name}")
        except Exception as e:
            print(f"❌ Error fetching commits for {repo.name}: {str(e)}")
            db.session.rollback()
        
        # Fetch pull requests and reviews
        try:
            github_service._fetch_pull_requests(repo.team_id, github_config.url, owner, repo_name)
            print(f"✅ Successfully fetched PRs and reviews for {repo.name}")
        except Exception as e:
            print(f"❌ Error fetching PRs and reviews for {repo.name}: {str(e)}")
            db.session.rollback()

if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        fetch_github_metrics() 