#!/usr/bin/env python3
"""
Test script to verify the GitHub repository scanning fix
"""
import os
import sys

# Add the project root to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from config import DevelopmentConfig
from github_model import db, Team, Configuration, Repository
from services.github_service import GitHubService

def create_app():
    app = Flask(__name__)
    app.config.from_object(DevelopmentConfig)
    db.init_app(app)
    return app

def test_scan_fix():
    """Test the fixed GitHub repository scanning"""
    app = create_app()
    
    with app.app_context():
        print("🧪 Testing Fixed GitHub Repository Scanning")
        print("=" * 50)
        
        # Get the first team with GitHub configuration
        teams = Team.query.all()
        if not teams:
            print("❌ No teams found")
            return
        
        team = teams[0]
        print(f"🔍 Using team: {team.name} (ID: {team.id})")
        
        # Get GitHub configuration
        github_config = Configuration.query.filter_by(
            team_id=team.id, 
            tool_name='github'
        ).first()
        
        if not github_config:
            print("❌ No GitHub configuration found")
            return
        
        print(f"✅ Found GitHub configuration:")
        print(f"   URL: {github_config.url}")
        print(f"   Token: {github_config.api_token[:20] if github_config.api_token else 'None'}...")
        
        # Test repository scanning
        print(f"\n🔄 Testing repository scanning...")
        try:
            github_service = GitHubService(github_config.url, github_config.api_token)
            repos = github_service.get_repositories()
            
            print(f"📊 Found {len(repos)} repositories from GitHub API")
            
            if repos:
                print(f"📋 First 5 repositories:")
                for i, repo in enumerate(repos[:5]):
                    print(f"   {i+1}. {repo.get('name', 'Unknown')} - {repo.get('url', 'No URL')}")
                
                # Simulate the scan_repositories endpoint logic
                print(f"\n🔄 Simulating repository scan and save...")
                
                # Get existing repositories
                existing_repos = Repository.query.filter_by(team_id=team.id).all()
                existing_repo_names = {repo.name: repo for repo in existing_repos}
                
                print(f"📦 Found {len(existing_repos)} existing repositories in database")
                
                # Process new repositories
                new_repos_added = 0
                for repo in repos:
                    if repo["name"] in existing_repo_names:
                        # Update existing repository
                        existing_repo = existing_repo_names[repo["name"]]
                        existing_repo.url = repo["url"]
                        print(f"   🔄 Updated existing repo: {repo['name']}")
                    else:
                        # Add new repository
                        repository = Repository(
                            team_id=team.id,
                            name=repo["name"],
                            url=repo["url"],
                            selected=True,
                        )
                        db.session.add(repository)
                        new_repos_added += 1
                        print(f"   ➕ Added new repo: {repo['name']}")
                
                db.session.commit()
                print(f"✅ Successfully processed repositories. Added {new_repos_added} new repositories.")
                
                # Show final state
                final_repos = Repository.query.filter_by(team_id=team.id).all()
                selected_count = sum(1 for repo in final_repos if repo.selected)
                print(f"📊 Final state: {len(final_repos)} total repositories, {selected_count} selected")
                
            else:
                print("❌ No repositories found from GitHub API")
                
        except Exception as e:
            print(f"❌ Error during testing: {e}")
            import traceback
            traceback.print_exc()
        
        print("\n" + "=" * 50)
        print("🧪 Test completed")

if __name__ == "__main__":
    test_scan_fix() 