from app import app
from database_new import db
from github_model import (
    Team, Repository, GitHubCommit, GitHubPullRequest, 
    GitHubPullRequestReview, Configuration, BatchJobAudit
)

def check_db_state():
    with app.app_context():
        # Check Teams
        teams = Team.query.all()
        print("\n=== Teams ===")
        for team in teams:
            print(f"Team {team.id}: {team.name}")
            
            # Check Configuration for each team
            configs = Configuration.query.filter_by(team_id=team.id).all()
            print(f"  Configurations: {len(configs)}")
            for config in configs:
                print(f"    - {config.tool_name}: {config.url}")
            
            # Check Repositories for each team
            repos = Repository.query.filter_by(team_id=team.id).all()
            print(f"  Repositories: {len(repos)}")
            for repo in repos:
                print(f"    - {repo.name}")
                
                # Check metrics for each repository
                commits = GitHubCommit.query.filter_by(repo_id=repo.id).count()
                prs = GitHubPullRequest.query.filter_by(repo_id=repo.id).count()
                reviews = GitHubPullRequestReview.query.join(GitHubPullRequest).filter(GitHubPullRequest.repo_id == repo.id).count()
                
                print(f"      * Commits: {commits}")
                print(f"      * PRs: {prs}")
                print(f"      * Reviews: {reviews}")
        
        # Check Recent Batch Jobs
        print("\n=== Recent Batch Jobs ===")
        recent_jobs = BatchJobAudit.query.order_by(BatchJobAudit.start_time.desc()).limit(5).all()
        for job in recent_jobs:
            print(f"Job {job.id}:")
            print(f"  Type: {job.job_type}")
            print(f"  Status: {job.status}")
            print(f"  Start Time: {job.start_time}")
            print(f"  End Time: {job.end_time}")
            print(f"  Records Processed: {job.records_processed}")
            if job.error_message:
                print(f"  Error: {job.error_message}")

if __name__ == "__main__":
    check_db_state() 