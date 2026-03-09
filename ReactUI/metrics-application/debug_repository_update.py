#!/usr/bin/env python3
"""
Debug script to understand repository update process
"""
import os
import sys
import json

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

def debug_repository_update():
    """Debug repository update process"""
    app = create_app()
    
    with app.app_context():
        print("🔍 Debugging Repository Update Process")
        print("=" * 50)
        
        # Simulate the update process for the first team
        teams = Team.query.all()
        if not teams:
            print("❌ No teams found")
            return
        
        selected_team_id = teams[0].id
        print(f"🔍 Using team: {teams[0].name} (ID: {selected_team_id})")
        
        # Get all repositories for this team
        repositories = Repository.query.filter_by(team_id=selected_team_id).all()
        print(f"📦 Found {len(repositories)} repositories")
        
        if not repositories:
            print("❌ No repositories found for this team")
            return
        
        # Show current state
        print(f"\n📋 Current repository states:")
        for repo in repositories:
            status = "✓" if repo.selected else "✗"
            print(f"   {status} {repo.name} (ID: {repo.id}) - Selected: {repo.selected}")
        
        # Simulate different selection scenarios
        scenarios = [
            {"name": "Select all", "selected_ids": [repo.id for repo in repositories]},
            {"name": "Select none", "selected_ids": []},
            {"name": "Select first 3", "selected_ids": [repo.id for repo in repositories[:3]]},
            {"name": "Select last 3", "selected_ids": [repo.id for repo in repositories[-3:]]},
        ]
        
        for scenario in scenarios:
            print(f"\n🔄 Testing scenario: {scenario['name']}")
            print(f"   Selected IDs: {scenario['selected_ids']}")
            
            # Simulate the update logic
            updated_count = 0
            for repo in repositories:
                was_selected = repo.selected
                repo.selected = repo.id in scenario['selected_ids']
                if was_selected != repo.selected:
                    updated_count += 1
                    print(f"      🔄 {repo.name}: {was_selected} → {repo.selected}")
            
            print(f"   📊 Updated count: {updated_count}")
            
            # Show final state
            selected_count = sum(1 for repo in repositories if repo.selected)
            print(f"   📋 Final state: {selected_count}/{len(repositories)} selected")
        
        print("\n" + "=" * 50)
        print("🔍 Debug completed")

if __name__ == "__main__":
    debug_repository_update() 