#!/usr/bin/env python3
"""Final verification script to test SecondTeam metrics for all time periods"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app, db
from models_new import Team, Repository, MetricEnhanced
from services.postgresql_metrics_service import PostgreSQLMetricsService

def verify_final_metrics():
    """Verify SecondTeam metrics for all requested time periods"""
    app = create_app()
    
    with app.app_context():
        # Find SecondTeam
        team = Team.query.filter_by(name='SecondTeam').first()
        if not team:
            print('❌ SecondTeam not found')
            return
            
        print(f'✅ Testing metrics for team: {team.name} (ID: {team.id})')
        
        # Get selected repositories
        repos = Repository.query.filter_by(team_id=team.id, selected=True).all()
        print(f'📁 Selected repositories: {[repo.name for repo in repos]}')
        
        # Check total metrics available
        total_metrics = MetricEnhanced.query.filter_by(team_id=team.id).count()
        print(f'📊 Total metrics in enhanced table: {total_metrics}')
        
        if total_metrics == 0:
            print('❌ No metrics found in enhanced table')
            return
        
        # Test PostgreSQL metrics service for all time periods
        service = PostgreSQLMetricsService()
        time_periods = [7, 14, 30, 180, 360]
        
        print(f'\n📈 Testing metrics for different time periods:')
        for days in time_periods:
            try:
                # Get metrics for this time period
                github_metrics = service.get_team_metrics(team.id, 'github', days)
                jira_metrics = service.get_team_metrics(team.id, 'jira', days)
                sonar_metrics = service.get_team_metrics(team.id, 'sonar', days)
                
                # Combine all metrics into a single list for conversion
                all_metrics = github_metrics + jira_metrics + sonar_metrics
                
                # Process metrics as the dashboard would
                metrics_data = service.convert_pg_metrics_to_pg_format(all_metrics)
                
                # Calculate basic statistics
                total_github = len(github_metrics)
                total_jira = len(jira_metrics) 
                total_sonar = len(sonar_metrics)
                
                print(f'  📅 {days:3d} days: ✅ GitHub: {total_github}, Jira: {total_jira}, Sonar: {total_sonar}, Total: {len(all_metrics)}')
                
            except Exception as e:
                print(f'  📅 {days:3d} days: ❌ Error - {e}')
        
        print(f'\n✅ Verification completed for SecondTeam!')

if __name__ == "__main__":
    verify_final_metrics() 