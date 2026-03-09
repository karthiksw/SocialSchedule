import requests
import json
from datetime import datetime
from database_new import db, init_app
from models_new import TeamConfiguration, Team
from services.github_service import GitHubService
from services.jira_service import JiraService
from services.sonar_service import SonarService
from flask import Flask

def test_api_406_fixes():
    """Test all API endpoints to ensure 406 errors are resolved"""
    print("🧪 TESTING API 406 FIXES")
    print("=" * 60)
    
    # Initialize Flask app for database context
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:password@localhost:5432/performance_insights'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    init_app(app)
    
    with app.app_context():
        # Get test teams with configurations
        teams = Team.query.limit(3).all()
        
        for team in teams:
            print(f"\n🔍 Testing Team {team.id}: {team.name}")
            print("-" * 40)
            
            config = TeamConfiguration.query.filter_by(team_id=team.id).first()
            if not config:
                print(f"❌ No configuration found for team {team.id}")
                continue
            
            # Test GitHub API
            if config.github_url and config.github_token:
                print(f"\n📱 Testing GitHub API")
                test_github_api(team.id, config.github_url, config.github_token)
            
            # Test Jira API
            if config.jira_url and config.jira_token:
                print(f"\n📋 Testing Jira API")
                test_jira_api(team.id, config.jira_url, config.jira_token)
            
            # Test SonarCube API
            if config.sonar_url and config.sonar_token:
                print(f"\n🔍 Testing SonarCube API")
                test_sonar_api(team.id, config.sonar_url, config.sonar_token)

def test_github_api(team_id, github_url, github_token):
    """Test GitHub API with new headers and URL validation"""
    try:
        # Initialize service with fixes
        service = GitHubService(github_url, github_token)
        print(f"✅ GitHub URL fixed: {service.base_url}")
        print(f"✅ Headers applied: {list(service.headers.keys())}")
        
        # Test basic API connectivity
        test_url = f"{service.base_url}/rate_limit"
        print(f"🔗 Testing endpoint: {test_url}")
        
        response = service._make_robust_request(test_url)
        print(f"📊 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            rate_limit = response.json()
            print(f"✅ GitHub API working! Rate limit: {rate_limit.get('rate', {}).get('remaining', 'unknown')}/{rate_limit.get('rate', {}).get('limit', 'unknown')}")
        elif response.status_code == 401:
            print(f"🔑 Authentication issue - token may be invalid/expired")
        elif response.status_code == 406:
            print(f"❌ 406 error still occurring - need further header adjustments")
        else:
            print(f"⚠️ Unexpected status: {response.status_code}")
        
        # Test repositories endpoint
        try:
            repos = service.get_repositories()
            print(f"✅ Repository fetch working! Found {len(repos)} repositories")
        except Exception as e:
            print(f"❌ Repository fetch failed: {e}")
        
    except Exception as e:
        print(f"❌ GitHub service initialization failed: {e}")

def test_jira_api(team_id, jira_url, jira_token):
    """Test Jira API with new headers and URL validation"""
    try:
        # Initialize service with fixes
        service = JiraService(jira_url, jira_token)
        print(f"✅ Jira URL fixed: {service.base_url}")
        print(f"✅ Headers applied: {list(service.headers.keys())}")
        
        # Test basic API connectivity
        test_url = f"{service.base_url}/myself"
        print(f"🔗 Testing endpoint: {test_url}")
        
        response = service._make_robust_request(test_url)
        print(f"📊 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            user_info = response.json()
            print(f"✅ Jira API working! User: {user_info.get('displayName', 'Unknown')}")
        elif response.status_code == 401:
            print(f"🔑 Authentication issue - token may be invalid")
        elif response.status_code == 406:
            print(f"❌ 406 error still occurring - need further header adjustments")
        else:
            print(f"⚠️ Unexpected status: {response.status_code}")
        
        # Test search endpoint
        try:
            search_result = service._search_issues('issuetype = Bug', fields=['key', 'summary'])
            if search_result:
                print(f"✅ Search working! Found {search_result.get('total', 0)} issues")
            else:
                print(f"⚠️ Search returned no results")
        except Exception as e:
            print(f"❌ Search failed: {e}")
        
    except Exception as e:
        print(f"❌ Jira service initialization failed: {e}")

def test_sonar_api(team_id, sonar_url, sonar_token):
    """Test SonarCube API with new headers and URL validation"""
    try:
        # Initialize service with fixes
        service = SonarService(sonar_url, sonar_token)
        print(f"✅ SonarCube URL fixed: {service.base_url}")
        print(f"✅ Headers applied: {list(service.headers.keys())}")
        
        # Test basic API connectivity
        test_url = f"{service.base_url}/system/status"
        print(f"🔗 Testing endpoint: {test_url}")
        
        response = service._make_robust_request(test_url)
        print(f"📊 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            status_info = response.json()
            print(f"✅ SonarCube API working! Status: {status_info.get('status', 'Unknown')}")
        elif response.status_code == 401:
            print(f"🔑 Authentication issue - token may be invalid")
        elif response.status_code == 406:
            print(f"❌ 406 error still occurring - need further header adjustments")
        else:
            print(f"⚠️ Unexpected status: {response.status_code}")
        
        # Test projects endpoint
        try:
            projects = service._get_projects()
            print(f"✅ Projects fetch working! Found {len(projects)} projects")
        except Exception as e:
            print(f"❌ Projects fetch failed: {e}")
        
    except Exception as e:
        print(f"❌ SonarCube service initialization failed: {e}")

def test_data_collection_end_to_end():
    """Test end-to-end data collection with 406 fixes"""
    print(f"\n🔄 TESTING END-TO-END DATA COLLECTION")
    print("=" * 50)
    
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:password@localhost:5432/performance_insights'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    init_app(app)
    
    with app.app_context():
        # Test API trigger endpoints
        base_url = "http://localhost:5000"
        
        # Test full sync trigger
        print(f"\n📡 Testing Full Sync API Trigger")
        try:
            response = requests.post(f"{base_url}/api/trigger-full-sync", timeout=10)
            print(f"Full Sync Response: {response.status_code}")
            if response.status_code == 200:
                print(f"✅ Full sync triggered successfully")
            else:
                print(f"⚠️ Full sync response: {response.text}")
        except Exception as e:
            print(f"❌ Full sync API failed: {e}")
        
        # Test incremental sync trigger
        print(f"\n📡 Testing Incremental Sync API Trigger")
        try:
            response = requests.post(f"{base_url}/api/trigger-incremental-sync", timeout=10)
            print(f"Incremental Sync Response: {response.status_code}")
            if response.status_code == 200:
                print(f"✅ Incremental sync triggered successfully")
            else:
                print(f"⚠️ Incremental sync response: {response.text}")
        except Exception as e:
            print(f"❌ Incremental sync API failed: {e}")

def print_summary_report():
    """Print a summary report of the fixes applied"""
    print(f"\n📋 SUMMARY OF 406 ERROR FIXES APPLIED")
    print("=" * 60)
    
    fixes = [
        "✅ GitHub Service Updates:",
        "   - URL validation and auto-correction to API endpoints",
        "   - Proper GitHub API headers with version specification",
        "   - Automatic 406 error handling with fallback headers",
        "   - Robust request method with retry logic",
        "",
        "✅ Jira Service Updates:",
        "   - URL validation and auto-correction to REST API endpoints",
        "   - Modern Bearer token authentication with Basic auth fallback",
        "   - Proper content negotiation headers",
        "   - Automatic 406 error handling",
        "",
        "✅ SonarCube Service Updates:",
        "   - URL validation and auto-correction to API endpoints",
        "   - Proper Accept headers and User-Agent",
        "   - Bearer token with Basic auth fallback",
        "   - Automatic 406 error handling",
        "",
        "✅ All services now include:",
        "   - User-Agent headers for proper identification",
        "   - Correct Accept headers for content negotiation",
        "   - Automatic URL correction for common mistakes",
        "   - Fallback authentication methods",
        "   - Robust error handling and retry logic"
    ]
    
    for fix in fixes:
        print(fix)

if __name__ == "__main__":
    print_summary_report()
    test_api_406_fixes()
    test_data_collection_end_to_end()
    
    print(f"\n🎉 API 406 FIXES TESTING COMPLETED!")
    print("=" * 50)
    print("If you see any remaining 406 errors, they should now automatically")
    print("retry with fallback headers. Check the detailed output above.") 