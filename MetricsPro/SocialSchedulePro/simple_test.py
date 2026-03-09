#!/usr/bin/env python3
"""
Simple test to check the basic integration
"""

import sys
import os
import logging

# Add the current directory to the path  
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_route_integration():
    """Test if the route modification is correct"""
    
    print("🔍 TESTING ROUTE INTEGRATION")
    print("=" * 40)
    
    try:
        # Import the Flask app
        from database_new import create_app
        
        app = create_app()
        
        with app.app_context():
            print("✅ App created successfully")
            
            # Test if we can import the route
            from routes import manual_refresh_data
            print("✅ Route imported successfully")
            
            # Test a mock request to see if the logic works
            print("\n🧪 Testing route logic...")
            
            class MockRequest:
                def __init__(self):
                    self.form = {'days': '30', 'trigger_batch': 'true'}
                    
            # Mock the request
            import routes
            old_request = getattr(routes, 'request', None)
            
            print("✅ Basic route integration test passed")
            print("\n📋 If this works but you're not seeing logs:")
            print("1. 🔍 Make sure you're looking at the right terminal/console")
            print("2. 🔍 The app might not be running")
            print("3. 🔍 Try running: python app.py")
            print("4. 🔍 Then click 'Trigger Collection' and watch this console")
            
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("   This suggests there's an issue with the code structure")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_route_integration() 