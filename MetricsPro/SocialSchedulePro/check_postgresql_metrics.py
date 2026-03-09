#!/usr/bin/env python3
"""
Check PostgreSQL Metrics vs Regular Metrics
Compare what's in metrics_enhanced vs metrics table
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app, db
import json

def check_postgresql_vs_regular_metrics():
    """Check what's different between PostgreSQL and regular metrics"""
    
    app = create_app()
    with app.app_context():
        # Import after app context
        from models_new import Team, Metric
        
        team_id = 6  # SecondTeam from the logs
        
        print(f"🔍 Checking team ID: {team_id}")
        
        # Check regular metrics table
        print("\n=== REGULAR METRICS TABLE ===")
        github_metrics = Metric.query.filter_by(team_id=team_id, source='github').all()
        print(f"GitHub metrics count: {len(github_metrics)}")
        
        for metric in github_metrics:
            if metric.metric_type == 'languages':
                data = json.loads(metric.value)
                print(f"Languages: {list(data.keys())}")
            elif metric.metric_type == 'contributors':
                data = json.loads(metric.value)
                print(f"Contributors: {len(data.get('contributors', []))} contributors")
        
        # Check PostgreSQL metrics table
        print("\n=== POSTGRESQL METRICS TABLE ===")
        
        # Raw SQL to check metrics_enhanced table
        result = db.session.execute("""
            SELECT source, metric_type, metric_name, value 
            FROM metrics_enhanced 
            WHERE team_id = :team_id AND source = 'github'
        """, {'team_id': team_id})
        
        pg_metrics = result.fetchall()
        print(f"PostgreSQL GitHub metrics count: {len(pg_metrics)}")
        
        for row in pg_metrics:
            source, metric_type, metric_name, value = row
            try:
                data = json.loads(value) if value else {}
                if metric_type == 'languages':
                    print(f"PG Languages: {list(data.keys())}")
                elif metric_type == 'contributors':
                    contributors = data.get('contributors', [])
                    print(f"PG Contributors: {len(contributors)} contributors")
                    if contributors:
                        print(f"  Names: {contributors[:3]}...")  # First 3 names
            except:
                print(f"PG {metric_type}: (could not parse JSON)")
        
        # Check which metrics are being used in the route
        print("\n=== ROUTE METRICS CHECK ===")
        from datetime import datetime, timedelta
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        # This is what the route actually queries
        route_metrics = db.session.execute("""
            SELECT source, metric_type, metric_name, value 
            FROM metrics_enhanced 
            WHERE team_id = :team_id AND source = :source AND timestamp >= :timestamp
            ORDER BY timestamp DESC
        """, {
            'team_id': team_id,
            'source': 'github', 
            'timestamp': thirty_days_ago
        }).fetchall()
        
        print(f"Route would get {len(route_metrics)} metrics")
        
        # Show what contributors data looks like
        for row in route_metrics:
            source, metric_type, metric_name, value = row
            if metric_type == 'contributors':
                try:
                    data = json.loads(value)
                    print(f"Route Contributors Data Structure:")
                    print(f"  Keys: {list(data.keys())}")
                    contributors = data.get('contributors', [])
                    print(f"  Contributors count: {len(contributors)}")
                    if contributors:
                        print(f"  Sample: {contributors[:2]}")
                except Exception as e:
                    print(f"  Error parsing: {e}")

if __name__ == '__main__':
    check_postgresql_vs_regular_metrics() 