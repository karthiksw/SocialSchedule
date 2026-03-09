#!/usr/bin/env python3
"""
Debug script to understand the safe_strftime filter registration issue
"""

print("=== DEBUGGING SAFE_STRFTIME FILTER ISSUE ===")

# Test 1: Check if create_app() registers filters correctly
print("\n--- Test 1: Direct create_app() test ---")
from database_new import create_app
app1 = create_app()
print(f"App1 filters: {[f for f in app1.jinja_env.filters.keys() if 'safe' in f]}")
print(f"safe_strftime in app1: {'safe_strftime' in app1.jinja_env.filters}")

# Test 2: Check main app from app.py
print("\n--- Test 2: Import app from app.py ---")
try:
    from app import app as app2
    print(f"App2 filters: {[f for f in app2.jinja_env.filters.keys() if 'safe' in f]}")
    print(f"safe_strftime in app2: {'safe_strftime' in app2.jinja_env.filters}")
except Exception as e:
    print(f"Error importing app: {e}")

# Test 3: Try manual filter registration
print("\n--- Test 3: Manual filter registration ---")
from flask import Flask

app3 = Flask(__name__)

@app3.template_filter('safe_strftime')
def safe_strftime_filter(dt, format_str='%B %d, %Y at %I:%M %p'):
    """Safely format datetime, handling both datetime objects and strings"""
    if not dt:
        return 'Never'
    
    # If it's already a datetime object
    if hasattr(dt, 'strftime'):
        return dt.strftime(format_str)
    
    # If it's a string, try to parse it
    if isinstance(dt, str):
        try:
            from datetime import datetime
            # Try different common formats
            for fmt in ['%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S.%f', '%Y-%m-%dT%H:%M:%S']:
                try:
                    parsed_dt = datetime.strptime(dt, fmt)
                    return parsed_dt.strftime(format_str)
                except ValueError:
                    continue
            return dt  # If parsing fails, return as-is
        except:
            return str(dt)
    
    return str(dt)  # Fallback

print(f"App3 safe_strftime: {'safe_strftime' in app3.jinja_env.filters}")

# Test 4: Check if the issue is with app context
print("\n--- Test 4: Template rendering test ---")
from datetime import datetime

test_template = "{{ test_date|safe_strftime('%b %d, %Y') }}"

with app3.app_context():
    try:
        from flask import render_template_string
        result = render_template_string(test_template, test_date=datetime.now())
        print(f"Template render successful: {result}")
    except Exception as e:
        print(f"Template render failed: {e}")

print("\n=== END DEBUG ===") 