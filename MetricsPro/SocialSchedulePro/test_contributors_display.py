#!/usr/bin/env python3
"""
Test Contributors Display
Verify that the contributors and technology data show up properly in the web interface
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app
import json

def test_contributors_display():
    """Test that contributors display properly by simulating the metrics route"""
    
    app = create_app()
    
    with app.app_context():
        with app.test_client() as client:
            # Set session for team selection
            with client.session_transaction() as sess:
                sess['selected_team_id'] = 2  # Development Team 2
            
            # Make request to metrics page
            response = client.get('/metrics')
            
            # Check if the request was successful
            if response.status_code == 200:
                html_content = response.get_data(as_text=True)
                
                print("✅ Metrics page loaded successfully!")
                print(f"Response length: {len(html_content)} characters")
                
                # Check for contributors data
                if 'contributors' in html_content.lower():
                    print("✅ Contributors section found in HTML!")
                else:
                    print("❌ Contributors section NOT found in HTML")
                
                # Check for specific contributor names
                contributors_found = []
                test_contributors = ['alice.johnson', 'bob.smith', 'carol.davis', 'david.wilson']
                
                for contributor in test_contributors:
                    if contributor in html_content:
                        contributors_found.append(contributor)
                
                if contributors_found:
                    print(f"✅ Found {len(contributors_found)} contributors: {contributors_found}")
                else:
                    print("❌ No specific contributor names found in HTML")
                
                # Check for technology breakdown
                tech_found = []
                technologies = ['Python', 'JavaScript', 'TypeScript', 'HTML', 'CSS']
                
                for tech in technologies:
                    if tech in html_content:
                        tech_found.append(tech)
                
                if tech_found:
                    print(f"✅ Found {len(tech_found)} technologies: {tech_found}")
                else:
                    print("❌ No technologies found in HTML")
                
                # Check for line counts
                if '45,230' in html_content or '45230' in html_content:
                    print("✅ Python line count found!")
                else:
                    print("❌ Python line count NOT found")
                
                if '32,100' in html_content or '32100' in html_content:
                    print("✅ JavaScript line count found!")
                else:
                    print("❌ JavaScript line count NOT found")
                
                # Check for total contributors count
                if '8 contributors' in html_content:
                    print("✅ Total contributors count found!")
                else:
                    print("❌ Total contributors count NOT found")
                
            else:
                print(f"❌ Metrics page failed to load: {response.status_code}")
                print(f"Error: {response.get_data(as_text=True)}")

if __name__ == "__main__":
    test_contributors_display() 