#!/usr/bin/env python3
"""
Debug dashboard data filtering issues
"""

import sys
import os
from datetime import datetime, timedelta

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def debug_dashboard_data():
    """Debug why dashboard shows no data"""
    
    print("🔍 DEBUGGING DASHBOARD DATA FILTERING")
    print("=" * 60)
    
    try:
        from database_new import create_app
        from models_new import Team, Repository, MetricEnhanced, Configuration
        from services.postgresql_metrics_service import postgresql_metrics_service
        
        app = create_app()
        
        with app.app_context():
            print("\n1. 📊 CHECKING TEAMS")
            print("-" * 30)
            teams = Team.query.all()
            print(f"Total teams: {len(teams)}")
            for team in teams:
                print(f"   - Team {team.id}: {team.name}")
            
            if not teams:
                print("❌ NO TEAMS FOUND! Create a team first.")
                return
            
            # Check each team
            for team in teams:
                print(f"\n2. 🔍 ANALYZING TEAM {team.id}: {team.name}")
                print("-" * 40)
                
                # Check repositories
                repositories = Repository.query.filter_by(team_id=team.id).all()
                selected_repos = [r for r in repositories if r.selected]
                
                print(f"📁 Repositories:")
                print(f"   Total repositories: {len(repositories)}")
                print(f"   Selected repositories: {len(selected_repos)}")
                
                if repositories:
                    for repo in repositories:
                        status = "✅ SELECTED" if repo.selected else "❌ NOT SELECTED"
                        print(f"      - {repo.name} ({status})")
                else:
                    print("   ❌ NO REPOSITORIES FOUND!")
                    print("   🔧 Solution: Go to /repositories and scan for repositories")
                    continue
                
                if not selected_repos:
                    print("   ❌ NO REPOSITORIES SELECTED!")
                    print("   🔧 Solution: Go to /repositories and select some repositories")
                    continue
                
                # Check raw metrics (no filtering)
                print(f"\n📊 RAW METRICS (no filtering):")
                all_metrics = MetricEnhanced.query.filter_by(team_id=team.id).all()
                print(f"   Total metrics in database: {len(all_metrics)}")
                
                # Group by source
                metrics_by_source = {}
                for metric in all_metrics:
                    source = metric.source
                    if source not in metrics_by_source:
                        metrics_by_source[source] = []
                    metrics_by_source[source].append(metric)
                
                for source, metrics in metrics_by_source.items():
                    print(f"      {source}: {len(metrics)} metrics")
                    if metrics:
                        latest = max(metrics, key=lambda m: m.timestamp)
                        print(f"         Latest: {latest.timestamp}")
                
                if not all_metrics:
                    print("   ❌ NO METRICS FOUND IN DATABASE!")
                    print("   🔧 Solution: Run data collection first")
                    
                    # Check configurations
                    print(f"\n🔧 CHECKING CONFIGURATIONS:")
                    github_config = Configuration.query.filter_by(team_id=team.id, tool_name='github').first()
                    if github_config:
                        print(f"   GitHub URL: {github_config.url}")
                        print(f"   GitHub Token: {'✅ Present' if github_config.api_token else '❌ Missing'}")
                    else:
                        print("   ❌ No GitHub configuration found")
                    continue
                
                # Test different day filters
                print(f"\n📅 TESTING DAY FILTERS:")
                for days in [7, 30, 90, 365]:
                    filtered_metrics = postgresql_metrics_service.get_team_metrics(
                        team_id=team.id,
                        source='github',
                        days=days
                    )
                    print(f"   Last {days} days: {len(filtered_metrics)} GitHub metrics")
                
                # Test repository filtering
                print(f"\n📁 TESTING REPOSITORY FILTERING:")
                selected_repo_names = [repo.name for repo in selected_repos]
                print(f"   Selected repo names: {selected_repo_names}")
                
                # Get metrics and check repository names in metadata
                github_metrics = postgresql_metrics_service.get_team_metrics(
                    team_id=team.id,
                    source='github',
                    days=365  # Get all data
                )
                
                repo_names_in_data = set()
                for metric in github_metrics:
                    metadata = metric.get('metadata', {})
                    repo_name = metadata.get('repository', '')
                    if repo_name:
                        repo_names_in_data.add(repo_name)
                
                print(f"   Repository names in data: {list(repo_names_in_data)}")
                
                # Check for mismatch
                if selected_repo_names and repo_names_in_data:
                    matching_repos = set(selected_repo_names) & repo_names_in_data
                    print(f"   Matching repositories: {list(matching_repos)}")
                    
                    if not matching_repos:
                        print("   ❌ REPOSITORY NAME MISMATCH!")
                        print("   🔧 This is why you see no data!")
                        print("   🔧 Solutions:")
                        print("      1. Select different repositories")
                        print("      2. Or run fresh data collection")
                
                # Test with no repository filtering
                print(f"\n🧪 TESTING WITHOUT REPOSITORY FILTERING:")
                from routes import process_github_metrics_for_dashboard
                
                # Get all GitHub metrics without repository filtering
                all_github_metrics = postgresql_metrics_service.get_team_metrics(
                    team_id=team.id,
                    source='github',
                    days=30
                )
                
                if all_github_metrics:
                    dashboard_data = process_github_metrics_for_dashboard(all_github_metrics)
                    print(f"   Total lines of code: {dashboard_data.get('total_lines_of_code', 0)}")
                    print(f"   Total commits: {dashboard_data.get('total_commits', 0)}")
                    print(f"   Total repositories: {dashboard_data.get('repositories_analyzed', 0)}")
                    
                    if dashboard_data.get('total_lines_of_code', 0) > 0:
                        print("   ✅ DATA EXISTS! The issue is repository filtering.")
                    else:
                        print("   ❌ Even without filtering, no meaningful data found.")
                else:
                    print("   ❌ No GitHub metrics found even without filtering.")
            
            print(f"\n🎯 SUMMARY & SOLUTIONS:")
            print("=" * 40)
            print("If you see zeros on dashboard, the issue is likely:")
            print("1. ❌ No repositories selected → Go to /repositories and select repos")
            print("2. ❌ Repository name mismatch → Run fresh data collection")
            print("3. ❌ No data collected → Fix GitHub token and trigger collection")
            print("4. ❌ Day filter too restrictive → Try 'All time' or longer periods")
            print("5. ❌ Wrong team selected → Switch to team with data")
            
            print(f"\n🔧 QUICK FIXES:")
            print("1. Go to /repositories → Select all repositories")
            print("2. Set days filter to 365 or 'All time'")
            print("3. Run 'Trigger Collection' with valid GitHub token")
            print("4. Check different teams if you have multiple")
            
    except Exception as e:
        print(f"❌ Debug script failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_dashboard_data() 