#!/usr/bin/env python3
"""
Debug script to check repository selection state
"""
import os
import sys

# Add the project root to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from config import DevelopmentConfig
from github_model import db, Team, Repository

def create_app():
    app = Flask(__name__)
    app.config.from_object(DevelopmentConfig)
    db.init_app(app)
    return app

def debug_repository_selection():
    """Debug repository selection state"""
    app = create_app()
    
    with app.app_context():
        print("🔍 Debugging Repository Selection State")
        print("=" * 50)
        
        # Get all teams
        teams = Team.query.all()
        print(f"📋 Found {len(teams)} teams in database")
        
        for team in teams:
            print(f"\n🔍 Team: {team.name} (ID: {team.id})")
            
            # Get repositories for this team
            repositories = Repository.query.filter_by(team_id=team.id).all()
            print(f"   📦 Found {len(repositories)} repositories")
            
            if repositories:
                selected_count = 0
                for repo in repositories:
                    status = "✓" if repo.selected else "✗"
                    print(f"      {status} {repo.name} (ID: {repo.id}) - Selected: {repo.selected}")
                    if repo.selected:
                        selected_count += 1
                
                print(f"   📊 Summary: {selected_count}/{len(repositories)} repositories selected")
            else:
                print("   ⚠️ No repositories found for this team")
        
        print("\n" + "=" * 50)
        print("🔍 Debug completed")

if __name__ == "__main__":
    debug_repository_selection() 