#!/usr/bin/env python3
"""
Test script to verify metrics page load functionality
"""

import requests
import json
import time

def test_metrics_page_load():
    """Test the metrics page load functionality"""
    
    print("🧪 Testing Metrics Page Load Functionality")
    print("=" * 50)
    
    # Test 1: Check if the Flask app is running
    try:
        response = requests.get("http://localhost:5000/", timeout=5)
        if response.status_code == 200:
            print("✅ Flask application is running")
        else:
            print(f"❌ Flask application returned status {response.status_code}")
            return
    except requests.exceptions.RequestException as e:
        print(f"❌ Flask application is not running: {e}")
        print("💡 Please start the application with: python app.py")
        return
    
    # Test 2: Test the metrics API endpoint
    print("\n📊 Testing Metrics API Endpoint")
    print("-" * 30)
    
    try:
        # Test with 30 days filter (default)
        response = requests.post(
            "http://localhost:5000/api/refresh-postgres-data/1",
            json={"days": 30},
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ API endpoint is working correctly")
            print(f"📈 Found {data['metrics_summary']['total_metrics']} total metrics")
            print(f"🔗 GitHub: {data['metrics_summary']['github']['filtered']} metrics")
            print(f"📋 Jira: {data['metrics_summary']['jira']} metrics")
            print(f"🔍 Sonar: {data['metrics_summary']['sonar']} metrics")
            print(f"📅 Time period: {data['days_filter']} days")
            print(f"📁 Selected repositories: {', '.join(data['selected_repositories'])}")
            
            # Show sample GitHub metrics
            if data['data']['github_metrics']:
                print("\n📊 Sample GitHub Metrics:")
                for metric in data['data']['github_metrics'][:2]:  # Show first 2
                    print(f"  - {metric['metric_type']}: {metric['metric_name']}")
                    if metric['metric_type'] == 'pull_requests':
                        print(f"    Total PRs: {metric['value']['total_prs']}")
                    elif metric['metric_type'] == 'commits':
                        print(f"    Total Commits: {metric['value']['total_commits']}")
            
        else:
            print(f"❌ API endpoint returned status {response.status_code}")
            print(f"Response: {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Error testing API endpoint: {e}")
    
    # Test 3: Test different time periods
    print("\n⏰ Testing Different Time Periods")
    print("-" * 30)
    
    for days in [7, 14, 30, 60]:
        try:
            response = requests.post(
                "http://localhost:5000/api/refresh-postgres-data/1",
                json={"days": days},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ {days} days: {data['metrics_summary']['total_metrics']} metrics")
            else:
                print(f"❌ {days} days: Status {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ {days} days: Error {e}")
    
    print("\n🎯 Test Summary")
    print("=" * 50)
    print("✅ If all tests passed, the metrics page should:")
    print("   1. Load data automatically on page load")
    print("   2. Show a loading indicator while fetching data")
    print("   3. Display GitHub metrics in the repository table")
    print("   4. Allow filtering by different time periods")
    print("   5. Show refresh button functionality")
    print("\n🌐 Open http://localhost:5000/metrics in your browser to test the UI")

if __name__ == "__main__":
    test_metrics_page_load() 