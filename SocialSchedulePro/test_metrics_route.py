#!/usr/bin/env python3
"""Test the metrics route directly to see the actual server response"""

import sys
import os

# Add current directory to path
sys.path.insert(0, '.')

from database_new import create_app
from flask import session

def test_metrics_route():
    """Test accessing the metrics route directly"""
    app = create_app()
    
    with app.test_client() as client:
        # Set team selection in session
        with client.session_transaction() as sess:
            sess['selected_team_id'] = 1  # Use team 1
        
        # Try to access metrics
        response = client.get('/metrics?days=30')
        print(f'Status Code: {response.status_code}')
        print(f'Headers: {dict(response.headers)}')
        
        if response.status_code == 302:
            print(f'Redirect Location: {response.location}')
        elif response.status_code == 200:
            print('SUCCESS: Page loaded properly')
            print('Response contains:')
            content = response.get_data(as_text=True)
            if 'PostgreSQL unavailable' in content:
                print('❌ Found "PostgreSQL unavailable" in response')
            else:
                print('✅ No "PostgreSQL unavailable" found in response')
            
            if 'empty dashboard' in content:
                print('❌ Found "empty dashboard" in response')
            else:
                print('✅ No "empty dashboard" found in response')
                
            print('First 300 chars of response:')
            print(content[:300])
        else:
            print(f'❌ Unexpected status code: {response.status_code}')
            print('Response data:')
            print(response.get_data(as_text=True)[:500])

if __name__ == '__main__':
    test_metrics_route() 