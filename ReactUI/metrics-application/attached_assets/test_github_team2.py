import os
import sys
# Add the project root to sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from config import DevelopmentConfig
from github_model import db, Team, Configuration
# Import ONLY your GitHubService that uses github_model.py, not models_new.py
from services.github_service import GitHubService

# Utility: Drop and recreate all github* tables to match SQLAlchemy models
from github_model import db, GitHubCommit, GitHubPullRequest, GitHubPullRequestReview, GitHubLanguage, GitHubTeamMemberActivity

def recreate_github_tables():
    print("Dropping all github* tables with CASCADE to ensure a clean slate...")
    from sqlalchemy import text
    # Drop all github_* tables with CASCADE
    with db.engine.connect() as conn:
        trans = conn.begin()
        try:
            # Find all github_* tables
            result = conn.execute(text("""
                SELECT tablename FROM pg_tables WHERE tablename LIKE 'github_%';
            """))
            tables = [row[0] for row in result]
            for table in tables:
                print(f"Dropping table: {table}")
                conn.execute(text(f'DROP TABLE IF EXISTS {table} CASCADE;'))
            trans.commit()
        except Exception as e:
            print(f"(Info) Error dropping github_* tables: {e}")
            trans.rollback()
    print("✅ All github* tables dropped.")
    # Now recreate main tables
    for table in [GitHubCommit.__table__, GitHubPullRequest.__table__, GitHubPullRequestReview.__table__, GitHubLanguage.__table__, GitHubTeamMemberActivity.__table__]:
        table.create(db.engine, checkfirst=True)
    print("✅ github* tables recreated.")

def create_app():
    app = Flask(__name__)
    app.config.from_object(DevelopmentConfig)
    db.init_app(app)
    return app

def main():
    print("🧪 Loading GitHub data for team2 into github* tables...")

    app = create_app()
    with app.app_context():
        team = Team.query.filter(Team.name.ilike('TestTeam2')).first()
        if not team:
            print("❌ team2 not found in the database.")
            return

        config = Configuration.query.filter_by(team_id=team.id, tool_name='github').first()
        if not config:
            print("❌ No GitHub configuration found for team2.")
            return

        print(f"✅ Found team2 (id={team.id}) and GitHub config.")

        service = GitHubService(config.url, config.api_token)
        try:
            service.fetch_metrics(team.id)
            print("✅ GitHub metrics loaded into github* tables for team2.")
        except Exception as e:
            print(f"❌ Error loading GitHub metrics: {e}")

    # Validation: Print row counts for each github* table
    from github_model import GitHubCommit, GitHubPullRequest, GitHubPullRequestReview, GitHubLanguage, GitHubTeamMemberActivity, db
    print("\n--- GitHub Table Row Counts ---")
    print(f"GitHubCommits: {db.session.query(GitHubCommit).count()}")
    print(f"GitHubPullRequests: {db.session.query(GitHubPullRequest).count()}")
    print(f"GitHubPullRequestReviews: {db.session.query(GitHubPullRequestReview).count()}")
    print(f"GitHubLanguages: {db.session.query(GitHubLanguage).count()}")
    print(f"GitHubTeamMemberActivity: {db.session.query(GitHubTeamMemberActivity).count()}")

if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        recreate_github_tables()
        main()