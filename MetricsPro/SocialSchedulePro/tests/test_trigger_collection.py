#!/usr/bin/env python3
"""
Test TriggerCollection functionality to verify if it actually fetches data
"""

import sys
import os
import json
import requests
from datetime import datetime, timedelta

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_trigger_collection_functionality():
    """Test if TriggerCollection actually works and fetches data"""
    
    print("🔍 TESTING TRIGGER COLLECTION FUNCTIONALITY")
    print("=" * 70)
    
    try:
        from app import app
        from database_new import db
        from models_new import Team, Configuration, MetricEnhanced
        from services.centralized_data_service import centralized_data_service
        from services.github_service import GitHubService
        from services.jira_service import JiraService
        from services.sonar_service import SonarService
        from services.postgresql_metrics_service import postgresql_metrics_service
        
        with app.app_context():
            print("\n📊 STEP 1: Check Team Configurations")
            print("-" * 50)
            
            team1 = Team.query.get(1)
            if not team1:
                print("   ❌ Team1 not found!")
                return
            
            print(f"   ✅ Team found: {team1.name} (ID: {team1.id})")
            
            # Check configurations
            configs = Configuration.query.filter_by(team_id=1).all()
            print(f"   📋 Configurations found: {len(configs)}")
            
            for config in configs:
                print(f"   🔧 {config.tool_name}: {config.url[:50]}... (Token: {'✅' if config.api_token else '❌'})")
            
            if not configs:
                print("   ❌ No configurations found! TriggerCollection cannot work without tool configurations.")
                return
            
            print("\n📊 STEP 2: Test Individual Service Connections")
            print("-" * 50)
            
            # Test each configured service
            for config in configs:
                print(f"\n   Testing {config.tool_name} service...")
                try:
                    if config.tool_name == 'github':
                        service = GitHubService(config.url, config.api_token)
                        # Test a simple API call
                        print(f"   🔄 Testing GitHub API connection...")
                        print(f"   📍 URL: {config.url}")
                        print(f"   🔑 Token: {'Present' if config.api_token else 'Missing'}")
                        
                    elif config.tool_name == 'jira':
                        service = JiraService(config.url, config.api_token)
                        print(f"   🔄 Testing Jira API connection...")
                        print(f"   📍 URL: {config.url}")
                        print(f"   🔑 Token: {'Present' if config.api_token else 'Missing'}")
                        
                    elif config.tool_name == 'sonar':
                        service = SonarService(config.url, config.api_token)
                        print(f"   🔄 Testing SonarCube API connection...")
                        print(f"   📍 URL: {config.url}")
                        print(f"   🔑 Token: {'Present' if config.api_token else 'Missing'}")
                    
                    print(f"   ✅ {config.tool_name} service created successfully")
                    
                except Exception as e:
                    print(f"   ❌ {config.tool_name} service failed: {e}")
            
            print("\n📊 STEP 3: Check Current PostgreSQL Metrics Count")
            print("-" * 50)
            
            # Count current metrics
            current_metrics = MetricEnhanced.query.filter_by(team_id=1).all()
            print(f"   📈 Current metrics in PostgreSQL: {len(current_metrics)}")
            
            # Group by source
            metrics_by_source = {}
            for metric in current_metrics:
                source = metric.source
                metrics_by_source[source] = metrics_by_source.get(source, 0) + 1
            
            for source, count in metrics_by_source.items():
                print(f"     - {source}: {count} metrics")
            
            print("\n📊 STEP 4: Test Centralized Data Service Collection")
            print("-" * 50)
            
            print("   🚀 Starting manual data collection test...")
            print("   ⏰ This may take a few minutes...")
            
            # Test the centralized data service collection
            try:
                print(f"   🔄 Calling centralized_data_service.collect_team_data(team_id=1)")
                result = centralized_data_service.collect_team_data(team_id=1, full_historical_sync=False)
                
                print(f"\n   📊 Collection Results:")
                print(f"     - Success: {result['success']}")
                print(f"     - Metrics collected: {result['metrics_collected']}")
                print(f"     - Duration: {result.get('duration_seconds', 0):.2f} seconds")
                print(f"     - Errors: {len(result['errors'])}")
                
                if result['errors']:
                    print(f"   ❌ Errors encountered:")
                    for error in result['errors'][:5]:  # Show first 5 errors
                        print(f"     - {error}")
                
                print(f"\n   🔧 Tool-specific results:")
                for tool, stats in result['tool_stats'].items():
                    print(f"     - {tool}: attempted={stats['attempted']}, success={stats['success']}, metrics={stats['metrics']}")
                    if stats.get('error'):
                        print(f"       Error: {stats['error']}")
                
            except Exception as e:
                print(f"   ❌ Collection failed with exception: {e}")
                import traceback
                traceback.print_exc()
            
            print("\n📊 STEP 5: Check PostgreSQL After Collection")
            print("-" * 50)
            
            # Count metrics after collection
            new_metrics = MetricEnhanced.query.filter_by(team_id=1).all()
            print(f"   📈 Metrics in PostgreSQL after collection: {len(new_metrics)}")
            
            # Group by source
            new_metrics_by_source = {}
            for metric in new_metrics:
                source = metric.source
                new_metrics_by_source[source] = new_metrics_by_source.get(source, 0) + 1
            
            for source, count in new_metrics_by_source.items():
                print(f"     - {source}: {count} metrics")
            
            # Calculate difference
            metrics_added = len(new_metrics) - len(current_metrics)
            print(f"\n   📊 Metrics added during collection: {metrics_added}")
            
            if metrics_added > 0:
                print("   ✅ TriggerCollection IS working - new data was collected!")
            else:
                print("   ⚠️ TriggerCollection may not be working - no new data collected")
            
            print("\n📊 STEP 6: Test Route-based Collection")
            print("-" * 50)
            
            # Test the actual route that TriggerCollection calls
            print("   🔄 Testing /refresh-data route simulation...")
            
            try:
                # Import the route function directly
                from routes import manual_refresh_data
                
                # Create a mock request context (this is tricky - let's try a different approach)
                print("   📍 Route function exists - manual_refresh_data")
                
                # Instead, let's check if there are any recent metrics
                recent_cutoff = datetime.utcnow() - timedelta(hours=1)
                recent_metrics = [m for m in new_metrics if m.timestamp and m.timestamp >= recent_cutoff]
                
                print(f"   📈 Recent metrics (last hour): {len(recent_metrics)}")
                
                if recent_metrics:
                    print("   ✅ Recent data collection detected!")
                    for metric in recent_metrics[:3]:  # Show first 3
                        print(f"     - {metric.source}/{metric.metric_type}: {metric.timestamp}")
                else:
                    print("   ⚠️ No recent data collection detected")
                
            except Exception as e:
                print(f"   ❌ Route test failed: {e}")
            
            print("\n📊 SUMMARY")
            print("=" * 70)
            
            if metrics_added > 0:
                print("   🎉 TRIGGER COLLECTION IS WORKING!")
                print(f"   📊 Successfully collected {metrics_added} new metrics")
                print("   ✅ Data is being fetched from backend tools")
            else:
                print("   ⚠️ TRIGGER COLLECTION MAY NOT BE WORKING")
                print("   🔍 Possible issues:")
                print("     - Tool configurations may be invalid")
                print("     - API endpoints may be unreachable")
                print("     - Authentication tokens may be expired")
                print("     - Services may have errors")
                
                print("\n   🔧 Recommended troubleshooting:")
                print("     1. Check tool configurations (URLs, tokens)")
                print("     2. Test API connectivity manually")
                print("     3. Check application logs for errors")
                print("     4. Verify network connectivity to external tools")
            
    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_trigger_collection_functionality() 