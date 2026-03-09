import requests
import urllib3

def test_github_api():
    """Test GitHub API access with the provided token"""
    token = "6bb2533c6bc036e18cbf4fc4ad4c955c483c2d77"
    base_url = 'https://github.ibm.com/api/v3'
    headers = {
        'Accept': 'application/vnd.github.v3+json',
        'Authorization': f'token {token}'
    }
    
    print(f"\n🔍 Testing GitHub Enterprise API access...")
    print(f"Base URL: {base_url}")
    
    try:
        # First test the user endpoint
        user_response = requests.get(
            f"{base_url}/user",
            headers=headers,
            verify=False
        )
        
        if user_response.status_code == 200:
            user_data = user_response.json()
            print(f"✅ Successfully authenticated as: {user_data.get('login')}")
        else:
            print(f"❌ Authentication failed: {user_response.status_code}")
            print(f"Error: {user_response.text}")
            return
        
        # Test repository access
        print("\n🔍 Fetching repositories...")
        repo_response = requests.get(
            f"{base_url}/user/repos",
            headers=headers,
            params={'per_page': 100, 'sort': 'updated'},
            verify=False
        )
        
        if repo_response.status_code == 200:
            repos = repo_response.json()
            print(f"✅ Successfully found {len(repos)} repositories")
            
            if repos:
                print("\nFirst 5 repositories:")
                for repo in repos[:5]:
                    print(f"- {repo['name']} ({repo['html_url']})")
            else:
                print("⚠️ No repositories found. This could mean:")
                print("  1. The token doesn't have access to any repositories")
                print("  2. The user account has no repositories")
        else:
            print(f"❌ Failed to fetch repositories: {repo_response.status_code}")
            print(f"Error: {repo_response.text}")
            
    except Exception as e:
        print(f"❌ Error testing GitHub API: {str(e)}")

if __name__ == '__main__':
    print("GitHub Enterprise API Test Script")
    print("=" * 50)
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    test_github_api() 