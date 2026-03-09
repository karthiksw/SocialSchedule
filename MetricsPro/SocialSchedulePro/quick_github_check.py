#!/usr/bin/env python3
"""
Quick GitHub configuration check
"""

import sys
import os

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("🔍 CHECKING GITHUB CONFIGURATION")
print("=" * 50)

try:
    from database_new import create_app
    from models_new import Configuration, Team, Repository, MetricEnhanced
    import requests
    
    app = create_app()
    
    with app.app_context():
        # Check teams
        teams = Team.query.all()
        print(f"📊 Teams found: {len(teams)}")
        for team in teams:
            print(f"   - Team {team.id}: {team.name}")
        
        # Check GitHub configurations  
        github_configs = Configuration.query.filter_by(tool_name='github').all()
        print(f"\n🐙 GitHub configurations: {len(github_configs)}")
        
        for config in github_configs:
            print(f"\n   Team {config.team_id}:")
            print(f"   URL: {config.url}")
            print(f"   Token: {'Present' if config.api_token else 'MISSING'}")
            
            if config.api_token:
                print(f"   Token length: {len(config.api_token)} chars")
                print(f"   Token preview: {config.api_token[:10]}...")
                
                # Quick API test
                test_url = "https://github.ibm.com/api/v3/user"
                headers = {
                    'Authorization': f'token {config.api_token}',
                    'Accept': 'application/vnd.github.v3+json'
                }
                
                try:
                    response = requests.get(test_url, headers=headers, timeout=10, verify=False)
                    print(f"   API Test: Status {response.status_code}")
                    
                    if response.status_code == 200:
                        user_data = response.json()
                        print(f"   ✅ API Working! User: {user_data.get('login', 'Unknown')}")
                    elif response.status_code == 401:
                        print(f"   ❌ Authentication failed - token invalid")
                    elif response.status_code == 403:
                        print(f"   ❌ Forbidden - insufficient permissions")
                    elif response.status_code == 406:
                        print(f"   ❌ Not acceptable - header issue")
                    else:
                        print(f"   ⚠️ Unexpected response: {response.text[:100]}")
                        
                except Exception as e:
                    print(f"   ❌ API test failed: {e}")
        
        # Check repositories
        repositories = Repository.query.all()
        print(f"\n📁 Repositories: {len(repositories)}")
        
        for repo in repositories[:5]:  # Show first 5
            print(f"   - {repo.name} (Team {repo.team_id}, Selected: {repo.selected})")
        
        # Check recent metrics
        metrics = MetricEnhanced.query.filter_by(source='github').order_by(MetricEnhanced.timestamp.desc()).limit(5).all()
        print(f"\n📊 Recent GitHub metrics: {len(metrics)}")
        
        for metric in metrics:
            print(f"   - {metric.metric_name} (Team {metric.team_id}, {metric.timestamp})")
        
        # Check if any data collection is actually happening
        print(f"\n🔍 DIAGNOSIS:")
        
        if not github_configs:
            print("   ❌ No GitHub configurations found!")
        elif not any(c.api_token for c in github_configs):
            print("   ❌ No API tokens configured!")
        elif not repositories:
            print("   ❌ No repositories found - need to fetch them first!")
        elif not any(r.selected for r in repositories):
            print("   ❌ No repositories selected for data collection!")
        elif not metrics:
            print("   ❌ No metrics collected yet - data collection not running!")
        else:
            print("   ✅ Configuration looks good - check logs for errors")

except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc() 