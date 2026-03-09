#!/usr/bin/env python3
"""
Debug Template Data
Check what data is actually being passed to the metrics template
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app, db
import json
from datetime import datetime, timedelta

def debug_template_data():
    """Debug what data would be passed to the template"""
    
    app = create_app()
    with app.app_context():
        # Import after app context
        from models_new import Team, Metric
        from routes import process_github_metrics_for_dashboard
        
        # Get Development Team 2 (ID: 2)
        team_id = 2
        team = Team.query.get(team_id)
        print(f"🔍 Team: {team.name} (ID: {team.id})")
        
        # Simulate the same query as the metrics route
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        # Get GitHub metrics
        github_metrics = Metric.query.filter(
            Metric.team_id == team_id,
            Metric.source == 'github'
        ).all()
        
        print(f"\n📊 Found {len(github_metrics)} GitHub metrics")
        
        # Process the same way as the route
        github_data = process_github_metrics_for_dashboard(github_metrics)
        
        print("\n=== PROCESSED GITHUB DATA ===")
        print(f"Total lines of code: {github_data['total_lines_of_code']}")
        print(f"Lines by technology: {github_data['lines_by_technology']}")
        print(f"Active contributors: {github_data['active_contributors']}")
        print(f"Contributor names: {github_data['contributor_names']}")
        print(f"Total commits: {github_data['total_commits']}")
        print(f"Top committers: {github_data['top_committers']}")
        
        # Now check the repo metrics format that the template expects
        print("\n=== REPOSITORY METRICS FOR TEMPLATE ===")
        
        # Group by repository like the template expects
        repository_metrics = {}
        for metric in github_metrics:
            repo_name = 'social-schedule-backend'  # Default repo name
            if repo_name not in repository_metrics:
                repository_metrics[repo_name] = {}
            
            repository_metrics[repo_name][metric.metric_type] = metric
        
        for repo_name, metrics in repository_metrics.items():
            print(f"\nRepo: {repo_name}")
            print(f"Available metrics: {list(metrics.keys())}")
            
            if 'contributors' in metrics:
                contrib_data = json.loads(metrics['contributors'].value)
                print(f"Contributors data: {contrib_data}")
            
            if 'languages' in metrics:
                lang_data = json.loads(metrics['languages'].value)
                print(f"Languages data: {lang_data}")

if __name__ == "__main__":
    debug_template_data() 