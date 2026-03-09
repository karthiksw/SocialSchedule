#!/usr/bin/env python3
"""
Quick script to create test data for the Performance Insights Dashboard
"""
import sys
import os

# Add the current directory to Python path to import our modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app
from database_new import db
from models_new import Team, MetricEnhanced
from datetime import datetime, timedelta
import json

def create_sample_metrics(team_id=1):
    """Create sample metrics for testing the dashboard"""
    
    with app.app_context():
        print(f"🧪 Creating test data for team {team_id}...")
        
        # Check if team exists
        team = Team.query.get(team_id)
        if not team:
            print(f"❌ Team {team_id} not found")
            return False
        
        print(f"✅ Found team: {team.name}")
        
        # Create sample GitHub metrics
        base_time = datetime.utcnow() - timedelta(days=1)
        
        # 1. Languages metrics
        languages_metric = MetricEnhanced(
            team_id=team_id,
            source='github',
            metric_type='languages',
            metric_name='repository_languages',
            value={
                'Python': 15000,
                'JavaScript': 8500,
                'Java': 12000,
                'TypeScript': 6500,
                'CSS': 3200
            },
            metadata={'repository': 'main-app', 'branch': 'main'},
            timestamp=base_time
        )
        
        # 2. Contributors metrics  
        contributors_metric = MetricEnhanced(
            team_id=team_id,
            source='github',
            metric_type='contributors',
            metric_name='active_contributors',
            value={
                'total_contributors': 8,
                'contributors': ['alice.developer', 'bob.coder', 'charlie.smith', 'diana.dev', 'eve.programmer', 'frank.builder', 'grace.tech', 'henry.maker']
            },
            metadata={'repository': 'main-app', 'period': '30_days'},
            timestamp=base_time
        )
        
        # 3. Commits metrics
        commits_metric = MetricEnhanced(
            team_id=team_id,
            source='github',
            metric_type='commits',
            metric_name='commit_statistics',
            value={
                'total_commits': 234,
                'developer_commits': {
                    'alice.developer': 45,
                    'bob.coder': 38,
                    'charlie.smith': 32,
                    'diana.dev': 28,
                    'eve.programmer': 25,
                    'frank.builder': 22,
                    'grace.tech': 24,
                    'henry.maker': 20
                }
            },
            metadata={'repository': 'main-app', 'period': '30_days'},
            timestamp=base_time
        )
        
        # 4. Pull Requests metrics
        pr_metric = MetricEnhanced(
            team_id=team_id,
            source='github',
            metric_type='pull_requests',
            metric_name='pr_statistics',
            value={
                'total_prs': 56,
                'approved_prs': 48,
                'rejected_prs': 4,
                'pending_prs': 4,
                'pr_details': [
                    {'number': 123, 'author': 'alice.developer', 'changes': 234, 'lines_added': 180, 'lines_deleted': 54},
                    {'number': 124, 'author': 'bob.coder', 'changes': 156, 'lines_added': 98, 'lines_deleted': 58},
                    {'number': 125, 'author': 'charlie.smith', 'changes': 89, 'lines_added': 67, 'lines_deleted': 22}
                ]
            },
            metadata={'repository': 'main-app', 'period': '30_days'},
            timestamp=base_time
        )
        
        # 5. Code statistics
        code_stats_metric = MetricEnhanced(
            team_id=team_id,
            source='github',
            metric_type='code_statistics',
            metric_name='repository_stats',
            value={
                'total_files': 1250,
                'total_lines': 45200,
                'test_coverage': 78.5,
                'documentation_coverage': 65.2
            },
            metadata={'repository': 'main-app'},
            timestamp=base_time
        )
        
        # Add all metrics to the session
        metrics = [languages_metric, contributors_metric, commits_metric, pr_metric, code_stats_metric]
        
        for metric in metrics:
            db.session.add(metric)
        
        # Commit all changes
        db.session.commit()
        
        print(f"✅ Created {len(metrics)} test metrics")
        print("📊 Test data includes:")
        print("   - 45,200 lines of code across 5 technologies")
        print("   - 8 active contributors") 
        print("   - 234 commits")
        print("   - 56 pull requests (48 approved, 4 rejected)")
        print("   - Repository statistics")
        
        return True

if __name__ == '__main__':
    # Create test data for team 1 (FirstTeam)
    success = create_sample_metrics(team_id=1)
    if success:
        print("\n🎉 Test data created successfully!")
        print("🌐 Go to http://localhost:5000 and:")
        print("   1. Select 'FirstTeam' from the dropdown")
        print("   2. Go to the Metrics page")
        print("   3. You should now see populated dashboard with test data")
    else:
        print("\n❌ Failed to create test data") 