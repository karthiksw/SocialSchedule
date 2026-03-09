#!/usr/bin/env python3
"""
Comprehensive GitHub Data Collection Fix
"""

import sys
import os
import requests
from datetime import datetime

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def fix_github_data_collection():
    """Diagnose and fix GitHub data collection issues"""
    
    print("🔧 GITHUB DATA COLLECTION DIAGNOSIS & FIX")
    print("=" * 60)
    
    try:
        from database_new import create_app
        from models_new import Configuration, Team, Repository, MetricEnhanced
        
        app = create_app()
        
        with app.app_context():
            # Check teams and configurations
            teams = Team.query.all()
            github_configs = Configuration.query.filter_by(tool_name='github').all()
            
            print(f"📊 Found {len(teams)} teams and {len(github_configs)} GitHub configurations")
            
            if not github_configs:
                print("\n❌ PROBLEM: No GitHub configurations found!")
                print("   🔧 SOLUTION: Go to http://localhost:5000/teams and add GitHub configuration")
                return
            
            for config in github_configs:
                team = Team.query.get(config.team_id)
                print(f"\n🔍 Checking Team {config.team_id}: {team.name if team else 'Unknown'}")
                print(f"   URL: {config.url}")
                print(f"   Token: {'✅ Present' if config.api_token else '❌ Missing'}")
                
                if not config.api_token:
                    print("   ❌ PROBLEM: No API token configured!")
                    continue
                
                # Test API connectivity
                print(f"   🔄 Testing API connectivity...")
                
                # Fix URL format if needed
                if 'github.ibm.com' in config.url and '/api/v3' not in config.url:
                    correct_url = "https://github.ibm.com/api/v3"
                    print(f"   🔧 Fixing URL: {config.url} → {correct_url}")
                    config.url = correct_url
                    db.session.commit()
                
                # Test API call
                test_url = f"{config.url}/user"
                headers = {
                    'Authorization': f'token {config.api_token}',
                    'Accept': 'application/vnd.github.v3+json',
                    'User-Agent': 'SocialSchedulePro-DataCollector'
                }
                
                try:
                    response = requests.get(test_url, headers=headers, timeout=10, verify=False)
                    
                    if response.status_code == 200:
                        user_data = response.json()
                        username = user_data.get('login', 'Unknown')
                        print(f"   ✅ API Working! Connected as: {username}")
                        
                        # Check repositories for this team
                        repositories = Repository.query.filter_by(team_id=config.team_id).all()
                        selected_repos = [r for r in repositories if r.selected]
                        
                        print(f"   📁 Repositories: {len(repositories)} total, {len(selected_repos)} selected")
                        
                        if not repositories:
                            print("   ❌ PROBLEM: No repositories found!")
                            print("   🔧 SOLUTION: Fetch repositories using GitHub service")
                            
                            # Try to fetch repositories
                            try:
                                from services.github_service import GitHubService
                                github_service = GitHubService(config.url, config.api_token)
                                repos = github_service.get_repositories()
                                print(f"   ✅ Fetched {len(repos)} repositories from API")
                                
                                # Store repositories in database
                                for repo_data in repos:
                                    existing_repo = Repository.query.filter_by(
                                        team_id=config.team_id, 
                                        name=repo_data['name']
                                    ).first()
                                    
                                    if not existing_repo:
                                        new_repo = Repository(
                                            team_id=config.team_id,
                                            name=repo_data['name'],
                                            url=repo_data['url'],
                                            selected=False  # Default to not selected
                                        )
                                        db.session.add(new_repo)
                                
                                db.session.commit()
                                print(f"   💾 Saved repositories to database")
                                
                            except Exception as e:
                                print(f"   ❌ Failed to fetch repositories: {e}")
                        
                        elif not selected_repos:
                            print("   ❌ PROBLEM: No repositories selected for data collection!")
                            print("   🔧 SOLUTION: Go to http://localhost:5000/teams and select repositories")
                        
                        else:
                            print("   ✅ Configuration looks good!")
                            
                            # Check if metrics exist
                            metrics = MetricEnhanced.query.filter_by(
                                team_id=config.team_id, 
                                source='github'
                            ).order_by(MetricEnhanced.timestamp.desc()).limit(5).all()
                            
                            print(f"   📊 Recent metrics: {len(metrics)}")
                            
                            if not metrics:
                                print("   ❌ PROBLEM: No metrics collected yet!")
                                print("   🔧 SOLUTION: Trigger data collection")
                                
                                # Try to trigger data collection
                                try:
                                    from services.github_service import GitHubService
                                    github_service = GitHubService(config.url, config.api_token)
                                    github_service.fetch_metrics(config.team_id)
                                    print("   ✅ Data collection triggered successfully!")
                                except Exception as e:
                                    print(f"   ❌ Data collection failed: {e}")
                            else:
                                latest_metric = metrics[0]
                                print(f"   ✅ Latest metric: {latest_metric.metric_name} ({latest_metric.timestamp})")
                    
                    elif response.status_code == 401:
                        print("   ❌ PROBLEM: Authentication failed - Invalid token!")
                        print("   🔧 SOLUTION: Generate new Personal Access Token")
                        print("      1. Go to: https://github.ibm.com/settings/tokens")
                        print("      2. Generate new token with 'repo' and 'read:org' permissions")
                        print("      3. Update token in application")
                    
                    elif response.status_code == 403:
                        print("   ❌ PROBLEM: Forbidden - Insufficient permissions!")
                        print("   🔧 SOLUTION: Check token permissions or contact admin")
                    
                    elif response.status_code == 404:
                        print("   ❌ PROBLEM: API endpoint not found!")
                        print("   🔧 SOLUTION: Verify GitHub URL format")
                    
                    else:
                        print(f"   ❌ PROBLEM: Unexpected API response: {response.status_code}")
                        print(f"      Response: {response.text[:200]}")
                
                except requests.exceptions.ConnectionError:
                    print("   ❌ PROBLEM: Cannot connect to GitHub API!")
                    print("   🔧 SOLUTION: Check network connectivity or firewall")
                
                except Exception as e:
                    print(f"   ❌ PROBLEM: API test failed: {e}")
            
            print(f"\n🎯 NEXT STEPS:")
            print("=" * 40)
            print("1. Fix any token issues identified above")
            print("2. Select repositories for data collection")
            print("3. Trigger data collection via web interface")
            print("4. Check dashboard for updated metrics")
            
    except Exception as e:
        print(f"❌ Script failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    fix_github_data_collection() 