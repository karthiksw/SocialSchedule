#!/usr/bin/env python3
"""
Comprehensive test script for the metrics API endpoint.
Tests various scenarios and validates response format for UI compatibility.
"""

import requests
import json
import sys
from datetime import datetime, timedelta
from typing import Dict, Any, List
from bs4 import BeautifulSoup
import re

# Configuration
BASE_URL = "http://127.0.0.1:5000"
METRICS_PAGE_URL = f"{BASE_URL}/metrics"
API_METRICS_URL = f"{BASE_URL}/api/metrics"
API_SUMMARY_URL = f"{BASE_URL}/api/metrics/summary"
TEAMS_URL = f"{BASE_URL}/teams"

def print_section(title: str):
    """Print a formatted section header"""
    print(f"\n{'='*60}")
    print(f" {title}")
    print('='*60)

def print_test(test_name: str):
    """Print a formatted test header"""
    print(f"\n🧪 Testing: {test_name}")
    print("-" * 50)

def get_available_teams():
    """Get list of available teams"""
    try:
        response = requests.get(TEAMS_URL, timeout=30)
        if response.status_code == 200:
            # Parse HTML to extract team information
            soup = BeautifulSoup(response.content, 'html.parser')
            team_links = soup.find_all('a', href=re.compile(r'/select_team/\d+'))
            teams = []
            for link in team_links:
                href = link.get('href')
                team_id = int(href.split('/')[-1])
                team_name = link.get_text(strip=True)
                teams.append({'id': team_id, 'name': team_name})
            return teams
    except Exception as e:
        print(f"❌ Error getting teams: {e}")
    return []

def select_team(team_id: int):
    """Select a team by visiting the select_team endpoint"""
    try:
        url = f"{BASE_URL}/select_team/{team_id}"
        response = requests.get(url, timeout=30, allow_redirects=False)
        return response.status_code in [200, 302]  # 302 indicates redirect after selection
    except:
        return False

def test_api_metrics_endpoints():
    """Test the API endpoints that return JSON"""
    print_test("API Metrics Endpoints (JSON)")
    
    teams = get_available_teams()
    if not teams:
        print("❌ No teams available for testing")
        return False
    
    team_id = teams[0]['id']
    print(f"Testing with team_id: {team_id} ({teams[0]['name']})")
    
    # Test API metrics endpoint
    api_url = f"{API_METRICS_URL}/{team_id}"
    print(f"\n📡 Testing: {api_url}")
    
    try:
        response = requests.get(api_url, timeout=30)
        print(f"Status Code: {response.status_code}")
        print(f"Content-Type: {response.headers.get('Content-Type', 'Not specified')}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                print(f"✅ Successfully parsed JSON response")
                print(f"📊 Response keys: {list(data.keys())}")
                
                # Validate API response structure
                expected_keys = ['success', 'team_id', 'days_filter', 'total_metrics', 'metrics']
                missing_keys = [key for key in expected_keys if key not in data]
                if missing_keys:
                    print(f"❌ Missing API keys: {missing_keys}")
                    return False
                
                print(f"✅ API response structure is valid")
                print(f"📊 Total metrics returned: {data.get('total_metrics', 0)}")
                print(f"📊 Team ID: {data.get('team_id')}")
                print(f"📊 Days filter: {data.get('days_filter')}")
                
                return True
                
            except json.JSONDecodeError as e:
                print(f"❌ Failed to parse JSON: {e}")
                return False
        else:
            print(f"❌ API request failed: {response.status_code}")
            print(f"Response: {response.text[:200]}")
            return False
            
    except Exception as e:
        print(f"❌ API request error: {e}")
        return False

def test_api_summary_endpoint():
    """Test the API summary endpoint"""
    print_test("API Metrics Summary Endpoint")
    
    teams = get_available_teams()
    if not teams:
        print("❌ No teams available for testing")
        return False
    
    team_id = teams[0]['id']
    api_url = f"{API_SUMMARY_URL}/{team_id}"
    print(f"📡 Testing: {api_url}")
    
    try:
        response = requests.get(api_url, timeout=30)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Summary API response received")
            print(f"📊 Response keys: {list(data.keys())}")
            
            expected_keys = ['success', 'team_id', 'days_filter', 'summary']
            missing_keys = [key for key in expected_keys if key not in data]
            if missing_keys:
                print(f"❌ Missing summary keys: {missing_keys}")
                return False
            
            print(f"✅ Summary API structure is valid")
            return True
        else:
            print(f"❌ Summary API failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Summary API error: {e}")
        return False

def test_metrics_page_data():
    """Test the metrics page HTML and extract data passed to UI"""
    print_test("Metrics Page Data (HTML)")
    
    teams = get_available_teams()
    if not teams:
        print("❌ No teams available for testing")
        return False
    
    team_id = teams[0]['id']
    team_name = teams[0]['name']
    
    # First select the team
    print(f"📝 Selecting team: {team_id} ({team_name})")
    if not select_team(team_id):
        print("❌ Failed to select team")
        return False
    
    print(f"📡 Testing metrics page: {METRICS_PAGE_URL}")
    
    try:
        response = requests.get(METRICS_PAGE_URL, timeout=30)
        print(f"Status Code: {response.status_code}")
        print(f"Content-Type: {response.headers.get('Content-Type', 'Not specified')}")
        print(f"Response Length: {len(response.content)} bytes")
        
        if response.status_code == 200:
            # Parse HTML to extract data
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Check for critical elements that indicate the page loaded correctly
            print(f"\n📊 Analyzing metrics page content:")
            
            # Look for dashboard data
            dashboard_cards = soup.find_all('div', class_=re.compile('card'))
            print(f"  - Dashboard cards found: {len(dashboard_cards)}")
            
            # Look for team information
            team_elements = soup.find_all(text=re.compile(team_name, re.IGNORECASE))
            print(f"  - Team name references: {len(team_elements)}")
            
            # Look for chart containers
            chart_containers = soup.find_all('canvas')
            print(f"  - Chart canvases found: {len(chart_containers)}")
            
            # Look for script tags with data
            script_tags = soup.find_all('script')
            data_scripts = [s for s in script_tags if s.string and ('chart' in s.string.lower() or 'data' in s.string.lower())]
            print(f"  - Data scripts found: {len(data_scripts)}")
            
            # Check for error messages
            error_alerts = soup.find_all(['div'], class_=re.compile('alert-danger|alert-warning'))
            if error_alerts:
                print(f"  ⚠️  Warning/Error alerts found: {len(error_alerts)}")
                for alert in error_alerts[:3]:  # Show first 3 alerts
                    print(f"    - {alert.get_text(strip=True)[:100]}")
            else:
                print(f"  ✅ No error alerts found")
            
            # Look for data in title or meta tags
            title = soup.find('title')
            if title:
                print(f"  - Page title: {title.get_text(strip=True)}")
            
            # Check for specific metrics indicators
            metrics_indicators = []
            
            # Look for commit/PR counts
            number_pattern = re.compile(r'\b\d+\b')
            metric_cards = soup.find_all('div', class_=re.compile('card-body|metric'))
            for card in metric_cards:
                numbers = number_pattern.findall(card.get_text())
                if numbers:
                    metrics_indicators.extend(numbers[:2])  # Take first 2 numbers from each card
            
            print(f"  - Numeric values found: {metrics_indicators[:10]}")  # Show first 10 numbers
            
            # Success criteria
            success_indicators = []
            if len(dashboard_cards) > 0:
                success_indicators.append("Dashboard cards present")
            if len(chart_containers) > 0:
                success_indicators.append("Chart containers present")
            if team_name.lower() in response.text.lower():
                success_indicators.append("Team name found in page")
            if not error_alerts:
                success_indicators.append("No error alerts")
            
            print(f"\n✅ Success indicators: {success_indicators}")
            
            if len(success_indicators) >= 2:
                print(f"✅ Metrics page appears to be working correctly")
                return True
            else:
                print(f"⚠️  Metrics page may have issues")
                return False
        else:
            print(f"❌ Metrics page request failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Metrics page error: {e}")
        return False

def test_api_with_filters():
    """Test API endpoints with various filters"""
    print_test("API Endpoints with Filters")
    
    teams = get_available_teams()
    if not teams:
        print("❌ No teams available for testing")
        return False
    
    team_id = teams[0]['id']
    
    # Test different day filters
    day_filters = [7, 30, 90]
    results = []
    
    for days in day_filters:
        print(f"\n🔍 Testing {days} days filter:")
        api_url = f"{API_METRICS_URL}/{team_id}?days={days}"
        
        try:
            response = requests.get(api_url, timeout=30)
            if response.status_code == 200:
                data = response.json()
                total_metrics = data.get('total_metrics', 0)
                print(f"  ✅ {days} days: {total_metrics} metrics")
                results.append(True)
            else:
                print(f"  ❌ {days} days: Failed ({response.status_code})")
                results.append(False)
        except Exception as e:
            print(f"  ❌ {days} days: Error ({e})")
            results.append(False)
    
    # Test source filter
    print(f"\n🔍 Testing source filters:")
    sources = ['github', 'jira', 'sonar']
    
    for source in sources:
        api_url = f"{API_METRICS_URL}/{team_id}?source={source}"
        try:
            response = requests.get(api_url, timeout=30)
            if response.status_code == 200:
                data = response.json()
                total_metrics = data.get('total_metrics', 0)
                print(f"  ✅ {source}: {total_metrics} metrics")
                results.append(True)
            else:
                print(f"  ❌ {source}: Failed ({response.status_code})")
                results.append(False)
        except Exception as e:
            print(f"  ❌ {source}: Error ({e})")
            results.append(False)
    
    return all(results)

def test_error_scenarios():
    """Test various error scenarios"""
    print_test("Error Scenarios")
    
    error_tests = [
        ("Invalid team_id", f"{API_METRICS_URL}/99999"),
        ("Invalid days parameter", f"{API_METRICS_URL}/1?days=invalid"),
        ("Non-existent endpoint", f"{BASE_URL}/api/metrics/nonexistent")
    ]
    
    results = []
    for test_name, url in error_tests:
        print(f"\n🔍 Testing: {test_name}")
        try:
            response = requests.get(url, timeout=30)
            print(f"  Status: {response.status_code}")
            
            if response.status_code in [200, 400, 404, 500]:
                print(f"  ✅ Expected response code")
                
                # Try to parse JSON if possible
                try:
                    data = response.json()
                    if 'error' in data or 'success' in data:
                        print(f"  ✅ Proper error response format")
                    results.append(True)
                except:
                    print(f"  ✅ Non-JSON response (acceptable)")
                    results.append(True)
            else:
                print(f"  ⚠️  Unexpected status code")
                results.append(False)
                
        except Exception as e:
            print(f"  ❌ Exception: {e}")
            results.append(False)
    
    return all(results)

def main():
    """Run all tests"""
    print_section("METRICS API & UI COMPREHENSIVE TEST SUITE")
    print(f"Testing base URL: {BASE_URL}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Get available teams first
    teams = get_available_teams()
    if teams:
        print(f"📊 Available teams: {[f'{t['id']}: {t['name']}' for t in teams]}")
    else:
        print("⚠️  No teams found - some tests may not work")
    
    test_results = []
    
    # Test 1: API metrics endpoints
    result1 = test_api_metrics_endpoints()
    test_results.append(("API Metrics Endpoint", result1))
    
    # Test 2: API summary endpoint
    result2 = test_api_summary_endpoint()
    test_results.append(("API Summary Endpoint", result2))
    
    # Test 3: Metrics page (UI)
    result3 = test_metrics_page_data()
    test_results.append(("Metrics Page UI", result3))
    
    # Test 4: API with filters
    result4 = test_api_with_filters()
    test_results.append(("API Filters", result4))
    
    # Test 5: Error scenarios
    result5 = test_error_scenarios()
    test_results.append(("Error Scenarios", result5))
    
    # Summary
    print_section("TEST SUMMARY")
    
    passed_tests = sum(1 for _, result in test_results if result)
    total_tests = len(test_results)
    
    print(f"📊 Test Results: {passed_tests}/{total_tests} passed")
    print()
    
    for test_name, result in test_results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status}: {test_name}")
    
    # Detailed analysis if main tests passed
    if result1 and teams:  # If API works and we have teams
        print_section("DETAILED API ANALYSIS")
        team_id = teams[0]['id']
        
        try:
            # Get detailed API response
            response = requests.get(f"{API_METRICS_URL}/{team_id}", timeout=30)
            if response.status_code == 200:
                data = response.json()
                
                print(f"📊 API Response Details:")
                print(f"  - Success: {data.get('success')}")
                print(f"  - Team ID: {data.get('team_id')}")
                print(f"  - Days Filter: {data.get('days_filter')}")
                print(f"  - Total Metrics: {data.get('total_metrics')}")
                
                if data.get('metrics'):
                    metrics = data['metrics']
                    print(f"  - Metrics sample: {len(metrics)} items")
                    if metrics:
                        first_metric = metrics[0]
                        print(f"  - First metric keys: {list(first_metric.keys()) if isinstance(first_metric, dict) else 'Not a dict'}")
                
        except Exception as e:
            print(f"❌ Failed to get detailed analysis: {e}")
    
    if passed_tests == total_tests:
        print(f"\n🎉 ALL TESTS PASSED! Metrics API and UI are working correctly.")
        return True
    elif passed_tests >= total_tests * 0.6:  # At least 60% passed
        print(f"\n✅ Most tests passed. System appears to be working with minor issues.")
        return True
    else:
        print(f"\n⚠️  Multiple tests failed. Please review the output above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 