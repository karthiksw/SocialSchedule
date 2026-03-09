#!/usr/bin/env python3
"""
Diagnose GitHub API connectivity issues causing 406 errors
"""

import sys
import os
import requests
import json

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def diagnose_github_api():
    """Diagnose specific GitHub API connectivity issues"""
    
    print("🔍 DIAGNOSING GITHUB API CONNECTIVITY ISSUES")
    print("=" * 70)
    
    try:
        from app import app
        from database_new import db
        from models_new import Configuration
        
        with app.app_context():
            print("\n📊 STEP 1: Check Current GitHub Configuration")
            print("-" * 50)
            
            config = Configuration.query.filter_by(team_id=1, tool_name='github').first()
            if not config:
                print("   ❌ No GitHub configuration found!")
                return
            
            print(f"   📍 Configured URL: {config.url}")
            print(f"   🔑 Token present: {'✅' if config.api_token else '❌'}")
            print(f"   🔑 Token length: {len(config.api_token) if config.api_token else 0} characters")
            print(f"   🔑 Token prefix: {config.api_token[:10] + '...' if config.api_token and len(config.api_token) > 10 else 'N/A'}")
            
            print("\n📊 STEP 2: Test Different API Endpoint Formats")
            print("-" * 50)
            
            base_url = config.url
            token = config.api_token
            
            # Test different URL formats for Enterprise GitHub
            test_urls = [
                base_url,
                f"{base_url}/api/v3",
                f"{base_url.replace('/girishlimaye', '')}/api/v3",
                "https://github.ibm.com/api/v3",
                "https://api.github.com"  # Public GitHub for comparison
            ]
            
            headers = {
                'Authorization': f'token {token}',
                'Accept': 'application/vnd.github.v3+json',
                'User-Agent': 'SocialSchedulePro-DataCollector'
            }
            
            for test_url in test_urls:
                print(f"\n   🔄 Testing: {test_url}")
                
                # Test root API endpoint
                try:
                    response = requests.get(test_url, headers=headers, timeout=10)
                    print(f"     Status: {response.status_code}")
                    print(f"     Headers: {dict(list(response.headers.items())[:3])}")
                    
                    if response.status_code == 200:
                        try:
                            data = response.json()
                            print(f"     ✅ Success! API version info available")
                            if 'current_user_url' in data:
                                print(f"     🔗 API endpoint verified: {data['current_user_url']}")
                        except:
                            print(f"     ✅ Success! (HTML response - web interface)")
                    elif response.status_code == 401:
                        print(f"     ❌ Authentication failed - token invalid")
                    elif response.status_code == 403:
                        print(f"     ❌ Forbidden - token lacks permissions")
                    elif response.status_code == 404:
                        print(f"     ❌ Not found - URL incorrect")
                    elif response.status_code == 406:
                        print(f"     ❌ Not acceptable - headers/format issue")
                    else:
                        print(f"     ⚠️ Unexpected status: {response.status_code}")
                        print(f"     Response: {response.text[:200]}...")
                        
                except requests.exceptions.Timeout:
                    print(f"     ❌ Timeout - network connectivity issue")
                except requests.exceptions.ConnectionError:
                    print(f"     ❌ Connection error - host unreachable")
                except Exception as e:
                    print(f"     ❌ Error: {e}")
            
            print("\n📊 STEP 3: Test Specific GitHub API Endpoints")
            print("-" * 50)
            
            # Use the most likely correct API URL
            api_base = "https://github.ibm.com/api/v3"
            
            test_endpoints = [
                f"{api_base}/user",
                f"{api_base}/repos/girishlimaye/repo1",
                f"{api_base}/repos/girishlimaye/repo1/commits",
                f"{api_base}/orgs/girishlimaye/repos"
            ]
            
            for endpoint in test_endpoints:
                print(f"\n   🔄 Testing endpoint: {endpoint}")
                try:
                    response = requests.get(endpoint, headers=headers, timeout=10)
                    print(f"     Status: {response.status_code}")
                    
                    if response.status_code == 200:
                        try:
                            data = response.json()
                            print(f"     ✅ Success! Data available")
                            if isinstance(data, list):
                                print(f"     📊 Items returned: {len(data)}")
                            elif isinstance(data, dict):
                                print(f"     📊 Response keys: {list(data.keys())[:5]}")
                        except:
                            print(f"     ✅ Success! (Non-JSON response)")
                    else:
                        print(f"     ❌ Failed: {response.status_code}")
                        try:
                            error_data = response.json()
                            print(f"     Error: {error_data.get('message', 'Unknown error')}")
                        except:
                            print(f"     Error: {response.text[:100]}...")
                            
                except Exception as e:
                    print(f"     ❌ Exception: {e}")
            
            print("\n📊 STEP 4: Test Authentication Methods")
            print("-" * 50)
            
            # Test different auth methods
            auth_methods = [
                ('Bearer token', {'Authorization': f'Bearer {token}'}),
                ('Token token', {'Authorization': f'token {token}'}),
                ('Basic auth', {'Authorization': f'Basic {token}'}),
                ('No auth', {})
            ]
            
            test_url = f"{api_base}/user"
            
            for auth_name, auth_headers in auth_methods:
                print(f"\n   🔄 Testing {auth_name}:")
                test_headers = {
                    'Accept': 'application/vnd.github.v3+json',
                    'User-Agent': 'SocialSchedulePro-DataCollector',
                    **auth_headers
                }
                
                try:
                    response = requests.get(test_url, headers=test_headers, timeout=10)
                    print(f"     Status: {response.status_code}")
                    
                    if response.status_code == 200:
                        print(f"     ✅ {auth_name} works!")
                    elif response.status_code == 401:
                        print(f"     ❌ {auth_name} - authentication failed")
                    elif response.status_code == 403:
                        print(f"     ❌ {auth_name} - forbidden")
                    elif response.status_code == 406:
                        print(f"     ❌ {auth_name} - not acceptable")
                    else:
                        print(f"     ⚠️ {auth_name} - status {response.status_code}")
                        
                except Exception as e:
                    print(f"     ❌ {auth_name} - error: {e}")
            
            print("\n📊 SUMMARY & RECOMMENDATIONS")
            print("=" * 70)
            
            print("   🔍 The issue is likely one of the following:")
            print("   1. ❌ Incorrect API URL - should be 'https://github.ibm.com/api/v3'")
            print("   2. ❌ Invalid authentication token")
            print("   3. ❌ Token lacks required permissions")
            print("   4. ❌ Enterprise GitHub requires different auth method")
            print("   5. ❌ Network/firewall blocking API access")
            
            print("\n   🔧 Recommended fixes:")
            print("   1. Update GitHub URL to: 'https://github.ibm.com/api/v3'")
            print("   2. Verify token is a valid Personal Access Token")
            print("   3. Ensure token has 'repo' and 'read:org' permissions")
            print("   4. Test API access from your network manually")
            print("   5. Contact IT about corporate firewall/proxy settings")
            
    except Exception as e:
        print(f"❌ Diagnostic failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    diagnose_github_api() 