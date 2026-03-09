#!/usr/bin/env python3
"""
Debug script to examine actual metric values for team1 and trace dashboard processing
"""

import sys
import os
import json
from datetime import datetime, timedelta

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def debug_team1_metrics_values():
    """Debug actual metric values and processing for team1"""
    
    print("🔍 DEBUGGING TEAM1 METRICS VALUES - WHY DASHBOARD SHOWS 0s")
    print("=" * 80)
    
    try:
        # Import the proper Flask app from app.py
        from app import app
        from database_new import db
        from models_new import Team, MetricEnhanced
        from services.postgresql_metrics_service import postgresql_metrics_service
        from routes import process_github_metrics
        
        with app.app_context():
            team1 = Team.query.get(1)
            
            if not team1:
                print("   ❌ Team1 not found!")
                return False
            
            print(f"1. Examining raw PostgreSQL metrics for team1...")
            print(f"   Team: {team1.name} (ID: {team1.id})")
            
            # Get all enhanced metrics for team1
            all_enhanced_metrics = MetricEnhanced.query.filter_by(team_id=team1.id).all()
            print(f"   Total enhanced metrics: {len(all_enhanced_metrics)}")
            
            # Group by source and examine each
            metrics_by_source = {}
            for metric in all_enhanced_metrics:
                source = metric.source
                if source not in metrics_by_source:
                    metrics_by_source[source] = []
                metrics_by_source[source].append(metric)
            
            print(f"\n2. Detailed metric examination by source:")
            
            for source, metrics in metrics_by_source.items():
                print(f"\n   📊 {source.upper()} Metrics ({len(metrics)} total):")
                
                # Group by metric type
                by_type = {}
                for metric in metrics:
                    metric_type = metric.metric_type
                    if metric_type not in by_type:
                        by_type[metric_type] = []
                    by_type[metric_type].append(metric)
                
                for metric_type, type_metrics in by_type.items():
                    print(f"     - {metric_type}: {len(type_metrics)} metrics")
                    
                    # Show details for first few metrics of each type
                    for i, metric in enumerate(type_metrics[:2]):  # Show first 2
                        print(f"       [{i+1}] {metric.metric_name}")
                        print(f"           ID: {metric.id}")
                        print(f"           Timestamp: {metric.timestamp}")
                        print(f"           Value type: {type(metric.value)}")
                        
                        # Parse and display value
                        try:
                            if isinstance(metric.value, dict):
                                value_data = metric.value
                            else:
                                value_data = json.loads(metric.value) if metric.value else {}
                            
                            print(f"           Value keys: {list(value_data.keys()) if isinstance(value_data, dict) else 'Not a dict'}")
                            
                            # Show some key values
                            if isinstance(value_data, dict):
                                interesting_keys = ['total', 'count', 'total_commits', 'total_prs', 'contributors', 'languages', 'repositories']
                                for key in interesting_keys:
                                    if key in value_data:
                                        val = value_data[key]
                                        if isinstance(val, (int, float)):
                                            print(f"           {key}: {val}")
                                        elif isinstance(val, (list, dict)):
                                            print(f"           {key}: {type(val).__name__} with {len(val)} items")
                                        else:
                                            print(f"           {key}: {str(val)[:50]}...")
                        except Exception as e:
                            print(f"           ❌ Error parsing value: {e}")
                        
                        # Parse and display metadata
                        try:
                            if isinstance(metric.metric_metadata, dict):
                                metadata = metric.metric_metadata
                            else:
                                metadata = json.loads(metric.metric_metadata) if metric.metric_metadata else {}
                            
                            if metadata:
                                print(f"           Metadata keys: {list(metadata.keys())}")
                                if 'repository' in metadata:
                                    print(f"           Repository: {metadata['repository']}")
                                if 'period' in metadata:
                                    print(f"           Period: {metadata['period']}")
                        except Exception as e:
                            print(f"           ❌ Error parsing metadata: {e}")
                        
                        print()
            
            print(f"\n3. Testing PostgreSQL service retrieval (last 30 days)...")
            
            days_filter = 30
            github_metrics_raw = postgresql_metrics_service.get_team_metrics(
                team_id=team1.id, 
                source='github', 
                days=days_filter
            )
            
            print(f"   Retrieved {len(github_metrics_raw)} GitHub metrics from service")
            
            if github_metrics_raw:
                print(f"\n   📋 Detailed examination of retrieved metrics:")
                
                for i, metric in enumerate(github_metrics_raw):
                    print(f"\n   Metric {i+1}:")
                    print(f"     Type: {type(metric)}")
                    
                    if isinstance(metric, dict):
                        print(f"     Keys: {list(metric.keys())}")
                        print(f"     metric_type: {metric.get('metric_type', 'N/A')}")
                        print(f"     metric_name: {metric.get('metric_name', 'N/A')}")
                        print(f"     timestamp: {metric.get('timestamp', 'N/A')}")
                        
                        # Examine value
                        value = metric.get('value', {})
                        print(f"     value type: {type(value)}")
                        
                        if isinstance(value, dict):
                            print(f"     value keys: {list(value.keys())}")
                            
                            # Look for numeric values
                            numeric_keys = ['total', 'count', 'total_commits', 'total_prs', 'contributors_count', 'pr_count']
                            for key in numeric_keys:
                                if key in value:
                                    print(f"       {key}: {value[key]}")
                        else:
                            print(f"     value preview: {str(value)[:100]}...")
                        
                        # Examine metadata
                        metadata = metric.get('metadata', {})
                        if metadata and isinstance(metadata, dict):
                            print(f"     metadata: {metadata}")
                    else:
                        # Object format
                        attrs = [attr for attr in dir(metric) if not attr.startswith('_')]
                        print(f"     Attributes: {attrs}")
                        print(f"     metric_type: {getattr(metric, 'metric_type', 'N/A')}")
                        print(f"     metric_name: {getattr(metric, 'metric_name', 'N/A')}")
                        
                        value = getattr(metric, 'value', None)
                        print(f"     value type: {type(value)}")
                        if value:
                            print(f"     value preview: {str(value)[:100]}...")
            
            print(f"\n4. Testing dashboard processing with debugging...")
            
            if github_metrics_raw:
                print(f"   🔧 Processing {len(github_metrics_raw)} metrics with debug output...")
                
                # Let's manually trace through the process_github_metrics function
                print(f"   Calling process_github_metrics(github_metrics_raw, {days_filter})")
                
                github_data = process_github_metrics(github_metrics_raw, days_filter)
                
                print(f"\n   📊 Processed GitHub data structure:")
                for key, value in github_data.items():
                    if isinstance(value, dict):
                        print(f"     {key}: dict with keys {list(value.keys())}")
                        for subkey, subval in value.items():
                            if isinstance(subval, (int, float)):
                                print(f"       {subkey}: {subval}")
                            elif isinstance(subval, (list, dict)):
                                print(f"       {subkey}: {type(subval).__name__} with {len(subval)} items")
                    elif isinstance(value, (list, dict)):
                        print(f"     {key}: {type(value).__name__} with {len(value)} items")
                    else:
                        print(f"     {key}: {value}")
                
                print(f"\n   🎯 Dashboard key values extracted:")
                dashboard_values = {
                    'total_commits': github_data.get('commits', {}).get('total', 0),
                    'total_prs': github_data.get('pull_requests', {}).get('total', 0),
                    'active_contributors': len(github_data.get('contributors', [])),
                    'avg_pr_time': github_data.get('pull_request_quality', {}).get('timing_metrics', {}).get('avg_merge_time_hours', 0),
                    'languages_count': len(github_data.get('languages', {})),
                    'repositories_count': len(github_data.get('repositories', []))
                }
                
                for key, value in dashboard_values.items():
                    print(f"     {key}: {value}")
                
                print(f"\n   🔍 Investigating why values are 0...")
                
                # Check specific data paths
                commits_data = github_data.get('commits', {})
                prs_data = github_data.get('pull_requests', {})
                contributors_data = github_data.get('contributors', [])
                
                print(f"     commits_data: {commits_data}")
                print(f"     prs_data: {prs_data}")
                print(f"     contributors_data length: {len(contributors_data)}")
                
                if commits_data.get('total', 0) == 0:
                    print(f"     ⚠️ Commits total is 0 - checking raw data...")
                    for metric in github_metrics_raw:
                        if isinstance(metric, dict):
                            metric_type = metric.get('metric_type', '')
                            if 'commit' in metric_type.lower():
                                value = metric.get('value', {})
                                print(f"       Found commit metric: {metric_type}")
                                print(f"       Value: {value}")
                
                if prs_data.get('total', 0) == 0:
                    print(f"     ⚠️ PRs total is 0 - checking raw data...")
                    for metric in github_metrics_raw:
                        if isinstance(metric, dict):
                            metric_type = metric.get('metric_type', '')
                            if 'pull' in metric_type.lower() or 'pr' in metric_type.lower():
                                value = metric.get('value', {})
                                print(f"       Found PR metric: {metric_type}")
                                print(f"       Value: {value}")
            
            print(f"\n5. Checking if this is a data structure mismatch...")
            
            # Let's look at the actual structure expected by the processing function
            print(f"   🔧 Examining process_github_metrics function expectations...")
            
            # We need to check the routes.py file to see how it processes the data
            print(f"   The issue might be in the data format expected by process_github_metrics")
            print(f"   vs. the format returned by postgresql_metrics_service.get_team_metrics")
            
            print(f"\n" + "=" * 80)
            print(f"🎯 SUMMARY OF FINDINGS:")
            print(f"✅ PostgreSQL has {len(all_enhanced_metrics)} metrics for team1")
            print(f"✅ Service retrieves {len(github_metrics_raw)} GitHub metrics")
            print(f"❌ Dashboard processing results in 0 values")
            print(f"🔍 Investigation suggests data format mismatch in processing")
            
            return True
                
    except Exception as e:
        print(f"❌ Debug failed: {e}")
        import traceback
        print("Full traceback:")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = debug_team1_metrics_values()
    exit_code = 0 if success else 1
    sys.exit(exit_code) 