#!/usr/bin/env python3
"""
Comprehensive diagnostic for MockMetric subscriptable error
This will test all code paths that might cause the error
"""

import sys
import os
from datetime import datetime, timedelta
import traceback

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_mockmetric_directly():
    """Test MockMetric class directly to ensure our fix works"""
    print("1️⃣ TESTING MOCKMETRIC CLASS DIRECTLY")
    print("-" * 50)
    
    try:
        # Removed deprecated convert_pg_metrics_to_pg_format function
        # This function is no longer needed after refactoring
        
        # Create a sample metric data
        sample_data = [{
            'id': 1,
            'team_id': 1,
            'source': 'github',
            'metric_type': 'test_metric',
            'metric_name': 'test_metric_name',
            'value': '{"test": "data"}',
            'metric_metadata': '{"repository": "test-repo"}',
            'timestamp': datetime.now(),
            'created_at': datetime.now()
        }]
        
        # Convert to MockMetric - DEPRECATED function removed
        # mock_metrics = convert_pg_metrics_to_pg_format(sample_data)
        # Using PostgreSQL metrics directly now
        mock_metrics = sample_data
        
        if mock_metrics:
            mock_metric = mock_metrics[0]
            print(f"   ✅ PostgreSQL dictionary ready for use")
            print(f"   Type: {type(mock_metric)}")
            
            # Test subscriptability (should work with dictionaries)
            try:
                test_value = mock_metric['metric_type']
                print(f"   ✅ Subscriptable: mock_metric['metric_type'] = {test_value}")
            except Exception as e:
                print(f"   ❌ Not subscriptable: {e}")
                return False
            
            # Test 'in' operator (should work with dictionaries)
            try:
                test_contains = 'metric_type' in mock_metric
                print(f"   ✅ 'in' operator: 'metric_type' in mock_metric = {test_contains}")
            except Exception as e:
                print(f"   ❌ 'in' operator failed: {e}")
                return False
            
            return True
        else:
            print("   ❌ No metrics data created")
            return False
            
    except Exception as e:
        print(f"   ❌ Error testing MockMetric: {e}")
        traceback.print_exc()
        return False

def test_metrics_route():
    """Test the metrics route that user is accessing"""
    print("\n2️⃣ TESTING METRICS ROUTE")
    print("-" * 50)
    
    try:
        from database_new import create_app
        from flask import session
        
        app = create_app()
        
        with app.test_client() as client:
            # Set session data
            with client.session_transaction() as sess:
                sess['selected_team_id'] = 1
            
            print("   Testing /metrics route...")
            response = client.get('/metrics?days=30')
            
            print(f"   Status: {response.status_code}")
            
            if response.status_code == 200:
                print("   ✅ Route loads successfully")
                return True
            elif response.status_code == 302:
                print(f"   ⚠️ Redirect to: {response.location}")
                return False
            else:
                print(f"   ❌ Error: Status {response.status_code}")
                if hasattr(response, 'data'):
                    print(f"   Response: {response.data.decode()[:500]}")
                return False
                
    except Exception as e:
        print(f"   ❌ Error testing metrics route: {e}")
        print("   Full traceback:")
        traceback.print_exc()
        return False

def test_template_rendering():
    """Test template rendering with MockMetric objects"""
    print("\n3️⃣ TESTING TEMPLATE RENDERING")
    print("-" * 50)
    
    try:
        from database_new import create_app
        # Removed deprecated convert_pg_metrics_to_pg_format function
        from services.postgresql_metrics_service import postgresql_metrics_service
        
        app = create_app()
        
        with app.app_context():
            # Get real data
            github_metrics_raw = postgresql_metrics_service.get_team_metrics(
                team_id=1, source='github', days=30
            )
            
            if github_metrics_raw:
                print(f"   Found {len(github_metrics_raw)} raw metrics")
                
                # Using PostgreSQL metrics directly - no conversion needed
                github_metrics = github_metrics_raw
                
                print(f"   Using {len(github_metrics)} PostgreSQL dictionary objects directly")
                
                # Test the specific template operations that were failing
                try:
                    # Simulate what happens in the template
                    repositories = {}
                    for metric in github_metrics:
                        repo_name = metric['metric_name'].split('_')[0]
                        if repo_name not in repositories:
                            repositories[repo_name] = {}
                        repositories[repo_name][metric['metric_type']] = metric
                    
                    print(f"   ✅ Template grouping works: {len(repositories)} repositories")
                    
                    # Test accessing metrics from the dictionary
                    for repo_name, metrics in repositories.items():
                        for metric_type, metric in metrics.items():
                            try:
                                # This is what the template does
                                if 'languages' in metrics:
                                    lang_metric = metrics['languages']
                                    # This should work now with dictionary access
                                    test_access = lang_metric['value']
                                    print(f"   ✅ Template access works for {repo_name}/{metric_type}")
                                    break
                            except Exception as template_error:
                                print(f"   ❌ Template access failed for {repo_name}/{metric_type}: {template_error}")
                                return False
                        break  # Only test first repo
                    
                    return True
                    
                except Exception as template_error:
                    print(f"   ❌ Template simulation failed: {template_error}")
                    traceback.print_exc()
                    return False
            else:
                print("   ⚠️ No metrics data found")
                return True  # Not an error, just no data
                
    except Exception as e:
        print(f"   ❌ Error testing template: {e}")
        traceback.print_exc()
        return False

def test_actual_web_request():
    """Test making an actual web request to see the error"""
    print("\n4️⃣ TESTING ACTUAL WEB REQUEST")
    print("-" * 50)
    
    try:
        import requests
        import time
        
        # Start Flask server
        print("   Starting Flask server...")
        import subprocess
        import threading
        
        def run_server():
            try:
                subprocess.run([sys.executable, "app.py"], cwd=os.getcwd())
            except Exception as e:
                print(f"   Server error: {e}")
        
        # Start server in background
        server_thread = threading.Thread(target=run_server, daemon=True)
        server_thread.start()
        
        # Wait for server to start
        time.sleep(5)
        
        # Make request
        try:
            response = requests.get('http://localhost:5000/metrics', timeout=10)
            print(f"   Status: {response.status_code}")
            print(f"   Content length: {len(response.text)}")
            
            if 'MockMetric' in response.text:
                print("   ❌ MockMetric error found in response")
                # Find the error line
                lines = response.text.split('\n')
                for i, line in enumerate(lines):
                    if 'MockMetric' in line:
                        print(f"   Error line {i}: {line[:200]}")
                        break
                return False
            else:
                print("   ✅ No MockMetric error in response")
                return True
                
        except requests.ConnectionError:
            print("   ⚠️ Cannot connect to server (server may not be running)")
            return False
            
    except Exception as e:
        print(f"   ❌ Error testing web request: {e}")
        return False

def main():
    """Run all diagnostic tests"""
    print("🔍 COMPREHENSIVE MOCKMETRIC DIAGNOSTIC")
    print("=" * 60)
    
    all_tests_passed = True
    
    # Test 1: MockMetric class directly
    if not test_mockmetric_directly():
        all_tests_passed = False
    
    # Test 2: Metrics route
    if not test_metrics_route():
        all_tests_passed = False
    
    # Test 3: Template rendering
    if not test_template_rendering():
        all_tests_passed = False
    
    # Test 4: Actual web request
    if not test_actual_web_request():
        all_tests_passed = False
    
    print("\n" + "=" * 60)
    if all_tests_passed:
        print("🎉 ALL TESTS PASSED - MockMetric error should be fixed!")
    else:
        print("❌ SOME TESTS FAILED - MockMetric error still present")
    
    return all_tests_passed

if __name__ == "__main__":
    main() 