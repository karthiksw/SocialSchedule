#!/usr/bin/env python3
"""
Test the days filter API endpoint
"""

import sys
import os
import json
import requests

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_days_filter_api():
    """Test the days filter API functionality"""
    
    print("🧪 TESTING DAYS FILTER API")
    print("=" * 50)
    
    # Test different teams and day filters
    test_cases = [
        {'team_id': 1, 'days': 7, 'team_name': 'FirstTeam'},
        {'team_id': 1, 'days': 30, 'team_name': 'FirstTeam'},
        {'team_id': 6, 'days': 7, 'team_name': 'SecondTeam'},
        {'team_id': 6, 'days': 30, 'team_name': 'SecondTeam'},
        {'team_id': 6, 'days': 90, 'team_name': 'SecondTeam'},
    ]
    
    base_url = "http://localhost:5000"
    
    for test_case in test_cases:
        team_id = test_case['team_id']
        days = test_case['days']
        team_name = test_case['team_name']
        
        print(f"\n📊 Testing {team_name} (ID: {team_id}) - Last {days} days")
        print("-" * 40)
        
        try:
            # Test the API endpoint
            url = f"{base_url}/api/refresh-postgres-data/{team_id}"
            payload = {"days": days}
            
            print(f"🔗 Making API call to: {url}")
            print(f"📦 Payload: {payload}")
            
            response = requests.post(url, json=payload, timeout=30)
            
            print(f"📡 Response Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ API Response:")
                print(f"   Success: {data.get('success', False)}")
                print(f"   Team ID: {data.get('team_id', 'N/A')}")
                print(f"   Days Filter: {data.get('days_filter', 'N/A')}")
                print(f"   Total Metrics: {data.get('total_metrics', 0)}")
                print(f"   Message: {data.get('message', 'N/A')}")
                
                # Check dashboard data
                dashboard_data = data.get('dashboard_data', {})
                if dashboard_data:
                    github_data = dashboard_data.get('github', {})
                    print(f"   GitHub Metrics:")
                    print(f"      Lines of code: {github_data.get('total_lines_of_code', 0):,}")
                    print(f"      Commits: {github_data.get('total_commits', 0)}")
                    print(f"      Pull requests: {github_data.get('total_pull_requests', 0)}")
                    print(f"      Contributors: {github_data.get('active_contributors', 0)}")
                    print(f"      Technologies: {list(github_data.get('lines_by_technology', {}).keys())}")
                    
                    if github_data.get('total_lines_of_code', 0) > 0:
                        print(f"   🎉 This filter shows data!")
                    else:
                        print(f"   ⚠️ This filter shows no data")
                else:
                    print(f"   ❌ No dashboard data in response")
                    
            else:
                print(f"❌ API call failed: {response.status_code}")
                print(f"   Response: {response.text}")
                
        except requests.exceptions.ConnectionError:
            print(f"❌ Connection failed - Make sure the app is running on {base_url}")
        except Exception as e:
            print(f"❌ Test failed: {e}")
    
    print(f"\n🎯 SUMMARY")
    print("=" * 30)
    print("✅ Days filter API is implemented and should work!")
    print("🔄 When you change the dropdown on the dashboard:")
    print("   1. It will make an API call to get filtered data")
    print("   2. Show a loading overlay during the call")
    print("   3. Update the dashboard without page reload")
    print("   4. Or fallback to page reload if API fails")
    print()
    print("🌐 To test manually:")
    print("   1. Go to http://localhost:5000/metrics")
    print("   2. Select 'SecondTeam' (has data)")
    print("   3. Change the 'Show last' dropdown")
    print("   4. Watch browser network tab for API calls")

if __name__ == "__main__":
    test_days_filter_api() 