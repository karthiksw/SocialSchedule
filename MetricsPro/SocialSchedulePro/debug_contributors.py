#!/usr/bin/env python3
"""
Debug Contributors Data
Check what contributor data is in the database and how it's structured
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app, db
import json

def debug_contributors_data():
    """Debug contributors data in the database"""
    
    app = create_app()
    with app.app_context():
        # Import after app context
        from models_new import Team, Metric
        
        # Get all teams
        teams = Team.query.all()
        
        for team in teams:
            print(f"\n🔍 Team: {team.name} (ID: {team.id})")
            
            # Get GitHub metrics for this team
            github_metrics = Metric.query.filter_by(team_id=team.id, source='github').all()
            
            print(f"GitHub metrics count: {len(github_metrics)}")
            
            for metric in github_metrics:
                print(f"\nMetric Type: {metric.metric_type}")
                print(f"Metric Name: {metric.metric_name}")
                
                try:
                    data = json.loads(metric.value)
                    
                    if metric.metric_type == 'contributors':
                        print("=== CONTRIBUTORS DATA ===")
                        print(f"Total contributors: {data.get('total_contributors', 'NOT FOUND')}")
                        print(f"Contributors list: {data.get('contributors', 'NOT FOUND')}")
                        print(f"Active contributors: {data.get('active_contributors', 'NOT FOUND')}")
                        print(f"Contribution breakdown: {data.get('contribution_breakdown', 'NOT FOUND')}")
                        
                    elif metric.metric_type == 'languages':
                        print("=== LANGUAGES DATA ===")
                        for lang, lines in data.items():
                            print(f"{lang}: {lines} (type: {type(lines)})")
                            
                    elif metric.metric_type == 'commits':
                        print("=== COMMITS DATA ===")
                        print(f"Total commits: {data.get('total_commits', 'NOT FOUND')}")
                        print(f"Developer commits: {data.get('developer_commits', 'NOT FOUND')}")
                        
                except Exception as e:
                    print(f"Error parsing data: {e}")
                    print(f"Raw value: {metric.value[:200]}...")

if __name__ == "__main__":
    debug_contributors_data() 