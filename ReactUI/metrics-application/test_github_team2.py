import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def setup_app_context():
    try:
        from app import app
        return app
    except Exception as e:
        print(f"❌ Failed to import app: {e}")
        print("Creating minimal Flask context...")
        from flask import Flask
        app = Flask(__name__)
        from config import get_config
        config = get_config()
        app.config['SQLALCHEMY_DATABASE_URI'] = config['DATABASE_URL']
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        from database_new import db
        db.init_app(app)
        return app

def load_github_data_for_team2():
    from github_model import Team, Configuration
    from services.github_service import GitHubService

    # Find team2
    team2 = Team.query.filter_by(name='team2').first()
    if not team2:
        print("❌ team2 not found in the database.")
        return False

    # Find GitHub configuration for team2
    github_config = Configuration.query.filter_by(team_id=team2.id, tool_name='github').first()
    if not github_config:
        print("❌ No GitHub configuration found for team2.")
        return False

    print(f"✅ Found team2 (id={team2.id}) and GitHub config. Starting data load...")

    # Use the refactored GitHubService to fetch and store metrics in github* tables
    github_service = GitHubService(github_config.url, github_config.api_token)
    try:
        github_service.fetch_metrics(team2.id)
        print("✅ GitHub metrics loaded into github* tables for team2.")
        return True
    except Exception as e:
        print(f"❌ Error loading GitHub data for team2: {e}")
        print(traceback.format_exc())
        return False

if __name__ == "__main__":
    print("🧪 Loading GitHub data for team2 into github* tables...")
    app = setup_app_context()
    if not app:
        print("❌ Failed to set up Flask app context.")
        sys.exit(1)
    with app.app_context():
        success = load_github_data_for_team2()
        if success:
            print("🎉 Data load complete! Check your github* tables.")
        else:
            print("❌ Data load failed. See errors above.")