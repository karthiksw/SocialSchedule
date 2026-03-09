#!/usr/bin/env python3
"""
Debug the exact user experience to find where MockMetric error occurs
This simulates: selecting team -> accessing metrics -> seeing error
"""

import sys
import os
from datetime import datetime, timedelta
import traceback
import requests
import time

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_exact_user_flow():
    """Test the exact flow the user follows"""
    print("🔍 TESTING EXACT USER FLOW")
    print("=" * 60)
    
    try:
        from database_new import create_app
        
        app = create_app()
        
        with app.test_client() as client:
            print("1. Testing home page...")
            response = client.get('/')
            print(f"   Home page status: {response.status_code}")
            
            print("2. Selecting team (simulating user clicking team)...")
            response = client.get('/select_team/1')
            print(f"   Team selection status: {response.status_code}")
            
            print("3. Accessing metrics page (what user clicks)...")
            response = client.get('/metrics')
            print(f"   Metrics page status: {response.status_code}")
            
            if response.status_code != 200:
                print(f"   Error response data: {response.data.decode()[:1000]}")
                return False
            
            # Check for MockMetric error in response
            response_text = response.data.decode()
            if 'MockMetric' in response_text:
                print("   ❌ MockMetric error found in metrics response!")
                # Find the exact error
                lines = response_text.split('\n')
                for i, line in enumerate(lines):
                    if 'MockMetric' in line:
                        print(f"   Error line {i}: {line[:300]}")
                        break
                return False
            else:
                print("   ✅ No MockMetric error in metrics response")
                return True
                
    except Exception as e:
        print(f"   ❌ Error in user flow test: {e}")
        traceback.print_exc()
        return False

def test_live_server_user_flow():
    """Test with actual running server like user does"""
    print("\n🌐 TESTING WITH LIVE SERVER")
    print("=" * 60)
    
    # Start server
    print("1. Starting Flask server...")
    import subprocess
    import threading
    
    server_process = None
    try:
        # Start server process
        server_process = subprocess.Popen(
            [sys.executable, "app.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=os.getcwd()
        )
        
        # Wait for server to start
        time.sleep(8)
        
        print("2. Testing server is running...")
        try:
            response = requests.get('http://localhost:5000/', timeout=5)
            print(f"   Server status: {response.status_code}")
        except requests.ConnectionError:
            print("   ❌ Server not responding")
            return False
        
        print("3. Testing user flow with requests...")
        
        # Create session to maintain cookies like browser
        session = requests.Session()
        
        # Step 1: Get home page
        print("   3a. Getting home page...")
        response = session.get('http://localhost:5000/')
        print(f"      Status: {response.status_code}")
        
        # Step 2: Select team
        print("   3b. Selecting team 1...")
        response = session.get('http://localhost:5000/select_team/1')
        print(f"      Status: {response.status_code}")
        
        # Step 3: Access metrics (this is where user sees error)
        print("   3c. Accessing metrics page...")
        response = session.get('http://localhost:5000/metrics')
        print(f"      Status: {response.status_code}")
        print(f"      Content length: {len(response.text)}")
        
        # Check for MockMetric error
        if 'MockMetric' in response.text:
            print("   ❌ MockMetric error found in live server response!")
            
            # Save the full response for debugging
            with open('debug_mockmetric_error.html', 'w', encoding='utf-8') as f:
                f.write(response.text)
            print("   📄 Error response saved to debug_mockmetric_error.html")
            
            # Find error line
            lines = response.text.split('\n')
            for i, line in enumerate(lines):
                if 'MockMetric' in line:
                    print(f"   Error line {i}: {line[:300]}")
                    break
            return False
        else:
            print("   ✅ No MockMetric error in live server response")
            return True
            
    except Exception as e:
        print(f"   ❌ Error testing live server: {e}")
        return False
    finally:
        if server_process:
            server_process.terminate()
            try:
                server_process.wait(timeout=5)
            except:
                server_process.kill()

def test_specific_routes():
    """Test specific routes that might have the error"""
    print("\n🎯 TESTING SPECIFIC ROUTES")
    print("=" * 60)
    
    routes_to_test = [
        '/metrics',
        '/metrics?days=30', 
        '/metrics?days=7',
        '/refresh-data/1',
    ]
    
    try:
        from database_new import create_app
        
        app = create_app()
        
        with app.test_client() as client:
            # Set session
            with client.session_transaction() as sess:
                sess['selected_team_id'] = 1
            
            for route in routes_to_test:
                print(f"   Testing {route}...")
                try:
                    if 'refresh-data' in route:
                        response = client.post(route, data={'days': 30})
                    else:
                        response = client.get(route)
                    
                    print(f"      Status: {response.status_code}")
                    
                    if response.status_code == 200:
                        response_text = response.data.decode()
                        if 'MockMetric' in response_text:
                            print(f"      ❌ MockMetric error found in {route}!")
                            return False
                        else:
                            print(f"      ✅ No MockMetric error in {route}")
                    elif response.status_code == 302:
                        print(f"      ⚠️ Redirect to: {response.location}")
                    else:
                        print(f"      ❌ Error status: {response.status_code}")
                        
                except Exception as e:
                    print(f"      ❌ Exception testing {route}: {e}")
            
            return True
            
    except Exception as e:
        print(f"   ❌ Error testing specific routes: {e}")
        return False

def main():
    """Run all tests to find the MockMetric error"""
    print("🔍 DEBUGGING MOCKMETRIC ERROR - USER EXPERIENCE")
    print("=" * 70)
    
    all_passed = True
    
    # Test 1: Simulated user flow
    if not test_exact_user_flow():
        all_passed = False
    
    # Test 2: Specific routes
    if not test_specific_routes():
        all_passed = False
    
    # Test 3: Live server user flow
    if not test_live_server_user_flow():
        all_passed = False
    
    print("\n" + "=" * 70)
    if all_passed:
        print("🎉 ALL TESTS PASSED - MockMetric error should be resolved!")
    else:
        print("❌ MOCKMETRIC ERROR STILL EXISTS - Check debug output above")
    
    return all_passed

if __name__ == "__main__":
    main() 