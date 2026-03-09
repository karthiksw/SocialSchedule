#!/usr/bin/env python3
"""
Test script to debug GitHub repository fetching
"""
import requests
from app import app
from github_model import Configuration, Team, Repository
from services.github_service import GitHubService
from database_new import create_app, db

def test_github_fetch():
    with app.app_context():
        # Get current GitHub config
        github_config = Configuration.query.filter_by(tool_name='github').first()
        if not github_config:
            print("❌ No GitHub configuration found")
            return
        
        print(f"🔍 Current GitHub Configuration:")
        print(f"   URL: {github_config.url}")
        print(f"   Token: {github_config.api_token[:20] if github_config.api_token else 'None'}...")
        print()
        
        # Test the GitHub service
        try:
            print(f"🔄 Testing GitHubService...")
            
            service = GitHubService(github_config.url, github_config.api_token)
            
            # Test get_repositories
            print(f"📡 Calling get_repositories()...")
            repos = service.get_repositories()
            
            print(f"✅ Successfully fetched {len(repos)} repositories:")
            for i, repo in enumerate(repos[:5]):
                print(f"   {i+1}. {repo['name']} - {repo['url']}")
            
            # Test the full fetch_metrics flow
            print(f"\n🔄 Testing fetch_metrics for team 1...")
            service.fetch_metrics(1)
            print(f"✅ fetch_metrics completed")
            
            # Check what's in the database
            repos_in_db = Repository.query.filter_by(team_id=1).all()
            print(f"\n📊 Repositories in database: {len(repos_in_db)}")
            for repo in repos_in_db:
                print(f"   - {repo.name} (Selected: {repo.selected})")
            
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    test_github_fetch() 