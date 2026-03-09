from app import app
from database_new import db
from github_model import Repository, GitHubCommit, GitHubPullRequest, GitHubLanguage
from services.postgresql_metrics_service import PostgreSQLMetricsService
from datetime import datetime, timedelta

def test_metrics():
    with app.app_context():
        # Check repositories
        selected_repos = Repository.query.filter_by(selected=True).all()
        print("\n=== Selected Repositories ===")
        print([f"{r.name} (id: {r.id}, team_id: {r.team_id})" for r in selected_repos])

        if selected_repos:
            repo_ids = [r.id for r in selected_repos]
            cutoff_date = datetime.utcnow() - timedelta(days=30)

            # Check commits
            print("\n=== Commits ===")
            commits = GitHubCommit.query.filter(
                GitHubCommit.repo_id.in_(repo_ids),
                GitHubCommit.commit_date >= cutoff_date
            ).all()
            print(f"Found {len(commits)} commits")
            for commit in commits[:5]:  # Show first 5 commits
                print(f"- {commit.sha[:8]} by {commit.author_name} on {commit.commit_date}")

            # Check pull requests
            print("\n=== Pull Requests ===")
            prs = GitHubPullRequest.query.filter(
                GitHubPullRequest.repo_id.in_(repo_ids),
                GitHubPullRequest.created_at >= cutoff_date
            ).all()
            print(f"Found {len(prs)} pull requests")
            for pr in prs[:5]:  # Show first 5 PRs
                print(f"- #{pr.pr_number} {pr.title} by {pr.author_name} ({pr.state})")

            # Check languages
            print("\n=== Languages ===")
            for repo in selected_repos:
                latest_language = GitHubLanguage.query.filter_by(repo_id=repo.id).order_by(GitHubLanguage.batch_id.desc()).first()
                if latest_language:
                    languages = GitHubLanguage.query.filter_by(
                        repo_id=repo.id,
                        batch_id=latest_language.batch_id
                    ).all()
                    print(f"\nRepository: {repo.name} (team_id: {repo.team_id})")
                    for lang in languages:
                        print(f"- {lang.language_name}: {lang.bytes_of_code} bytes")

            # Test metrics service
            print("\n=== Testing Metrics Service ===")
            service = PostgreSQLMetricsService()
            
            # Test for each unique team ID
            team_ids = set(r.team_id for r in selected_repos)
            for team_id in team_ids:
                print(f"\nTesting team_id {team_id}:")
                for days in [7, 30, 90]:
                    print(f"\n  Testing {days} days filter:")
                    metrics = service.get_team_metrics(
                        team_id=team_id,
                        source="github",
                        days=days,
                        use_event_dates=True
                    )
                    print(f"  Found {len(metrics)} metrics")
                    for metric in metrics:
                        print(f"  - {metric['metric_type']}: {metric['metric_name']}")
                        if isinstance(metric['value'], dict):
                            for key, value in metric['value'].items():
                                if not isinstance(value, (list, dict)):
                                    print(f"    {key}: {value}")

if __name__ == "__main__":
    test_metrics() 