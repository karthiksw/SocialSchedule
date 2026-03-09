from flask import Flask
from models_new import Configuration, Team
from services.github_service import GitHubService
from database_new import db

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:postgres@localhost:5432/perfinsight'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

def test_github():
    with app.app_context():
        # Get GitHub configuration
        github_config = Configuration.query.filter_by(tool_name='github').first()
        if not github_config:
            print("❌ No GitHub configuration found")
            return
        
        print(f"🔍 Testing GitHub configuration:")
        print(f"Token: {github_config.api_token[:10]}...")
        
        # Test GitHub API
        try:
            service = GitHubService(github_config.api_token)
            repos = service.get_repositories()
            
            print(f"\n✅ Found {len(repos)} repositories:")
            for repo in repos[:5]:  # Show first 5 repos
                print(f"- {repo['name']} ({repo['url']})")
                
        except Exception as e:
            print(f"❌ Error: {str(e)}")

if __name__ == '__main__':
    test_github() 