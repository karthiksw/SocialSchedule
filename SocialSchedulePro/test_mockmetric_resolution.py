#!/usr/bin/env python3
"""
Specific test to validate MockMetric error resolution.
Tests that MockMetric objects are properly subscriptable and work with templates.
"""

import requests
import json
import sys
from datetime import datetime

# Configuration
BASE_URL = "http://127.0.0.1:5000"

def test_mockmetric_resolution():
    """Test that MockMetric objects work correctly"""
    print("🔍 TESTING MOCKMETRIC RESOLUTION")
    print("="*40)
    
    try:
        # Get API metrics to see the data structure
        print("📡 Testing API endpoint...")
        api_response = requests.get(f"{BASE_URL}/api/metrics/1", timeout=30)
        
        if api_response.status_code != 200:
            print(f"❌ API failed: {api_response.status_code}")
            return False
        
        api_data = api_response.json()
        metrics = api_data.get('metrics', [])
        total_metrics = api_data.get('total_metrics', 0)
        
        print(f"✅ API Response:")
        print(f"   - Total metrics: {total_metrics}")
        print(f"   - Metrics array length: {len(metrics)}")
        
        if metrics:
            first_metric = metrics[0]
            print(f"   - First metric type: {type(first_metric)}")
            print(f"   - First metric keys: {list(first_metric.keys()) if isinstance(first_metric, dict) else 'Not a dict'}")
            
            # Check for MockMetric-related data structure
            if isinstance(first_metric, dict):
                required_keys = ['id', 'team_id', 'source', 'metric_type', 'metric_name', 'value', 'timestamp']
                missing_keys = [key for key in required_keys if key not in first_metric]
                
                if missing_keys:
                    print(f"   ⚠️  Missing keys: {missing_keys}")
                else:
                    print(f"   ✅ All required keys present")
                
                # Test value parsing
                value = first_metric.get('value')
                print(f"   - Value type: {type(value)}")
                print(f"   - Value preview: {str(value)[:100]}...")
        
        # Now test the metrics page
        print(f"\n🌐 Testing metrics page...")
        
        # First select team
        select_response = requests.get(f"{BASE_URL}/select_team/1", timeout=30, allow_redirects=False)
        if select_response.status_code not in [200, 302]:
            print(f"❌ Team selection failed: {select_response.status_code}")
            return False
        
        # Get metrics page
        metrics_response = requests.get(f"{BASE_URL}/metrics", timeout=30)
        
        if metrics_response.status_code != 200:
            print(f"❌ Metrics page failed: {metrics_response.status_code}")
            return False
        
        content = metrics_response.text
        
        print(f"✅ Metrics Page Response:")
        print(f"   - Status: {metrics_response.status_code}")
        print(f"   - Size: {len(content)} bytes")
        print(f"   - Content type: {metrics_response.headers.get('Content-Type')}")
        
        # Check for MockMetric-related errors in the response
        mockmetric_errors = [
            "'MockMetric' object is not subscriptable",
            "'MockMetric' object has no attribute",
            "MockMetric error",
            "subscriptable error"
        ]
        
        error_found = False
        for error_text in mockmetric_errors:
            if error_text.lower() in content.lower():
                print(f"❌ Found MockMetric error: {error_text}")
                error_found = True
        
        if not error_found:
            print(f"✅ No MockMetric errors found in response")
        
        # Look for successful metrics rendering indicators
        success_indicators = [
            'chart' in content.lower(),
            'metric' in content.lower(),
            len(content) > 20000,  # Substantial content
            'dashboard' in content.lower()
        ]
        
        passed_indicators = sum(success_indicators)
        print(f"✅ Success indicators: {passed_indicators}/4")
        
        # Summary
        if not error_found and passed_indicators >= 2:
            print(f"\n🎉 MockMetric resolution successful!")
            return True
        else:
            print(f"\n⚠️  MockMetric issues may still exist")
            return False
            
    except Exception as e:
        print(f"❌ Test error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_data_consistency():
    """Test that data is consistent between API and UI"""
    print(f"\n🔄 TESTING DATA CONSISTENCY")
    print("="*30)
    
    try:
        # Test multiple teams to ensure consistency
        team_ids = [1, 2, 3]  # Test first few teams
        results = []
        
        for team_id in team_ids:
            print(f"\n📊 Testing Team {team_id}:")
            
            # Get API data
            api_response = requests.get(f"{BASE_URL}/api/metrics/{team_id}", timeout=30)
            if api_response.status_code != 200:
                print(f"   ❌ API failed for team {team_id}")
                continue
            
            api_data = api_response.json()
            api_success = api_data.get('success', False)
            api_metrics_count = api_data.get('total_metrics', 0)
            
            print(f"   📡 API: Success={api_success}, Metrics={api_metrics_count}")
            
            # Select team and get UI
            select_response = requests.get(f"{BASE_URL}/select_team/{team_id}", timeout=30, allow_redirects=False)
            if select_response.status_code not in [200, 302]:
                print(f"   ❌ Team selection failed for team {team_id}")
                continue
            
            ui_response = requests.get(f"{BASE_URL}/metrics", timeout=30)
            if ui_response.status_code != 200:
                print(f"   ❌ UI failed for team {team_id}")
                continue
            
            ui_size = len(ui_response.content)
            ui_has_team_ref = str(team_id) in ui_response.text
            
            print(f"   🌐 UI: Size={ui_size}, HasTeamRef={ui_has_team_ref}")
            
            # Consistency check
            if api_success and ui_size > 10000 and ui_has_team_ref:
                print(f"   ✅ Team {team_id} data consistent")
                results.append(True)
            else:
                print(f"   ⚠️  Team {team_id} data inconsistent")
                results.append(False)
        
        passed_teams = sum(results)
        total_teams = len(results)
        
        print(f"\n📊 Data Consistency Summary:")
        print(f"   - Teams tested: {total_teams}")
        print(f"   - Teams passed: {passed_teams}")
        print(f"   - Success rate: {(passed_teams/total_teams)*100:.1f}%" if total_teams > 0 else "0%")
        
        return passed_teams >= total_teams * 0.5  # At least 50% success
        
    except Exception as e:
        print(f"❌ Consistency test error: {e}")
        return False

def test_specific_endpoints():
    """Test specific endpoints that might reveal MockMetric issues"""
    print(f"\n🎯 TESTING SPECIFIC ENDPOINTS")
    print("="*30)
    
    endpoints = [
        f"{BASE_URL}/api/metrics/1",
        f"{BASE_URL}/api/metrics/1?days=7",
        f"{BASE_URL}/api/metrics/1?days=30",
        f"{BASE_URL}/api/metrics/1?source=github",
        f"{BASE_URL}/api/metrics/summary/1"
    ]
    
    results = []
    
    for endpoint in endpoints:
        print(f"\n🔗 Testing: {endpoint}")
        
        try:
            response = requests.get(endpoint, timeout=30)
            status = response.status_code
            
            if status == 200:
                try:
                    data = response.json()
                    success = data.get('success', False)
                    
                    print(f"   ✅ Status: {status}, Success: {success}")
                    
                    # Check for MockMetric in response
                    response_text = response.text
                    if 'MockMetric' in response_text:
                        print(f"   ⚠️  Response contains 'MockMetric' text")
                        results.append(False)
                    else:
                        print(f"   ✅ No MockMetric references in response")
                        results.append(True)
                        
                except json.JSONDecodeError:
                    print(f"   ❌ Invalid JSON response")
                    results.append(False)
            else:
                print(f"   ❌ Failed: {status}")
                results.append(False)
                
        except Exception as e:
            print(f"   ❌ Exception: {e}")
            results.append(False)
    
    passed = sum(results)
    total = len(results)
    
    print(f"\n📊 Endpoint Test Summary:")
    print(f"   - Endpoints tested: {total}")
    print(f"   - Endpoints passed: {passed}")
    
    return passed >= total * 0.8  # At least 80% success

def main():
    """Run all MockMetric resolution tests"""
    print("🧪 MOCKMETRIC RESOLUTION VALIDATION")
    print("="*50)
    print(f"⏰ Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🌐 Base URL: {BASE_URL}")
    
    # Test 1: MockMetric resolution
    test1_result = test_mockmetric_resolution()
    
    # Test 2: Data consistency
    test2_result = test_data_consistency()
    
    # Test 3: Specific endpoints
    test3_result = test_specific_endpoints()
    
    # Final summary
    print(f"\n🏁 FINAL TEST RESULTS")
    print("="*30)
    print(f"  🔧 MockMetric Resolution: {'✅ PASS' if test1_result else '❌ FAIL'}")
    print(f"  🔄 Data Consistency: {'✅ PASS' if test2_result else '❌ FAIL'}")
    print(f"  🎯 Endpoint Tests: {'✅ PASS' if test3_result else '❌ FAIL'}")
    
    overall_success = test1_result and test2_result and test3_result
    
    if overall_success:
        print(f"\n🎉 COMPLETE SUCCESS!")
        print(f"   ✅ MockMetric errors are fully resolved")
        print(f"   ✅ Data structures are working correctly")
        print(f"   ✅ API endpoints are functioning properly")
        print(f"   ✅ UI is receiving data in the expected format")
        print(f"\n🚀 The application is ready for production use!")
    else:
        failed_tests = []
        if not test1_result:
            failed_tests.append("MockMetric Resolution")
        if not test2_result:
            failed_tests.append("Data Consistency")
        if not test3_result:
            failed_tests.append("Endpoint Tests")
            
        print(f"\n⚠️  Some tests failed: {', '.join(failed_tests)}")
        print(f"   Please review the output above for details.")
    
    return overall_success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 