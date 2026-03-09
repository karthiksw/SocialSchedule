#!/usr/bin/env python3
"""
Copy Sample Data to PostgreSQL Metrics Enhanced Table
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app, db
from sqlalchemy import text

def copy_to_postgresql_metrics():
    """Copy data from regular metrics to PostgreSQL metrics_enhanced"""
    
    app = create_app()
    with app.app_context():
        from models_new import Team, Metric
        
        print("🔄 Copying sample data to PostgreSQL metrics_enhanced table...")
        
        # Get all GitHub and Jira metrics from regular table
        all_metrics = Metric.query.filter(
            Metric.source.in_(['github', 'jira'])
        ).all()
        
        print(f"📊 Found {len(all_metrics)} metrics to copy")
        
        # Copy each metric to PostgreSQL enhanced table
        copied_count = 0
        for metric in all_metrics:
            try:
                # Use text() to properly format the SQL
                db.session.execute(text("""
                    INSERT INTO metrics_enhanced (team_id, source, metric_type, metric_name, value, timestamp)
                    VALUES (:team_id, :source, :metric_type, :metric_name, :value, :timestamp)
                    ON CONFLICT (team_id, source, metric_type, metric_name, timestamp) DO NOTHING
                """), {
                    'team_id': metric.team_id,
                    'source': metric.source,
                    'metric_type': metric.metric_type,
                    'metric_name': metric.metric_name,
                    'value': metric.value,
                    'timestamp': metric.timestamp
                })
                copied_count += 1
            except Exception as e:
                print(f"⚠️ Error copying metric {metric.id}: {e}")
        
        db.session.commit()
        
        print(f"✅ Successfully copied {copied_count} metrics to PostgreSQL enhanced table")
        
        # Verify the copy for team 6 (SecondTeam)
        result = db.session.execute(text("""
            SELECT COUNT(*) FROM metrics_enhanced 
            WHERE team_id = :team_id AND source = 'github'
        """), {'team_id': 6})
        count = result.fetchone()[0]
        
        print(f"📊 Team 6 now has {count} GitHub metrics in PostgreSQL enhanced table")
        
        # Show sample data
        result = db.session.execute(text("""
            SELECT metric_type, metric_name 
            FROM metrics_enhanced 
            WHERE team_id = :team_id AND source = 'github'
            LIMIT 5
        """), {'team_id': 6})
        
        print("📋 Sample metrics for team 6:")
        for row in result.fetchall():
            metric_type, metric_name = row
            print(f"   - {metric_type}: {metric_name}")

if __name__ == '__main__':
    copy_to_postgresql_metrics() 