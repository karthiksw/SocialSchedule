#!/usr/bin/env python3
"""
Validate UI Components and Fix Data Processing
Check what's actually in the database and ensure UI matches the services
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app, db
from sqlalchemy import text
import json

def validate_ui_and_data():
    """Validate UI components and data processing"""
    
    app = create_app()
    with app.app_context():
        from models_new import Team
        
        print("🔍 VALIDATING UI AND DATA STRUCTURE")
        print("="*50)
        
        # Check what's actually in the PostgreSQL metrics_enhanced table
        team_id = 2  # Development Team 2 from logs
        
        print(f"\n📊 Checking real data for team {team_id}...")
        
        # Get actual GitHub metrics from PostgreSQL
        result = db.session.execute(text("""
            SELECT metric_type, metric_name, value 
            FROM metrics_enhanced 
            WHERE team_id = :team_id AND source = 'github'
            LIMIT 10
        """), {'team_id': team_id})
        
        print("\n🗄️  REAL DATA STRUCTURE:")
        print("-" * 30)
        
        languages_data = {}
        contributors_data = {}
        commits_data = {}
        
        for row in result.fetchall():
            metric_type, metric_name, value = row
            print(f"Type: {metric_type}, Name: {metric_name}")
            
            try:
                data = json.loads(value) if value else {}
                
                if metric_type == 'languages':
                    languages_data[metric_name] = data
                    print(f"  Languages sample: {list(data.keys())[:5]}")
                    
                elif metric_type == 'contributors':
                    contributors_data[metric_name] = data
                    if isinstance(data, dict):
                        print(f"  Contributors keys: {list(data.keys())}")
                    elif isinstance(data, list):
                        print(f"  Contributors count: {len(data)}")
                    
                elif metric_type == 'commits':
                    commits_data[metric_name] = data
                    if 'total_commits' in data:
                        print(f"  Total commits: {data['total_commits']}")
                        
            except Exception as e:
                print(f"  Could not parse: {str(e)[:50]}")
        
        print("\n📋 DETAILED DATA ANALYSIS:")
        print("-" * 30)
        
        # Analyze languages data structure
        if languages_data:
            print("🔤 Languages Data:")
            for name, data in languages_data.items():
                print(f"  {name}: {type(data)} with keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
                if isinstance(data, dict):
                    # Check if it's the wrong format (total_bytes, language_count)
                    if 'total_bytes' in data or 'language_count' in data:
                        print(f"    ❌ WRONG FORMAT: {data}")
                    else:
                        # Check if it has actual language names
                        lang_sample = list(data.keys())[:3]
                        print(f"    ✅ Sample languages: {lang_sample}")
        
        # Analyze contributors data structure  
        if contributors_data:
            print("\n👥 Contributors Data:")
            for name, data in contributors_data.items():
                print(f"  {name}: {type(data)}")
                if isinstance(data, dict):
                    if 'contributors' in data:
                        contributors = data['contributors']
                        print(f"    Contributors list: {contributors[:3] if isinstance(contributors, list) else type(contributors)}")
                    print(f"    Keys: {list(data.keys())}")
                elif isinstance(data, list):
                    print(f"    Direct list with {len(data)} items: {data[:2]}")
        
        # Check what the processing function should expect
        print(f"\n🔧 PROCESSING FUNCTION EXPECTATIONS:")
        print("-" * 30)
        
        # Show what the route processing expects vs what we have
        from routes import process_github_metrics_for_dashboard
        
        # Create mock data that matches real structure
        mock_metrics = []
        for row in db.session.execute(text("""
            SELECT metric_type, metric_name, value, timestamp
            FROM metrics_enhanced 
            WHERE team_id = :team_id AND source = 'github'
            LIMIT 5
        """), {'team_id': team_id}):
            metric_type, metric_name, value, timestamp = row
            mock_metrics.append({
                'metric_type': metric_type,
                'metric_name': metric_name, 
                'value': value,
                'timestamp': timestamp
            })
        
        print(f"Processing {len(mock_metrics)} mock metrics...")
        try:
            result = process_github_metrics_for_dashboard(mock_metrics)
            print(f"Result: {result}")
        except Exception as e:
            print(f"❌ Processing failed: {e}")
        
        # Check if UI components exist
        print(f"\n🎨 UI COMPONENTS CHECK:")
        print("-" * 30)
        
        try:
            with open('templates/metrics.html', 'r') as f:
                template_content = f.read()
            
            ui_checks = {
                'Contributors Chart': 'contributorsChart' in template_content,
                'Contributors Grid': 'contributors-grid' in template_content,
                'Jira Section': 'jira-section' in template_content,
                'Technology Chart': 'lines_by_technology' in template_content,
                'Chart.js Script': 'Chart(' in template_content
            }
            
            for component, exists in ui_checks.items():
                status = "✅" if exists else "❌"
                print(f"  {status} {component}")
                
        except Exception as e:
            print(f"❌ Could not check UI components: {e}")

if __name__ == '__main__':
    validate_ui_and_data() 