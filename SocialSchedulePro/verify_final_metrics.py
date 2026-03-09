#!/usr/bin/env python3
"""
Comprehensive verification of all dashboard fields and metrics processing
"""

import sys
import os
import json
from datetime import datetime, timedelta

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def verify_all_dashboard_fields():
    """Comprehensive verification of all expected dashboard fields"""
    
    print("🔍 COMPREHENSIVE DASHBOARD FIELDS VERIFICATION")
    print("=" * 70)
    
    try:
        from app import app
        from database_new import db
        from models_new import Team, Repository
        from services.postgresql_metrics_service import postgresql_metrics
        from routes import process_github_metrics
        
        with app.app_context():
            team1 = Team.query.get(1)
            
            if not team1:
                print("   ❌ Team1 not found!")
                return
                
            print(f"   Team: {team1.name} (ID: {team1.id})")
            
            # Check repositories
            repositories = Repository.query.filter_by(team_id=1, is_selected=True).all()
            repo_names = [repo.name for repo in repositories]
            print(f"   Selected repositories: {repo_names}")
            
            # Get metrics
            github_metrics_raw = postgresql_metrics.get_team_metrics(1, 'github')
            print(f"   Raw GitHub metrics count: {len(github_metrics_raw)}")
            
            # Check repository filtering issue
            repo_names_in_metrics = set()
            good_metrics = []
            filtered_metrics = []
            
            for metric in github_metrics_raw:
                repo_name = metric.get('metadata', {}).get('repository', 'unknown')
                repo_names_in_metrics.add(repo_name)
                
                if repo_name in repo_names:
                    filtered_metrics.append(metric)
                else:
                    good_metrics.append(metric)
                    
            print(f"   Repository names in metrics: {sorted(repo_names_in_metrics)}")
            print(f"   Metrics that would be INCLUDED (selected repos): {len(filtered_metrics)}")
            print(f"   Metrics that would be EXCLUDED (demo-project): {len(good_metrics)}")
            
            # Show the excluded metrics (these contain the good data!)
            if good_metrics:
                print(f"   📊 EXCLUDED metrics (these have the good data!):")
                for metric in good_metrics:
                    repo = metric.get('metadata', {}).get('repository', 'unknown')
                    metric_type = metric.get('metric_type', 'unknown')
                    if metric_type == 'commits_summary':
                        total_commits = metric.get('value', {}).get('total_commits', 0)
                        print(f"      - {repo}: {metric_type} = {total_commits} commits")
                    elif metric_type == 'pull_requests_quality':
                        total_prs = metric.get('value', {}).get('total_prs', 0)
                        print(f"      - {repo}: {metric_type} = {total_prs} PRs")
                    else:
                        print(f"      - {repo}: {metric_type}")
            
            # Process with ALL metrics (no filtering) to see what we should get
            print(f"\n   🔧 Processing WITH filtering (current behavior):")
            github_data_filtered = process_github_metrics(filtered_metrics, 30)
            
            print(f"   🔧 Processing WITHOUT filtering (demo-project included):")
            github_data_all = process_github_metrics(github_metrics_raw, 30)
            
            # Create both dashboard_data structures
            print(f"\n   📊 DASHBOARD DATA WITH FILTERING:")
            total_lines_filtered = sum(github_data_filtered['languages'].values()) if github_data_filtered['languages'] else 0
            dashboard_data_filtered = {
                'total_commits': github_data_filtered['commits']['total'],
                'total_pull_requests': github_data_filtered['pull_requests']['total'],
                'total_lines_of_code': total_lines_filtered,
                'active_contributors': len(github_data_filtered['contributors']),
                'approved_prs': github_data_filtered['pull_requests']['merged'],
                'rejected_prs': github_data_filtered['pull_requests']['closed'],
                'top_committers': dict(sorted(github_data_filtered['commits']['developers'].items(), 
                                             key=lambda x: x[1], reverse=True)[:5]),
                'lines_by_technology': github_data_filtered['languages'],
                'contributor_names': [contributor.get('login', contributor.get('name', str(contributor))) 
                                    for contributor in github_data_filtered['contributors'] if contributor],
                'repositories_analyzed': len(repo_names),
                'avg_lines_per_pr': github_data_filtered['pull_request_quality'].get('avg_lines_per_pr', 0),
                'avg_pr_time': github_data_filtered['pull_request_quality']['timing_metrics']['avg_merge_time_hours']
            }
            
            print(f"   📊 DASHBOARD DATA WITHOUT FILTERING:")
            total_lines_all = sum(github_data_all['languages'].values()) if github_data_all['languages'] else 0
            dashboard_data_all = {
                'total_commits': github_data_all['commits']['total'],
                'total_pull_requests': github_data_all['pull_requests']['total'],
                'total_lines_of_code': total_lines_all,
                'active_contributors': len(github_data_all['contributors']),
                'approved_prs': github_data_all['pull_requests']['merged'],
                'rejected_prs': github_data_all['pull_requests']['closed'],
                'top_committers': dict(sorted(github_data_all['commits']['developers'].items(), 
                                             key=lambda x: x[1], reverse=True)[:5]),
                'lines_by_technology': github_data_all['languages'],
                'contributor_names': [contributor.get('login', contributor.get('name', str(contributor))) 
                                    for contributor in github_data_all['contributors'] if contributor],
                'repositories_analyzed': len(set(repo_names_in_metrics)),
                'avg_lines_per_pr': github_data_all['pull_request_quality'].get('avg_lines_per_pr', 0),
                'avg_pr_time': github_data_all['pull_request_quality']['timing_metrics']['avg_merge_time_hours']
            }
            
            print(f"\n   🔍 COMPARISON:")
            print(f"      FILTERED (current):  commits={dashboard_data_filtered['total_commits']}, prs={dashboard_data_filtered['total_pull_requests']}, lines={dashboard_data_filtered['total_lines_of_code']}")
            print(f"      ALL DATA (correct):  commits={dashboard_data_all['total_commits']}, prs={dashboard_data_all['total_pull_requests']}, lines={dashboard_data_all['total_lines_of_code']}")
            
            # Show expected template fields
            print(f"\n   📋 EXPECTED TEMPLATE FIELDS (checking completeness):")
            template_fields = [
                'total_lines_of_code', 'repositories_analyzed', 'active_contributors', 
                'total_pull_requests', 'avg_lines_per_pr', 'total_commits',
                'lines_by_technology', 'contributor_names', 'approved_prs', 
                'rejected_prs', 'top_committers'
            ]
            
            for field in template_fields:
                value = dashboard_data_all.get(field, 'MISSING')
                status = "✅" if field in dashboard_data_all else "❌"
                print(f"      {status} {field}: {value}")
            
            print(f"\n   🎯 SOLUTION: Need to include 'demo-project' in selected repositories OR remove repository filtering")
            
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        
if __name__ == "__main__":
    verify_all_dashboard_fields() 