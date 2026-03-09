#!/usr/bin/env python3
"""
Debug script to test GitHub API configuration and identify issues
"""
import requests
from database import db
from models_new import Configuration
from app import create_app

def debug_github_config():
    """Debug the GitHub configuration and API calls"""
    app = create_app()
    
    with app.app_context():
        # Get GitHub configurations
        configs = Configuration.query.filter_by(tool_name='github').all()
        
        if not configs:
            print("❌ No GitHub configurations found")
            return
        
        for config in configs:
            print(f"\n=== Team {config.team_id} GitHub Configuration ===")
            print(f"URL: {config.url}")
            print(f"Token: {config.api_token[:10]}... (length: {len(config.api_token)})")
            
            # Test API construction logic
            base_url = config.url.rstrip('/')
            url_parts = base_url.split('/')
            print(f"URL parts: {url_parts}")
            
            # Determine correct API URL
            if 'github.ibm.com' in base_url:
                if len(url_parts) >= 4 and url_parts[-1]:
                    org = url_parts[-1]
                    base_domain = f"{url_parts[0]}//{url_parts[2]}"
                    api_url = f'{base_domain}/api/v3/orgs/{org}/repos'
                    print(f"Enterprise GitHub detected")
                    print(f"Organization: {org}")
                    print(f"Base domain: {base_domain}")
                    print(f"API URL: {api_url}")
                else:
                    print("❌ Invalid enterprise GitHub URL - missing organization")
                    continue
            else:
                print("❌ Unexpected URL format")
                continue
            
            # Test API call
            headers = {
                'Authorization': f'token {config.api_token}',
                'Accept': 'application/vnd.github.v3+json'
            }
            
            print(f"\n🔍 Testing API call...")
            print(f"URL: {api_url}")
            print(f"Headers: {dict(headers)}")
            
            try:
                response = requests.get(api_url, headers=headers, timeout=10, verify=False)
                print(f"Status Code: {response.status_code}")
                
                if response.status_code == 200:
                    repos = response.json()
                    print(f"✅ Success! Found {len(repos)} repositories")
                    if repos:
                        print(f"First repo: {repos[0].get('name', 'Unknown')}")
                elif response.status_code == 401:
                    print(f"❌ Authentication failed - invalid token")
                elif response.status_code == 404:
                    print(f"❌ Not found - check organization name and token permissions")
                elif response.status_code == 406:
                    print(f"❌ Not acceptable - API endpoint or headers issue")
                    print(f"Response: {response.text[:500]}")
                else:
                    print(f"❌ Unexpected status: {response.status_code}")
                    print(f"Response: {response.text[:500]}")
                    
            except requests.exceptions.RequestException as e:
                print(f"❌ Request failed: {e}")

if __name__ == "__main__":
    debug_github_config() 