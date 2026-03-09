#!/usr/bin/env python3
"""
Quick Fix Test - Verify contributors are working
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app
import json

def test_contributors_working():
    """Test that contributors are working in the dashboard"""
    
    app = create_app()
    
    with app.app_context():
        # Import after app context
        from models_new import Team, Metric
        from routes import process_github_metrics_for_dashboard
        from datetime import datetime, timedelta
        
        team_id = 2  # Development Team 2
        
        # Get metrics like the route does
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        # Query PostgreSQL metrics like the route does
        from database_new import db
        
        result = db.session.execute("""
            SELECT source, metric_type, metric_name, value, timestamp
            FROM metrics_enhanced 
            WHERE team_id = :team_id AND source = 'github' AND timestamp >= :timestamp
            ORDER BY timestamp DESC
        """, {
            'team_id': team_id,
            'source': 'github',
            'timestamp': thirty_days_ago
        })
        
        pg_metrics = []
        for row in result.fetchall():
            source, metric_type, metric_name, value, timestamp = row
            pg_metrics.append({
                'source': source,
                'metric_type': metric_type,
                'metric_name': metric_name,
                'value': value,
                'timestamp': timestamp
            })
        
        print(f"📊 Found {len(pg_metrics)} PostgreSQL metrics")
        
        # Process the data like the route does
        dashboard_data = process_github_metrics_for_dashboard(pg_metrics)
        
        print(f"\n✅ Dashboard Data Processed:")
        print(f"   - Total lines of code: {dashboard_data['total_lines_of_code']:,}")
        print(f"   - Technologies: {len(dashboard_data['lines_by_technology'])}")
        print(f"   - Active contributors: {dashboard_data['active_contributors']}")
        print(f"   - Contributor names: {len(dashboard_data['contributor_names'])}")
        print(f"   - Total commits: {dashboard_data['total_commits']}")
        
        if dashboard_data['contributor_names']:
            print(f"\n👥 Contributors:")
            for i, contributor in enumerate(dashboard_data['contributor_names'][:5], 1):
                print(f"   {i}. {contributor}")
        
        if dashboard_data['lines_by_technology']:
            print(f"\n💻 Top Technologies:")
            for i, (tech, lines) in enumerate(list(dashboard_data['lines_by_technology'].items())[:5], 1):
                print(f"   {i}. {tech}: {lines:,} lines")
        
        # Show what will be passed to template
        print(f"\n🎯 Template Data Structure:")
        print(f"   - dashboard_data['contributor_names']: {type(dashboard_data['contributor_names'])} with {len(dashboard_data['contributor_names'])} items")
        print(f"   - dashboard_data['lines_by_technology']: {type(dashboard_data['lines_by_technology'])} with {len(dashboard_data['lines_by_technology'])} items")
        
        return dashboard_data

if __name__ == '__main__':
    test_contributors_working() 