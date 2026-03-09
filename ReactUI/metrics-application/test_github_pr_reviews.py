import os
import sys
from datetime import datetime
from app import create_app
from github_model import Configuration, Repository, GitHubPullRequest, GitHubPullRequestReview, db
from services.github_service import GitHubService


def test_github_pr_reviews():
    app = create_app()
    with app.app_context():
        # Get GitHub configuration for the first team
        github_config = Configuration.query.filter_by(tool_name="github").first()
        if not github_config:
            print("❌ No GitHub configuration found.")
            return
        print(f"🔍 Found GitHub configuration for team {github_config.team_id}")
        print(f"🔍 Using GitHub URL: {github_config.url}")

        # Get selected repositories for this team
        repos = Repository.query.filter_by(team_id=github_config.team_id, selected=True).all()
        if not repos:
            print("❌ No selected repositories found.")
            return
        print(f"🔍 Found {len(repos)} selected repositories\n")

        # Determine correct API base URL
        if "github.com" in github_config.url and "github.ibm.com" not in github_config.url:
            # Public GitHub
            base_api_url = "https://api.github.com"
        else:
            # Enterprise GitHub (github.ibm.com, github.enterprise.com, etc.)
            url_parts = github_config.url.split("/")
            base_domain = f"{url_parts[0]}//{url_parts[2]}"  # https://github.ibm.com
            base_api_url = f"{base_domain}/api/v3"
        
        print(f"🔍 Using API base URL: {base_api_url}")

        github_service = GitHubService(github_config.url, github_config.api_token)
        total_prs = 0
        total_reviews = 0
        for repo in repos:
            # Extract owner from the GitHub config URL
            owner = github_config.url.split("/")[-1]  # PML-Development
            repo_name = repo.name
            print(f"\n📦 Testing PR and review collection for repository: {repo_name}")
            print(f"🔍 Repository details - Owner: {owner}, Name: {repo_name}")
            # Clear existing PRs and reviews for this repo (manual batch)
            pr_objs = GitHubPullRequest.query.filter_by(repo_id=repo.id, batch_id="manual").all()
            pr_ids = [pr.id for pr in pr_objs]
            GitHubPullRequestReview.query.filter(GitHubPullRequestReview.pr_id.in_(pr_ids), GitHubPullRequestReview.batch_id=="manual").delete(synchronize_session=False)
            GitHubPullRequest.query.filter_by(repo_id=repo.id, batch_id="manual").delete(synchronize_session=False)
            db.session.commit()
            print("✅ Cleared existing PRs and reviews")
            # Fetch PRs and reviews using the correct API base URL
            github_service._fetch_pull_requests(repo.team_id, base_api_url, owner, repo_name)
            pr_count = GitHubPullRequest.query.filter_by(repo_id=repo.id, batch_id="manual").count()
            review_count = (
                db.session.query(GitHubPullRequestReview)
                .join(GitHubPullRequest, GitHubPullRequestReview.pr_id == GitHubPullRequest.id)
                .filter(GitHubPullRequest.repo_id == repo.id, GitHubPullRequestReview.batch_id == "manual")
                .count()
            )
            print(f"✅ Successfully stored {pr_count} PRs and {review_count} reviews for {repo_name}")
            total_prs += pr_count
            total_reviews += review_count
        print(f"\n✨ Test completed: {total_prs} PRs and {total_reviews} reviews stored across {len(repos)} repositories.")
        print("🧹 Cleaning up services...")
        from services.batch_scheduler import batch_scheduler
        try:
            batch_scheduler.shutdown()
        except AttributeError:
            # If shutdown method doesn't exist, just stop the scheduler
            batch_scheduler.scheduler.shutdown()
        print("✅ Services cleaned up successfully\n")

if __name__ == "__main__":
    test_github_pr_reviews() 