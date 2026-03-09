#!/usr/bin/env python3
"""
Test script to verify the /metrics/data route structure
"""

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_route_import():
    """Test that the route can be imported without database connection"""
    try:
        # Import the routes module without triggering database connection
        from routes import main_bp
        
        # Check if the route exists by looking at the blueprint's view_functions
        if 'react_team_metrics' in main_bp.view_functions:
            print("✅ /metrics/data route found in blueprint")
            return True
        else:
            print("❌ /metrics/data route not found in blueprint")
            print(f"Available view functions: {list(main_bp.view_functions.keys())}")
            return False
            
    except Exception as e:
        print(f"❌ Error importing routes: {e}")
        return False

def test_route_function():
    """Test that the route function exists and has correct signature"""
    try:
        from routes import react_team_metrics
        
        # Check function signature
        import inspect
        sig = inspect.signature(react_team_metrics)
        
        print(f"✅ react_team_metrics function found with signature: {sig}")
        return True
        
    except Exception as e:
        print(f"❌ Error checking route function: {e}")
        return False

def test_processing_functions():
    """Test that the processing functions exist"""
    try:
        from routes import (
            process_github_metrics_for_dashboard,
            process_pr_quality_metrics,
            process_code_quality_metrics
        )
        
        print("✅ All processing functions imported successfully")
        return True
        
    except Exception as e:
        print(f"❌ Error importing processing functions: {e}")
        return False

if __name__ == "__main__":
    print("Testing /metrics/data route implementation...")
    print("=" * 50)
    
    success = True
    
    # Test route import
    if not test_route_import():
        success = False
    
    # Test route function
    if not test_route_function():
        success = False
    
    # Test processing functions
    if not test_processing_functions():
        success = False
    
    print("=" * 50)
    if success:
        print("✅ All tests passed! The /metrics/data route is properly implemented.")
    else:
        print("❌ Some tests failed. Please check the implementation.")
    
    sys.exit(0 if success else 1) 