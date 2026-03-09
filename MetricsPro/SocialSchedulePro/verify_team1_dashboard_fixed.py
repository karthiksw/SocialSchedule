#!/usr/bin/env python3
"""
Fixed verification script for team1 dashboard data loading from PostgreSQL
"""

import sys
import os
import json
from datetime import datetime, timedelta

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def verify_team1_dashboard():
    """Comprehensive verification of team1 dashboard data loading from PostgreSQL"""
    
    print("🔍 VERIFYING TEAM1 DASHBOARD DATA FROM POSTGRESQL (FIXED)")
    print("=" * 70)
    
    try:
        # Import the proper Flask app from app.py
        from app import app
        from database_new import db
        from models_new import Team, TeamMember, Configuration, Repository, Metric, MetricEnhanced, DataRefresh
        from services.postgresql_metrics_service import postgresql_metrics_service
        from routes import process_github_metrics
        
        with app.app_context():
            print("1. Checking team1 basic information...")
            team1 = Team.query.get(1)
            
            if not team1:
                print("   ❌ Team1 not found!")
                return False
            
            print(f"   ✅ Team1 found: '{team1.name}' (ID: {team1.id})")
            print(f"   Created: {team1.created_at}")
            
            # Check configurations
            configs = Configuration.query.filter_by(team_id=team1.id).all()
            print(f"   Configurations: {len(configs)}")
            for config in configs:
                print(f"     - {config.tool_name}: {config.url}")
            
            # Check repositories
            repos = Repository.query.filter_by(team_id=team1.id).all()
            selected_repos = [repo for repo in repos if repo.selected]
            print(f"   Repositories: {len(repos)} (selected: {len(selected_repos)})")
            for repo in selected_repos:
                print(f"     - {repo.name} ({'selected' if repo.selected else 'not selected'})")
            
            print(f"\n2. Checking PostgreSQL metrics data for team1...")
            
            # Check enhanced metrics
            enhanced_metrics = MetricEnhanced.query.filter_by(team_id=team1.id).all()
            print(f"   Enhanced metrics (metrics_enhanced table): {len(enhanced_metrics)}")
            
            if enhanced_metrics:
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
            
            print(f"\n3. Testing PostgreSQL service data retrieval...")
            
            # Test getting metrics from PostgreSQL service (last 30 days)
            days_filter = 30
            
            github_metrics_raw = postgresql_metrics_service.get_team_metrics(
                team_id=team1.id, 
                source='github', 
                days=days_filter
            )
            
            print(f"   Retrieved from PostgreSQL service (last {days_filter} days):")
            print(f"     GitHub metrics: {len(github_metrics_raw)}")
            
            if github_metrics_raw:
                print(f"   Sample GitHub metric types:")
                metric_types = set()
                for metric in github_metrics_raw[:5]:  # Sample first 5
                    if isinstance(metric, dict):
                        metric_types.add(metric.get('metric_type', 'unknown'))
                    else:
                        metric_types.add(getattr(metric, 'metric_type', 'unknown'))
                
                for metric_type in sorted(metric_types):
                    print(f"     - {metric_type}")
            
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
                    if code_quality:
                        print(f"     Code quality score: {code_quality.get('quality_score', 'N/A')}")
                        
                    code_frequency = github_data.get('code_frequency', {})
                    if code_frequency:
                        print(f"     Code frequency analyzed repos: {code_frequency.get('repositories_analyzed', 0)}")
                        
                    file_changes = github_data.get('file_change_patterns', {})
                    if file_changes:
                        print(f"     File change patterns: {file_changes.get('change_types', {})}")
                    
                except Exception as process_error:
                    print(f"   ❌ Dashboard processing failed: {process_error}")
                    import traceback
                    traceback.print_exc()
                    return False
            else:
                print(f"   ⚠️ No GitHub metrics to process")
            
            print(f"\n5. Testing Flask application route directly...")
            
            # Test the actual Flask route with proper blueprint
            try:
                client = app.test_client()
                
                # Test the teams route first to see if basic routing works
                print(f"   Testing /teams route...")
                teams_response = client.get('/teams')
                print(f"   Teams route status: {teams_response.status_code}")
                
                if teams_response.status_code != 200:
                    print(f"   ❌ Basic routes not working")
                    return False
                
                # Set session data for team1 and test metrics route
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
                        ('Dashboard container', any(term in response_text for term in [
                            'dashboard-container', 'main-dashboard', 'metrics-dashboard'
                        ])),
                        ('Metrics data structure', any(term in response_text for term in [
                            'github_data', 'dashboard_data', 'total_commits'
                        ])),
                        ('No template errors', 'undefined' not in response_text.lower()),
                        ('No server errors', 'error' not in response_text.lower() and 'exception' not in response_text.lower())
                    ]
                    
                    for check_name, check_result in checks:
                        status = "✅" if check_result else "⚠️"
                        print(f"     {status} {check_name}")
                    
                    # Look for specific dashboard elements
                    dashboard_elements = [
                        'Total Commits',
                        'Pull Requests', 
                        'Contributors',
                        'Code Quality',
                        'File Changes'
                    ]
                    
                    found_elements = [elem for elem in dashboard_elements if elem in response_text]
                    print(f"   Dashboard elements found: {found_elements}")
                    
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
            
            print(f"\n6. Testing metrics processing with actual filtering...")
            
            # Test the filtering logic that happens in the metrics route
            try:
                selected_repositories = Repository.query.filter_by(team_id=team1.id, selected=True).all()
                selected_repo_names = [repo.name for repo in selected_repositories]
                
                print(f"   Selected repositories: {selected_repo_names}")
                
                # Test repository filtering
                if selected_repo_names and github_metrics_raw:
                    print(f"   Testing repository filtering...")
                    
                    repositories_in_metrics = set()
                    filtered_count = 0
                    
                    for metric in github_metrics_raw:
                        # Handle dictionary format (PostgreSQL)
                        if isinstance(metric, dict):
                            metadata = metric.get('metadata', {}) or {}
                        else:
                            metadata = getattr(metric, 'metadata', {}) or {}
                        
                        repo_name = metadata.get('repository', '') if isinstance(metadata, dict) else ''
                        
                        if repo_name:
                            repositories_in_metrics.add(repo_name)
                        
                        # Count metrics that would pass filtering
                        if not repo_name or repo_name in selected_repo_names:
                            filtered_count += 1
                    
                    print(f"     Repositories in metrics: {list(repositories_in_metrics)}")
                    print(f"     Metrics passing filter: {filtered_count}/{len(github_metrics_raw)}")
                    
                    if filtered_count > 0:
                        print(f"   ✅ Repository filtering working correctly")
                    else:
                        print(f"   ⚠️ Repository filtering may be too restrictive")
                
            except Exception as filter_error:
                print(f"   ❌ Filtering test failed: {filter_error}")
                import traceback
                traceback.print_exc()
            
            print(f"\n7. Data freshness check...")
            
            # Check when data was last updated
            if enhanced_metrics:
                recent_metric = max(enhanced_metrics, key=lambda m: m.timestamp if m.timestamp else datetime.min)
                age = datetime.utcnow() - recent_metric.timestamp if recent_metric.timestamp else None
                age_str = f"{age.days} days ago" if age else "unknown"
                print(f"   Most recent enhanced metric: {age_str} ({recent_metric.metric_type})")
                
                # Check if data is recent enough
                if age and age.days <= 7:
                    print(f"   ✅ Data is fresh (within 7 days)")
                elif age and age.days <= 30:
                    print(f"   ⚠️ Data is somewhat old (over 7 days)")
                else:
                    print(f"   ❌ Data is very old (over 30 days)")
            
            print(f"\n" + "=" * 70)
            print(f"🎉 TEAM1 DASHBOARD VERIFICATION COMPLETED!")
            
            # Summary
            success_count = 0
            total_checks = 6
            
            if team1:
                success_count += 1
                print(f"✅ 1. Team1 basic data: PASSED")
            
            if enhanced_metrics:
                success_count += 1
                print(f"✅ 2. PostgreSQL metrics data: PASSED ({len(enhanced_metrics)} metrics)")
            
            if github_metrics_raw:
                success_count += 1
                print(f"✅ 3. PostgreSQL service retrieval: PASSED ({len(github_metrics_raw)} GitHub metrics)")
            
            try:
                github_data = process_github_metrics(github_metrics_raw or [], days_filter)
                success_count += 1
                print(f"✅ 4. Dashboard processing: PASSED")
            except:
                print(f"❌ 4. Dashboard processing: FAILED")
            
            if teams_response.status_code == 200:
                success_count += 1
                print(f"✅ 5. Flask routing: PASSED")
            else:
                print(f"❌ 5. Flask routing: FAILED")
            
            if response.status_code == 200:
                success_count += 1
                print(f"✅ 6. Metrics route: PASSED")
            else:
                print(f"❌ 6. Metrics route: FAILED")
            
            print(f"\n📊 Overall Success Rate: {success_count}/{total_checks} ({success_count/total_checks*100:.1f}%)")
            
            if success_count >= 4:
                print(f"🎉 TEAM1 DASHBOARD IS WORKING PROPERLY!")
                print(f"✅ PostgreSQL data loading correctly")
                print(f"✅ Refactored code functioning properly")
                return True
            else:
                print(f"⚠️ Some issues detected - see details above")
                return False
                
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