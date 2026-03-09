#!/usr/bin/env python3
"""
Test the fixed dashboard processing
"""

import sys
import os

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app
from services.postgresql_metrics_service import postgresql_metrics_service
from routes import process_github_metrics_for_dashboard

app = create_app()

with app.app_context():
    print("🧪 TESTING FIXED DASHBOARD PROCESSING")
    print("=" * 60)
    
    # Test Team 1
    print("\n📊 TEAM 1 (FirstTeam):")
    team1_metrics = postgresql_metrics_service.get_team_metrics(
        team_id=1,
        source='github',
        days=365
    )
    
    print(f"GitHub metrics found: {len(team1_metrics)}")
    dashboard_data1 = process_github_metrics_for_dashboard(team1_metrics)
    
    print(f"✅ Processing successful!")
    print(f"   Lines of code: {dashboard_data1['total_lines_of_code']}")
    print(f"   Technologies: {dashboard_data1['lines_by_technology']}")
    print(f"   Commits: {dashboard_data1['total_commits']}")
    print(f"   Pull requests: {dashboard_data1['total_pull_requests']}")
    print(f"   Contributors: {dashboard_data1['active_contributors']}")
    print(f"   Repositories: {dashboard_data1['repositories_analyzed']}")
    
    # Test Team 6
    print("\n📊 TEAM 6 (SecondTeam):")
    team6_metrics = postgresql_metrics_service.get_team_metrics(
        team_id=6,
        source='github',
        days=365
    )
    
    print(f"GitHub metrics found: {len(team6_metrics)}")
    dashboard_data6 = process_github_metrics_for_dashboard(team6_metrics)
    
    print(f"✅ Processing successful!")
    print(f"   Lines of code: {dashboard_data6['total_lines_of_code']}")
    print(f"   Technologies: {dashboard_data6['lines_by_technology']}")
    print(f"   Commits: {dashboard_data6['total_commits']}")
    print(f"   Pull requests: {dashboard_data6['total_pull_requests']}")
    print(f"   Contributors: {dashboard_data6['active_contributors']}")
    print(f"   Repositories: {dashboard_data6['repositories_analyzed']}")
    
    print(f"\n🎯 SUMMARY:")
    print("=" * 30)
    if dashboard_data1['total_lines_of_code'] > 0:
        print("✅ Team 1: Has code data - dashboard should show numbers!")
    else:
        print("❌ Team 1: No code data - needs fresh data collection")
        
    if dashboard_data6['total_lines_of_code'] > 0:
        print("✅ Team 6: Has code data - dashboard should show numbers!")
    else:
        print("❌ Team 6: No code data - needs fresh data collection")
        
    print(f"\n🔧 NEXT STEPS:")
    print("1. Visit the dashboard and check both teams")
    print("2. Try different day filters (7, 30, 90, All time)")
    print("3. Ensure repositories are selected")
    print("4. If still zeros, run fresh data collection") 