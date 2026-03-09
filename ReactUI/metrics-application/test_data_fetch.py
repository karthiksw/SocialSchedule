#!/usr/bin/env python3
"""
Test Data Fetch Script (PostgreSQL-only)
==========================================
This script simulates the batch job functionality to test data fetching from configured tools.
It reads configurations from the database and attempts to fetch data from GitHub, Jira, and SonarCube.
Now uses PostgreSQL-only architecture without MongoDB dependencies.

Usage: python test_data_fetch.py
"""

import os
import sys
import json
import traceback
from datetime import datetime, timedelta

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def setup_app_context():
    """Set up Flask application context"""
    try:
        from app import app
        return app
    except Exception as e:
        print(f"❌ Failed to import app: {e}")
        print("Creating minimal Flask context...")
        from flask import Flask
        app = Flask(__name__)
        # Set up basic configuration
        from config import get_config
        config = get_config()
        app.config['SQLALCHEMY_DATABASE_URI'] = config['DATABASE_URL']
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        
        # Initialize database
        from database_new import db
        db.init_app(app)
        
        return app

def test_database_connections():
    """Test both PostgreSQL connections"""
    print("🔧 Testing database connections...")
    
    # Test PostgreSQL
    try:
        from database_new import db
        from github_model import Team
        
        team_count = Team.query.count()
        print(f"✅ PostgreSQL connected successfully - {team_count} teams found")
        return True
        
    except Exception as e:
        print(f"❌ PostgreSQL connection failed: {e}")
        return False

def test_postgresql_metrics_service():
    """Test PostgreSQL metrics service functionality"""
    print("\n🧪 Testing PostgreSQL metrics service...")
    
    try:
        from services.postgresql_metrics_service import postgresql_metrics_service
        
        # Test storing a sample metric
        test_metric_id = postgresql_metrics_service.store_metric(
            team_id=1,
            source='test',
            metric_type='connection_test',
            metric_name='test_metric',
            value={'test': True, 'timestamp': datetime.utcnow().isoformat()}
        )
        
        if test_metric_id:
            print(f"✅ PostgreSQL metrics service working - stored metric ID: {test_metric_id}")
            
            # Test retrieving metrics
            metrics = postgresql_metrics_service.get_team_metrics(team_id=1, source='test', days=1)
            print(f"✅ Retrieved {len(metrics)} test metrics")
            
            return True
        else:
            print("❌ Failed to store test metric")
            return False
            
    except Exception as e:
        print(f"❌ PostgreSQL metrics service test failed: {e}")
        return False

def get_team_configurations():
    """Get all teams and their tool configurations"""
    try:
        from github_model import Team, Configuration
        
        teams = Team.query.all()
        print(f"\n📋 Found {len(teams)} teams in database")
        
        team_configs = {}
        for team in teams:
            configs = Configuration.query.filter_by(team_id=team.id).all()
            team_configs[team.id] = {
                'team_name': team.name,
                'configs': {config.tool_name: config for config in configs}
            }
            
            if configs:
                print(f"   📊 {team.name}: {[config.tool_name for config in configs]}")
            else:
                print(f"   ⚠️ {team.name}: No configurations")
        
        return team_configs
        
    except Exception as e:
        print(f"❌ Error getting team configurations: {e}")
        return {}

def test_github_integration(config):
    """Test GitHub API integration"""
    print(f"\n🐙 Testing GitHub integration...")
    
    try:
        from services.github_service import GitHubService
        
        if not config.url or not config.api_token:
            print("⚠️ GitHub URL or token missing - skipping test")
            return False
        
        github_service = GitHubService(config.url, config.api_token)
        
        # Test API connection first
        test_response = github_service._make_api_request("/user")
        if test_response:
            user = test_response.get('login', 'Unknown')
            print(f"✅ GitHub API connected successfully as: {user}")
            
            # Test metrics fetching
            try:
                team_id = 1  # Use first team for testing
                github_service.fetch_metrics(team_id)
                print("✅ GitHub metrics fetch completed")
                return True
            except Exception as e:
                print(f"⚠️ GitHub metrics fetch had issues: {e}")
                return False
        else:
            print("❌ GitHub API connection failed")
            return False
            
    except Exception as e:
        print(f"❌ GitHub integration test failed: {e}")
        print(f"Details: {traceback.format_exc()}")
        return False

def test_jira_integration(config):
    """Test Jira API integration"""
    print(f"\n🎫 Testing Jira integration...")
    
    try:
        from services.jira_service import JiraService
        
        if not config.url or not config.api_token:
            print("⚠️ Jira URL or token missing - skipping test")
            return False
        
        jira_service = JiraService(config.url, config.api_token)
        
        # Test API connection
        try:
            team_id = 1  # Use first team for testing
            jira_service.fetch_metrics(team_id)
            print("✅ Jira metrics fetch completed")
            return True
        except Exception as e:
            print(f"⚠️ Jira integration had issues: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Jira integration test failed: {e}")
        return False

def test_sonar_integration(config):
    """Test SonarCube API integration"""
    print(f"\n📊 Testing SonarCube integration...")
    
    try:
        from services.sonar_service import SonarService
        
        if not config.url or not config.api_token:
            print("⚠️ SonarCube URL or token missing - skipping test")
            return False
        
        sonar_service = SonarService(config.url, config.api_token)
        
        # Test API connection
        try:
            team_id = 1  # Use first team for testing
            sonar_service.fetch_metrics(team_id)
            print("✅ SonarCube metrics fetch completed")
            return True
        except Exception as e:
            print(f"⚠️ SonarCube integration had issues: {e}")
            return False
            
    except Exception as e:
        print(f"❌ SonarCube integration test failed: {e}")
        return False

def verify_stored_metrics():
    """Verify that metrics were actually stored in PostgreSQL"""
    print(f"\n📊 Verifying stored metrics in PostgreSQL...")
    
    try:
        from services.postgresql_metrics_service import postgresql_metrics_service
        from github_model import Team
        
        teams = Team.query.all()
        
        total_metrics = 0
        for team in teams:
            # Get metrics from last 7 days
            team_metrics = postgresql_metrics_service.get_team_metrics(
                team_id=team.id, 
                days=7
            )
            
            if team_metrics:
                print(f"   📈 {team.name}: {len(team_metrics)} metrics found")
                
                # Show breakdown by source
                sources = {}
                for metric in team_metrics:
                    source = metric.get('source', 'unknown')
                    sources[source] = sources.get(source, 0) + 1
                
                for source, count in sources.items():
                    print(f"      - {source}: {count} metrics")
                    
                total_metrics += len(team_metrics)
            else:
                print(f"   ⚠️ {team.name}: No metrics found")
        
        print(f"\n📊 Total metrics across all teams: {total_metrics}")
        
        if total_metrics > 0:
            # Test metrics summary functionality
            summary = postgresql_metrics_service.get_metrics_summary(teams[0].id, days=7)
            print(f"📋 Sample metrics summary for {teams[0].name}: {len(summary)} sources")
            for source, data in summary.items():
                print(f"   - {source}: {data.get('total_records', 0)} records")
        
        return total_metrics > 0
        
    except Exception as e:
        print(f"❌ Error verifying stored metrics: {e}")
        return False

def run_batch_simulation():
    """Simulate the batch job functionality"""
    print(f"\n🔄 Running batch job simulation...")
    
    app = setup_app_context()
    if not app:
        print("❌ Failed to set up application context")
        return False
    
    with app.app_context():
        # Test database connections
        if not test_database_connections():
            print("❌ Database connection tests failed")
            return False
        
        # Test PostgreSQL metrics service
        if not test_postgresql_metrics_service():
            print("❌ PostgreSQL metrics service test failed")
            return False
        
        # Get team configurations
        team_configs = get_team_configurations()
        
        if not team_configs:
            print("❌ No team configurations found")
            return False
        
        # Test integrations for each team
        success_count = 0
        total_tests = 0
        
        for team_id, team_data in team_configs.items():
            team_name = team_data['team_name']
            configs = team_data['configs']
            
            print(f"\n🎯 Testing integrations for team: {team_name}")
            
            # Test GitHub
            if 'github' in configs:
                total_tests += 1
                if test_github_integration(configs['github']):
                    success_count += 1
            
            # Test Jira
            if 'jira' in configs:
                total_tests += 1
                if test_jira_integration(configs['jira']):
                    success_count += 1
            
            # Test SonarCube
            if 'sonar' in configs:
                total_tests += 1
                if test_sonar_integration(configs['sonar']):
                    success_count += 1
        
        # Verify stored metrics
        metrics_verified = verify_stored_metrics()
        
        # Print final summary
        print(f"\n" + "="*60)
        print(f"🎯 BATCH JOB SIMULATION RESULTS (PostgreSQL-only)")
        print(f"="*60)
        print(f"✅ Successful integrations: {success_count}/{total_tests}")
        print(f"📊 Metrics verification: {'✅ PASS' if metrics_verified else '❌ FAIL'}")
        
        if success_count == total_tests and metrics_verified:
            print(f"🎉 ALL TESTS PASSED! PostgreSQL-only architecture is working perfectly.")
        elif success_count > 0:
            print(f"⚠️ PARTIAL SUCCESS - Some integrations working")
        else:
            print(f"❌ ALL TESTS FAILED - Check configurations and connectivity")
        
        return success_count > 0

if __name__ == "__main__":
    print("🧪 Performance Insights Data Fetch Test (PostgreSQL-only)")
    print("="*70)
    print("This script tests the PostgreSQL-only batch job functionality")
    print("without any MongoDB dependencies.")
    print()
    
    try:
        success = run_batch_simulation()
        if success:
            print("\n✅ Test completed with some successes")
            print("\n💡 Next steps:")
            print("   1. Check metrics in the web dashboard: http://localhost:5000/metrics")  # Keep as-is for test script
            print("   2. Run the actual application: python app.py")
            print("   3. Configure any missing tool integrations")
        else:
            print("\n❌ Test completed with failures")
            print("\n💡 Troubleshooting:")
            print("   1. Check PostgreSQL connection in config.py")
            print("   2. Verify tool configurations (GitHub, Jira, SonarCube)")
            print("   3. Check API tokens and URLs")
            print("   4. Run 'python config.py' to test configuration")
        
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Test failed with unexpected error: {e}")
        print(f"Details: {traceback.format_exc()}") 