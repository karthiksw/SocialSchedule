#!/usr/bin/env python3
"""
Fix Metrics Route to Use Correct Data Source
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def fix_metrics_route():
    """Fix the metrics route to use regular metrics table instead of metrics_enhanced"""
    
    # Read the current routes.py file
    with open('routes.py', 'r') as f:
        content = f.read()
    
    # Look for PostgreSQL query patterns and replace with regular Metric model queries
    if 'FROM metrics_enhanced' in content:
        print("🔍 Found PostgreSQL metrics_enhanced queries")
        
        # Replace PostgreSQL query with regular SQLAlchemy query
        # This pattern should appear in the metrics route
        old_pattern = '''github_metrics = db.session.execute("""
            SELECT source, metric_type, metric_name, value, timestamp
            FROM metrics_enhanced
            WHERE team_id = :team_id AND source = :source AND timestamp >= :timestamp
            ORDER BY timestamp DESC
        """, {
            'team_id': team_id,
            'source': 'github',
            'timestamp': thirty_days_ago
        }).fetchall()'''
        
        new_pattern = '''github_metrics = Metric.query.filter_by(
            team_id=team_id, 
            source='github'
        ).filter(
            Metric.timestamp >= thirty_days_ago
        ).order_by(Metric.timestamp.desc()).all()'''
        
        if old_pattern in content:
            content = content.replace(old_pattern, new_pattern)
            print("✅ Replaced PostgreSQL query with regular SQLAlchemy query")
        else:
            print("⚠️ Exact pattern not found, looking for similar patterns...")
            
            # Look for similar patterns
            if 'metrics_enhanced' in content:
                lines = content.split('\n')
                for i, line in enumerate(lines):
                    if 'metrics_enhanced' in line and 'github' in line:
                        print(f"Found metrics_enhanced usage at line {i+1}: {line.strip()}")
        
        # Write the updated content back
        with open('routes.py', 'w') as f:
            f.write(content)
        
        print("✅ Routes.py updated to use regular metrics table")
    else:
        print("❌ No metrics_enhanced queries found in routes.py")

if __name__ == '__main__':
    fix_metrics_route() 