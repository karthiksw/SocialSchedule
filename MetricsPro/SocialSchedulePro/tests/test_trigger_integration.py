#!/usr/bin/env python3
"""
Test script to verify trigger collection integration works
"""

import sys
import os
import requests
from datetime import datetime

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_trigger_collection_integration():
    """Test if the trigger collection integration is working"""
    
    print("🧪 TESTING TRIGGER COLLECTION INTEGRATION")
    print("=" * 60)
    
    try:
        # First check if the app is running
        print("\n1. 🔍 Checking if application is running...")
        try:
            response = requests.get("http://localhost:5000/", timeout=5)
            if response.status_code == 200:
                print("   ✅ Application is running")
            else:
                print(f"   ❌ Application responding with status {response.status_code}")
                return False
        except requests.exceptions.ConnectionError:
            print("   ❌ Application is not running on localhost:5000")
            print("   🔧 Please start the application with: python app.py")
            return False
        except Exception as e:
            print(f"   ❌ Error checking application: {e}")
            return False
        
        # Test the refresh-data endpoint with trigger_batch=false (normal refresh)
        print("\n2. 🔄 Testing normal refresh (trigger_batch=false)...")
        try:
            data = {
                'days': '30',
                'trigger_batch': 'false'
            }
            response = requests.post("http://localhost:5000/refresh-data/1", data=data, timeout=10, allow_redirects=False)
            print(f"   Status: {response.status_code}")
            if response.status_code in [200, 302]:  # 302 is redirect
                print("   ✅ Normal refresh endpoint works")
            else:
                print(f"   ⚠️ Unexpected status for normal refresh: {response.status_code}")
        except Exception as e:
            print(f"   ❌ Normal refresh failed: {e}")
        
        # Test the refresh-data endpoint with trigger_batch=true (external API calls)
        print("\n3. 🚀 Testing trigger collection (trigger_batch=true)...")
        try:
            data = {
                'days': '30', 
                'trigger_batch': 'true'
            }
            response = requests.post("http://localhost:5000/refresh-data/1", data=data, timeout=10, allow_redirects=False)
            print(f"   Status: {response.status_code}")
            if response.status_code in [200, 302]:  # 302 is redirect
                print("   ✅ Trigger collection endpoint works")
                print("   📊 Check your server console for logs like:")
                print("       - '*** REFRESH DATA for team 1 ***'")
                print("       - 'Trigger external APIs: true'") 
                print("       - '🚀 TRIGGERING EXTERNAL API DATA COLLECTION'")
            else:
                print(f"   ❌ Trigger collection failed with status: {response.status_code}")
                print(f"   Response: {response.text[:200]}")
        except Exception as e:
            print(f"   ❌ Trigger collection failed: {e}")
        
        # Test the direct trigger-full-sync API
        print("\n4. 🔗 Testing direct trigger-full-sync API...")
        try:
            response = requests.post("http://localhost:5000/api/trigger-full-sync", timeout=10)
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                result = response.json()
                print(f"   ✅ Direct API works: {result.get('message', 'Success')}")
            else:
                print(f"   ❌ Direct API failed: {response.status_code}")
        except Exception as e:
            print(f"   ❌ Direct API test failed: {e}")
        
        print("\n📋 SUMMARY:")
        print("=" * 40)
        print("If you're not seeing logs when clicking 'Trigger Collection':")
        print("1. ✅ Make sure the application is running")
        print("2. ✅ Check you're looking at the RIGHT console/terminal")
        print("3. ✅ Try clicking the button again and watch for logs")
        print("4. ✅ Look for logs that start with '*** REFRESH DATA for team X ***'")
        print("5. ✅ If still no logs, there might be a JavaScript issue")
        
        print("\n🔧 TROUBLESHOOTING:")
        print("- Open browser developer tools (F12)")
        print("- Go to Console tab") 
        print("- Click 'Trigger Collection'")
        print("- Check for any JavaScript errors")
        print("- Check Network tab for HTTP requests")
        
    except Exception as e:
        print(f"❌ Test script failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_trigger_collection_integration() 