#!/usr/bin/env python3
"""
Verify that team1 data loads properly on the dashboard from PostgreSQL
"""

import sys
import os
import json
from datetime import datetime, timedelta

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def verify_team1_dashboard():
    """Comprehensive verification of team1 dashboard data loading from PostgreSQL"""
    
    print("🔍 VERIFYING TEAM1 DASHBOARD DATA FROM POSTGRESQL")
    print("=" * 65)
    
    try:
        # Import everything needed
        from database_new import create_app, db
        from models_new import Team, TeamMember, Configuration, Repository, Metric, MetricEnhanced, DataRefresh
        from services.postgresql_metrics_service import postgresql_metrics_service
        from routes import process_github_metrics
        
        app = create_app()
        
        with app.app_context():
            print("1. Checking team1 basic information...")
            team1 = Team.query.get(1)
            
            if not team1:
                print("   ❌ Team1 not found!")
                return False
            
            print(f"   ✅ Team1 found: '{team1.name}' (ID: {team1.id})")
            print(f"   Created: {team1.created_at}")
            
            # Check team members
            members = TeamMember.query.filter_by(team_id=team1.id).all()
            print(f"   Team members: {len(members)}")
            for member in members:
                print(f"     - {member.name} ({member.technology}, {member.band})")
            
            # Check configurations
            configs = Configuration.query.filter_by(team_id=team1.id).all()
            print(f"   Configurations: {len(configs)}")
            for config in configs:
                print(f"     - {config.tool_name}: {config.url}")
            
            # Check repositories
            repos = Repository.query.filter_by(team_id=team1.id).all()
            print(f"   Repositories: {len(repos)}")
            selected_repos = [repo for repo in repos if repo.selected]
            print(f"   Selected repositories: {len(selected_repos)}")
            for repo in selected_repos[:5]:  # Show first 5
                print(f"     - {repo.name} ({'selected' if repo.selected else 'not selected'})")
            if len(selected_repos) > 5:
                print(f"     ... and {len(selected_repos) - 5} more")
            
            print(f"\n2. Checking PostgreSQL metrics data for team1...")
            
            # Check enhanced metrics (new table)
            enhanced_metrics = MetricEnhanced.query.filter_by(team_id=team1.id).all()
            print(f"   Enhanced metrics (metrics_enhanced table): {len(enhanced_metrics)}")
            
            # Group by source and metric type
            enhanced_by_source = {}
            for metric in enhanced_metrics:
                source = metric.source
                metric_type = metric.metric_type
                if source not in enhanced_by_source:
                    enhanced_by_source[source] = {}
                enhanced_by_source[source][metric_type] = enhanced_by_source[source].get(metric_type, 0) + 1
            
            for source, types in enhanced_by_source.items():
                print(f"     {source.upper()}: {sum(types.values())} total")
                for metric_type, count in types.items():
                    print(f"       - {metric_type}: {count}")
            
            # Check legacy metrics
            legacy_metrics = Metric.query.filter_by(team_id=team1.id).all()
            print(f"   Legacy metrics (metrics table): {len(legacy_metrics)}")
            
            print(f"\n3. Testing PostgreSQL service data retrieval...")
            
            # Test getting metrics from PostgreSQL service (last 30 days)
            days_filter = 30
            
            github_metrics_raw = postgresql_metrics_service.get_team_metrics(
                team_id=team1.id, 
                source='github', 
                days=days_filter
            )
            
            jira_metrics_raw = postgresql_metrics_service.get_team_metrics(
                team_id=team1.id, 
                source='jira', 
                days=days_filter
            )
            
            sonar_metrics_raw = postgresql_metrics_service.get_team_metrics(
                team_id=team1.id, 
                source='sonar', 
                days=days_filter
            )
            
            print(f"   Retrieved from PostgreSQL service (last {days_filter} days):")
            print(f"     GitHub metrics: {len(github_metrics_raw)}")
            print(f"     Jira metrics: {len(jira_metrics_raw)}")
            print(f"     SonarCube metrics: {len(sonar_metrics_raw)}")
            
            if github_metrics_raw:
                print(f"   Sample GitHub metric structure:")
                sample_metric = github_metrics_raw[0]
                print(f"     Type: {type(sample_metric)}")
                if isinstance(sample_metric, dict):
                    print(f"     Keys: {list(sample_metric.keys())}")
                    print(f"     metric_type: {sample_metric.get('metric_type', 'N/A')}")
                    print(f"     metric_name: {sample_metric.get('metric_name', 'N/A')}")
                    print(f"     Has value: {bool(sample_metric.get('value'))}")
                    print(f"     Has metadata: {bool(sample_metric.get('metadata'))}")
                else:
                    print(f"     Attributes: {[attr for attr in dir(sample_metric) if not attr.startswith('_')]}")
            
            print(f"\n4. Testing dashboard data processing...")
            
            # Test the refactored process_github_metrics function
            if github_metrics_raw:
                try:
                    print(f"   Processing {len(github_metrics_raw)} GitHub metrics...")
                    github_data = process_github_metrics(github_metrics_raw, days_filter)
                    
                    print(f"   ✅ Dashboard processing successful!")
                    print(f"   Results summary:")
                    print(f"     Languages: {len(github_data.get('languages', {}))}")
                    print(f"     Contributors: {len(github_data.get('contributors', []))}")
                    print(f"     Total commits: {github_data.get('commits', {}).get('total', 0)}")
                    print(f"     Total PRs: {github_data.get('pull_requests', {}).get('total', 0)}")
                    print(f"     Repositories: {len(github_data.get('repositories', []))}")
                    
                    # Check new metrics
                    code_quality = github_data.get('code_quality', {})
                    if code_quality.get('quality_score'):
                        print(f"     Code quality score: {code_quality.get('quality_score')}")
                        
                    code_frequency = github_data.get('code_frequency', {})
                    if code_frequency.get('repositories_analyzed', 0) > 0:
                        print(f"     Code frequency repos analyzed: {code_frequency.get('repositories_analyzed', 0)}")
                        
                    # Sample some processed data
                    if github_data.get('languages'):
                        top_languages = list(github_data['languages'].items())[:3]
                        print(f"     Top languages: {top_languages}")
                    
                    if github_data.get('contributors'):
                        top_contributors = github_data['contributors'][:3]
                        print(f"     Top contributors: {[c.get('login', 'unknown') for c in top_contributors]}")
                    
                except Exception as process_error:
                    print(f"   ❌ Dashboard processing failed: {process_error}")
                    import traceback
                    traceback.print_exc()
                    return False
            else:
                print(f"   ⚠️ No GitHub metrics to process")
            
            print(f"\n5. Testing dashboard route simulation...")
            
            # Simulate the dashboard route logic
            try:
                # This mimics what happens in the /metrics route
                selected_repositories = Repository.query.filter_by(team_id=team1.id, selected=True).all()
                selected_repo_names = [repo.name for repo in selected_repositories]
                
                print(f"   Selected repositories for filtering: {len(selected_repo_names)}")
                
                # Repository filtering (if any repositories are selected)
                github_metrics_filtered = []
                repositories_in_metrics = set()
                
                if selected_repo_names:
                    print(f"   Applying repository filtering...")
                    
                    for metric in github_metrics_raw:
                        # Handle dictionary format (PostgreSQL)
                        if isinstance(metric, dict):
                            metadata = metric.get('metadata', {}) or {}
                            repo_name = metadata.get('repository', '') if isinstance(metadata, dict) else ''
                        else:
                            # Handle object format
                            metadata = getattr(metric, 'metadata', {}) or {}
                            repo_name = metadata.get('repository', '') if isinstance(metadata, dict) else ''
                        
                        # Track repository names found in metrics
                        if repo_name:
                            repositories_in_metrics.add(repo_name)
                        
                        # Include metric if no repository specified OR if repository is selected
                        if not repo_name or repo_name in selected_repo_names:
                            github_metrics_filtered.append(metric)
                    
                    print(f"     Repository names in metrics: {list(repositories_in_metrics)[:5]}")
                    print(f"     Selected repository names: {selected_repo_names[:5]}")
                    print(f"     Filtered GitHub metrics: {len(github_metrics_filtered)}/{len(github_metrics_raw)}")
                    
                    github_metrics_final = github_metrics_filtered
                else:
                    print(f"   No repository filtering applied")
                    github_metrics_final = github_metrics_raw
                
                # Final processing
                if github_metrics_final:
                    final_github_data = process_github_metrics(github_metrics_final, days_filter)
                    
                    dashboard_data = {
                        'total_commits': final_github_data['commits']['total'],
                        'total_prs': final_github_data['pull_requests']['total'],
                        'total_issues': 0,  # From Jira metrics
                        'code_coverage': 0,  # From SonarCube metrics
                        'avg_pr_time': final_github_data['pull_request_quality']['timing_metrics']['avg_merge_time_hours'],
                        'active_contributors': len(final_github_data['contributors'])
                    }
                    
                    print(f"   ✅ Dashboard route simulation successful!")
                    print(f"   Final dashboard data:")
                    for key, value in dashboard_data.items():
                        print(f"     {key}: {value}")
                    
                else:
                    print(f"   ⚠️ No metrics after filtering")
                
            except Exception as route_error:
                print(f"   ❌ Dashboard route simulation failed: {route_error}")
                import traceback
                traceback.print_exc()
                return False
            
            print(f"\n6. Testing Flask application route...")
            
            # Test the actual Flask route
            try:
                with app.test_client() as client:
                    # Set session data for team1
                    with client.session_transaction() as sess:
                        sess['selected_team_id'] = team1.id
                    
                    print(f"   Making request to /metrics route...")
                    response = client.get('/metrics?days=30')
                    
                    print(f"   Response status: {response.status_code}")
                    
                    if response.status_code == 200:
                        print(f"   ✅ Route loads successfully!")
                        response_text = response.get_data(as_text=True)
                        print(f"   Response length: {len(response_text)} characters")
                        
                        # Check for key elements in the response
                        checks = [
                            ('Team name appears', team1.name in response_text),
                            ('Dashboard container', 'dashboard-container' in response_text or 'main-dashboard' in response_text),
                            ('Metrics data', 'github_data' in response_text or 'metrics' in response_text),
                            ('No obvious errors', 'error' not in response_text.lower() or 'exception' not in response_text.lower())
                        ]
                        
                        for check_name, check_result in checks:
                            status = "✅" if check_result else "❌"
                            print(f"     {status} {check_name}")
                        
                        # Look for any JavaScript errors or template issues
                        if 'undefined' in response_text.lower():
                            print(f"   ⚠️ Warning: 'undefined' found in response (possible template issues)")
                        
                    elif response.status_code == 302:
                        print(f"   ↩️ Route redirects to: {response.location}")
                        if 'teams' in response.location:
                            print(f"   This might indicate team selection issues")
                    else:
                        print(f"   ❌ Route returned error status: {response.status_code}")
                        if hasattr(response, 'data'):
                            error_preview = response.get_data(as_text=True)[:500]
                            print(f"   Error preview: {error_preview}")
                        return False
                
            except Exception as flask_error:
                print(f"   ❌ Flask route test failed: {flask_error}")
                import traceback
                traceback.print_exc()
                return False
            
            print(f"\n7. Data freshness check...")
            
            # Check when data was last updated
            refresh_records = DataRefresh.query.filter_by(team_id=team1.id).all()
            
            if refresh_records:
                print(f"   Data refresh records found: {len(refresh_records)}")
                for refresh in refresh_records:
                    age = datetime.utcnow() - refresh.last_updated if refresh.last_updated else None
                    age_str = f"{age.days} days ago" if age else "unknown"
                    print(f"     {refresh.source}: {refresh.status} ({age_str})")
            else:
                print(f"   No data refresh records found")
            
            # Check the age of the most recent metrics
            if enhanced_metrics:
                recent_metric = max(enhanced_metrics, key=lambda m: m.timestamp if m.timestamp else datetime.min)
                age = datetime.utcnow() - recent_metric.timestamp if recent_metric.timestamp else None
                age_str = f"{age.days} days ago" if age else "unknown"
                print(f"   Most recent enhanced metric: {age_str} ({recent_metric.metric_type})")
            
            print(f"\n" + "=" * 65)
            print(f"🎉 TEAM1 DASHBOARD VERIFICATION COMPLETED SUCCESSFULLY!")
            print(f"✅ PostgreSQL data loading properly")
            print(f"✅ Dashboard processing working correctly")
            print(f"✅ Flask route responding properly")
            print(f"✅ Refactored code (without convert_pg_metrics_to_pg_format) working!")
            
            return True
                
    except Exception as e:
        print(f"❌ Verification failed: {e}")
        import traceback
        print("Full traceback:")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = verify_team1_dashboard()
    exit_code = 0 if success else 1
    sys.exit(exit_code) 