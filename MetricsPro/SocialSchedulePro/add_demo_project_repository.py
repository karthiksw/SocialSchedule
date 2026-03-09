#!/usr/bin/env python3
"""
Add demo-project repository to team1 so the dashboard can display the test data
"""

import sys
import os

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def add_demo_project_repository():
    """Add demo-project repository to team1"""
    
    print("🔧 ADDING DEMO-PROJECT REPOSITORY TO TEAM1")
    print("=" * 55)
    
    try:
        from app import app
        from database_new import db
        from models_new import Team, Repository
        
        with app.app_context():
            team1 = Team.query.get(1)
            
            if not team1:
                print("   ❌ Team1 not found!")
                return
            
            print(f"   Team: {team1.name} (ID: {team1.id})")
            
            # Check if demo-project repository already exists
            existing_repo = Repository.query.filter_by(
                team_id=1, 
                name='demo-project'
            ).first()
            
            if existing_repo:
                print(f"   📋 Repository 'demo-project' already exists")
                if not existing_repo.selected:
                    existing_repo.selected = True
                    db.session.commit()
                    print(f"   ✅ Set 'demo-project' as selected")
                else:
                    print(f"   ✅ 'demo-project' already selected")
            else:
                # Add demo-project repository
                new_repo = Repository(
                    team_id=1,
                    name='demo-project',
                    url='https://github.com/testorg/demo-project',
                    selected=True
                )
                
                db.session.add(new_repo)
                db.session.commit()
                print(f"   ✅ Added 'demo-project' repository as selected")
            
            # Show all repositories for team1
            repos = Repository.query.filter_by(team_id=1).all()
            print(f"\n   📁 All repositories for team1:")
            for repo in repos:
                status = "✅ selected" if repo.selected else "❌ not selected"
                print(f"     - {repo.name} ({status})")
            
            print(f"\n🎉 Success! Team1 now has access to demo-project data")
            print(f"   The dashboard should now show:")
            print(f"   - Total Commits: 245 (from demo-project)")
            print(f"   - Total PRs: 67 (from demo-project)")
            print(f"   - Total Lines of Code: 30,067 (from demo-project)")
            print(f"   - Technologies: 5 (Python, JavaScript, HTML, CSS, YAML)")
            print(f"   - Contributors: 4 (john.doe, jane.smith, mike.wilson, sarah.jones)")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    add_demo_project_repository() 