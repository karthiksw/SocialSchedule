#!/usr/bin/env python3
"""
Check Data Sources and Fix the Metrics Enhanced Table
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app, db
import json
from datetime import datetime

def check_and_fix_data_sources():
    """Check what's different between metrics tables and fix it"""
    
    app = create_app()
    with app.app_context():
        from models_new import Team, Metric
        
        team_id = 6  # SecondTeam from logs
        
        print(f"🔍 Checking data sources for team {team_id}")
        
        # Check regular metrics table
        regular_metrics = Metric.query.filter_by(team_id=team_id, source='github').all()
        print(f"📊 Regular metrics table: {len(regular_metrics)} records")
        
        # Check PostgreSQL metrics_enhanced table
        result = db.session.execute("""
            SELECT COUNT(*) FROM metrics_enhanced 
            WHERE team_id = :team_id AND source = 'github'
        """, {'team_id': team_id})
        pg_count = result.fetchone()[0]
        print(f"📊 PostgreSQL metrics_enhanced table: {pg_count} records")
        
        if len(regular_metrics) > 0 and pg_count == 0:
            print("🚨 Issue found: Regular metrics has data, but PostgreSQL enhanced is empty!")
            print("💡 Solution: Copy data from regular metrics to PostgreSQL enhanced")
            
            # Copy data from regular metrics to PostgreSQL enhanced
            for metric in regular_metrics:
                db.session.execute("""
                    INSERT INTO metrics_enhanced (team_id, source, metric_type, metric_name, value, timestamp)
                    VALUES (:team_id, :source, :metric_type, :metric_name, :value, :timestamp)
                    ON CONFLICT DO NOTHING
                """, {
                    'team_id': metric.team_id,
                    'source': metric.source,
                    'metric_type': metric.metric_type,
                    'metric_name': metric.metric_name,
                    'value': metric.value,
                    'timestamp': metric.timestamp
                })
            
            db.session.commit()
            
            # Verify the copy worked
            result = db.session.execute("""
                SELECT COUNT(*) FROM metrics_enhanced 
                WHERE team_id = :team_id AND source = 'github'
            """, {'team_id': team_id})
            new_count = result.fetchone()[0]
            print(f"✅ Successfully copied {new_count} records to PostgreSQL enhanced table")
            
        elif pg_count > 0:
            print("📊 PostgreSQL enhanced table has data, checking content...")
            
            # Check what's in PostgreSQL enhanced
            result = db.session.execute("""
                SELECT metric_type, metric_name, value 
                FROM metrics_enhanced 
                WHERE team_id = :team_id AND source = 'github'
                LIMIT 3
            """, {'team_id': team_id})
            
            for row in result.fetchall():
                metric_type, metric_name, value = row
                try:
                    data = json.loads(value) if value else {}
                    if metric_type == 'languages':
                        langs = list(data.keys())[:3]
                        print(f"   Languages sample: {langs}")
                    elif metric_type == 'contributors':
                        contributors = data.get('contributors', [])
                        print(f"   Contributors count: {len(contributors)}")
                except:
                    print(f"   {metric_type}: (could not parse)")
        
        # Copy to all teams that might need it
        all_teams = Team.query.all()
        for team in all_teams:
            if team.id != team_id:  # Already processed team_id above
                team_metrics = Metric.query.filter_by(team_id=team.id, source='github').all()
                if len(team_metrics) > 0:
                    # Check if already exists in enhanced
                    result = db.session.execute("""
                        SELECT COUNT(*) FROM metrics_enhanced 
                        WHERE team_id = :team_id AND source = 'github'
                    """, {'team_id': team.id})
                    existing_count = result.fetchone()[0]
                    
                    if existing_count == 0:
                        print(f"📋 Copying data for team {team.id} ({team.name})")
                        for metric in team_metrics:
                            db.session.execute("""
                                INSERT INTO metrics_enhanced (team_id, source, metric_type, metric_name, value, timestamp)
                                VALUES (:team_id, :source, :metric_type, :metric_name, :value, :timestamp)
                                ON CONFLICT DO NOTHING
                            """, {
                                'team_id': metric.team_id,
                                'source': metric.source,
                                'metric_type': metric.metric_type,
                                'metric_name': metric.metric_name,
                                'value': metric.value,
                                'timestamp': metric.timestamp
                            })
                        db.session.commit()
        
        print("✅ Data source sync completed!")

if __name__ == '__main__':
    check_and_fix_data_sources() 