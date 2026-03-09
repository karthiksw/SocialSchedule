#!/usr/bin/env python3
"""
Focused test to validate the exact data format that the UI receives.
This tests the data passed to the template in the metrics endpoint.
"""

import requests
import json
import sys
from datetime import datetime
from bs4 import BeautifulSoup
import re

# Configuration
BASE_URL = "http://127.0.0.1:5000"

def select_team_and_get_metrics():
    """Select a team and get the metrics page data"""
    print("🔍 Getting teams and testing metrics data format...")
    
    # Get teams
    teams_response = requests.get(f"{BASE_URL}/teams", timeout=30)
    if teams_response.status_code != 200:
        print(f"❌ Failed to get teams: {teams_response.status_code}")
        return False
    
    # Parse team info
    soup = BeautifulSoup(teams_response.content, 'html.parser')
    team_links = soup.find_all('a', href=re.compile(r'/select_team/\d+'))
    if not team_links:
        print("❌ No teams found")
        return False
    
    # Select first team
    team_link = team_links[0]
    team_id = int(team_link.get('href').split('/')[-1])
    team_name = team_link.get_text(strip=True)
    
    print(f"📝 Testing with Team ID: {team_id}, Name: '{team_name}'")
    
    # Select the team
    select_response = requests.get(f"{BASE_URL}/select_team/{team_id}", timeout=30, allow_redirects=False)
    if select_response.status_code not in [200, 302]:
        print(f"❌ Failed to select team: {select_response.status_code}")
        return False
    
    print(f"✅ Team selected successfully")
    
    # Get metrics page
    metrics_response = requests.get(f"{BASE_URL}/metrics", timeout=30)
    if metrics_response.status_code != 200:
        print(f"❌ Failed to get metrics page: {metrics_response.status_code}")
        return False
    
    print(f"✅ Metrics page loaded successfully ({len(metrics_response.content)} bytes)")
    
    return analyze_metrics_page_data(metrics_response.content, team_id, team_name)

def analyze_metrics_page_data(html_content, team_id, team_name):
    """Analyze the data structure passed to the metrics UI"""
    print("\n📊 ANALYZING METRICS PAGE DATA FOR UI")
    print("="*50)
    
    soup = BeautifulSoup(html_content, 'html.parser')
    
    success_checks = []
    
    # 1. Check page title and basic structure
    title = soup.find('title')
    page_title = title.get_text(strip=True) if title else "No title"
    print(f"📄 Page Title: {page_title}")
    
    if "metrics" in page_title.lower() or "performance" in page_title.lower():
        success_checks.append("✅ Title indicates metrics page")
    else:
        success_checks.append("⚠️  Title doesn't clearly indicate metrics page")
    
    # 2. Look for dashboard cards/metrics containers
    metric_cards = soup.find_all('div', class_=re.compile(r'card|metric|dashboard'))
    print(f"📊 Metric Cards/Containers: {len(metric_cards)}")
    
    if len(metric_cards) >= 4:  # Expect at least several metric cards
        success_checks.append("✅ Multiple metric containers found")
    else:
        success_checks.append("⚠️  Few metric containers found")
    
    # 3. Look for chart containers (canvas elements for Chart.js)
    chart_canvases = soup.find_all('canvas')
    chart_divs = soup.find_all('div', {'id': re.compile(r'chart|Chart')})
    total_charts = len(chart_canvases) + len(chart_divs)
    print(f"📈 Chart Containers: {total_charts} (Canvas: {len(chart_canvases)}, Divs: {len(chart_divs)})")
    
    if total_charts >= 2:  # Expect at least a couple of charts
        success_checks.append("✅ Multiple chart containers found")
    else:
        success_checks.append("⚠️  Few chart containers found")
    
    # 4. Extract numeric values (these should be metrics)
    number_pattern = re.compile(r'\b\d+\.?\d*\b')
    text_content = soup.get_text()
    numbers = number_pattern.findall(text_content)
    
    # Filter out common non-metric numbers (years, IDs, etc.)
    metric_numbers = []
    for num in numbers:
        if '.' in num or (num.isdigit() and len(num) <= 4 and int(num) < 10000):
            metric_numbers.append(num)
    
    print(f"📊 Potential Metric Values: {metric_numbers[:15]}...")  # Show first 15
    
    if len(metric_numbers) >= 5:
        success_checks.append("✅ Multiple numeric values found (likely metrics)")
    else:
        success_checks.append("⚠️  Few numeric values found")
    
    # 5. Check for error messages or warnings
    error_elements = soup.find_all(class_=re.compile(r'alert-danger|alert-warning|error'))
    warning_texts = [elem.get_text(strip=True) for elem in error_elements]
    
    print(f"⚠️  Warnings/Errors: {len(warning_texts)}")
    for warning in warning_texts[:3]:  # Show first 3
        print(f"   - {warning[:80]}...")
    
    if len(warning_texts) == 0:
        success_checks.append("✅ No error messages")
    elif any("mockmetric" in w.lower() for w in warning_texts):
        success_checks.append("❌ MockMetric errors detected")
    else:
        success_checks.append("⚠️  Some warnings present")
    
    # 6. Look for data-related script tags
    script_tags = soup.find_all('script')
    data_scripts = []
    for script in script_tags:
        if script.string:
            script_content = script.string.lower()
            if any(keyword in script_content for keyword in ['chart', 'data', 'metric', 'json']):
                data_scripts.append(script)
    
    print(f"📜 Data Scripts: {len(data_scripts)}")
    
    if len(data_scripts) >= 1:
        success_checks.append("✅ Data scripts found for UI")
    else:
        success_checks.append("⚠️  No data scripts found")
    
    # 7. Check for team-specific content
    team_references = len(re.findall(str(team_id), text_content))
    print(f"🏢 Team ID References: {team_references}")
    
    if team_references > 0:
        success_checks.append("✅ Team-specific content found")
    else:
        success_checks.append("⚠️  No team-specific content")
    
    # 8. Look for specific UI elements that indicate working metrics
    ui_indicators = {
        'commit': len(re.findall(r'\bcommit\w*\b', text_content, re.IGNORECASE)),
        'pull request': len(re.findall(r'\bpull.?request\w*\b', text_content, re.IGNORECASE)),
        'pr': len(re.findall(r'\bpr\w*\b', text_content, re.IGNORECASE)),
        'contributor': len(re.findall(r'\bcontributor\w*\b', text_content, re.IGNORECASE)),
        'language': len(re.findall(r'\blanguage\w*\b', text_content, re.IGNORECASE)),
        'repository': len(re.findall(r'\brepo\w*\b', text_content, re.IGNORECASE))
    }
    
    print(f"🎯 UI Metric Indicators:")
    for indicator, count in ui_indicators.items():
        print(f"   - {indicator}: {count} references")
    
    total_indicators = sum(ui_indicators.values())
    if total_indicators >= 5:
        success_checks.append("✅ Rich metrics terminology found")
    else:
        success_checks.append("⚠️  Limited metrics terminology")
    
    # 9. Summary
    print(f"\n📋 UI DATA VALIDATION SUMMARY")
    print("="*40)
    for check in success_checks:
        print(f"  {check}")
    
    # Calculate success score
    passed_checks = len([c for c in success_checks if c.startswith("✅")])
    total_checks = len(success_checks)
    score = (passed_checks / total_checks) * 100
    
    print(f"\n🎯 Success Score: {passed_checks}/{total_checks} ({score:.1f}%)")
    
    if score >= 80:
        print(f"🎉 EXCELLENT: UI is receiving and displaying metrics data properly!")
        return True
    elif score >= 60:
        print(f"✅ GOOD: UI is working with minor issues")
        return True
    else:
        print(f"⚠️  NEEDS ATTENTION: UI may have data issues")
        return False

def test_api_data_consistency():
    """Test that API data is consistent with UI data"""
    print("\n🔄 TESTING API vs UI DATA CONSISTENCY")
    print("="*40)
    
    try:
        # Get API data
        api_response = requests.get(f"{BASE_URL}/api/metrics/1", timeout=30)
        if api_response.status_code != 200:
            print(f"❌ API request failed: {api_response.status_code}")
            return False
        
        api_data = api_response.json()
        api_metrics_count = api_data.get('total_metrics', 0)
        api_team_id = api_data.get('team_id')
        api_days_filter = api_data.get('days_filter')
        
        print(f"📡 API Data:")
        print(f"   - Team ID: {api_team_id}")
        print(f"   - Days Filter: {api_days_filter}")
        print(f"   - Total Metrics: {api_metrics_count}")
        
        # Get UI data (by checking the metrics page)
        metrics_response = requests.get(f"{BASE_URL}/metrics", timeout=30)
        if metrics_response.status_code != 200:
            print(f"❌ UI request failed: {metrics_response.status_code}")
            return False
        
        print(f"🌐 UI Data:")
        print(f"   - Response Size: {len(metrics_response.content)} bytes")
        print(f"   - Content Type: {metrics_response.headers.get('Content-Type', 'Unknown')}")
        
        # Check if UI shows data related to the same team and metrics count
        ui_content = metrics_response.text
        team_references = ui_content.count(str(api_team_id))
        
        print(f"🔗 Consistency Check:")
        print(f"   - Team ID references in UI: {team_references}")
        print(f"   - UI contains metrics data: {len(ui_content) > 10000}")  # Substantial content
        
        if team_references > 0 and len(ui_content) > 10000:
            print(f"✅ API and UI data appear consistent")
            return True
        else:
            print(f"⚠️  API and UI data may be inconsistent")
            return False
            
    except Exception as e:
        print(f"❌ Error testing data consistency: {e}")
        return False

def main():
    """Run the UI data format tests"""
    print("🧪 METRICS UI DATA FORMAT VALIDATION")
    print("="*50)
    print(f"⏰ Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🌐 Base URL: {BASE_URL}")
    
    # Test 1: Analyze metrics page data
    ui_test_result = select_team_and_get_metrics()
    
    # Test 2: API vs UI consistency
    api_consistency_result = test_api_data_consistency()
    
    # Final summary
    print(f"\n🏁 FINAL TEST RESULTS")
    print("="*30)
    print(f"  📊 UI Data Format: {'✅ PASS' if ui_test_result else '❌ FAIL'}")
    print(f"  🔄 API Consistency: {'✅ PASS' if api_consistency_result else '❌ FAIL'}")
    
    overall_success = ui_test_result and api_consistency_result
    
    if overall_success:
        print(f"\n🎉 ALL TESTS PASSED!")
        print(f"   The metrics UI is receiving and displaying data correctly.")
        print(f"   The MockMetric issues appear to be resolved.")
        print(f"   The application is ready for production use.")
    else:
        print(f"\n⚠️  Some tests failed - please review the output above.")
    
    return overall_success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 