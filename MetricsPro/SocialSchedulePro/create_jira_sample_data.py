#!/usr/bin/env python3
"""
Create comprehensive sample Jira metrics data
This script generates realistic Jira metrics for testing the dashboard
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app, db
import json
from datetime import datetime, timedelta
import random

def create_sample_jira_metrics():
    """Create comprehensive sample Jira metrics for all teams"""
    
    app = create_app()
    with app.app_context():
        # Import after app context
        from models_new import Team, Metric
        
        # Get all teams
        teams = Team.query.all()
        
        if not teams:
            print("❌ No teams found. Please create teams first.")
            return
            
        for team in teams:
            print(f"🎯 Creating Jira sample data for team: {team.name} (ID: {team.id})")
            
            # Clear existing Jira metrics for this team
            existing_metrics = Metric.query.filter_by(team_id=team.id, source='jira').all()
            for metric in existing_metrics:
                db.session.delete(metric)
            
            # 1. Issues by Type
            issues_by_type_data = {
                'total_issues': 156,
                'by_type': {
                    'Story': 89,
                    'Bug': 42,
                    'Improvement': 15,
                    'Epic': 6,
                    'Task': 4
                }
            }
            
            metric = Metric(
                team_id=team.id,
                source='jira',
                metric_type='issues_by_type',
                metric_name='total_issues_by_type',
                value=json.dumps(issues_by_type_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            
            # 2. Open vs Closed Trends (last 6 months)
            months = []
            open_issues = []
            closed_issues = []
            
            base_date = datetime.utcnow() - timedelta(days=180)
            for i in range(6):
                month_date = base_date + timedelta(days=30 * i)
                months.append(month_date.strftime('%Y-%m'))
                open_issues.append(random.randint(25, 45))
                closed_issues.append(random.randint(20, 40))
            
            trends_data = {
                'months': months,
                'open_issues': open_issues,
                'closed_issues': closed_issues
            }
            
            metric = Metric(
                team_id=team.id,
                source='jira',
                metric_type='open_closed_trends',
                metric_name='open_closed_trends',
                value=json.dumps(trends_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            
            # 3. Bug Classification
            bug_classification_data = {
                'internal_bugs': 28,
                'user_reported_bugs': 14,
                'total_bugs': 42,
                'details': {
                    'internal_critical': 3,
                    'internal_high': 8,
                    'internal_medium': 12,
                    'internal_low': 5,
                    'user_critical': 1,
                    'user_high': 4,
                    'user_medium': 6,
                    'user_low': 3
                }
            }
            
            metric = Metric(
                team_id=team.id,
                source='jira',
                metric_type='bug_classification',
                metric_name='bug_classification',
                value=json.dumps(bug_classification_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            
            # 4. Story Points Completed per Developer
            developers = ['Alice Johnson', 'Bob Smith', 'Carol Davis', 'David Wilson', 'Emma Brown']
            story_points_data = {}
            
            for dev in developers:
                story_points_data[dev] = {
                    'total_points': random.randint(45, 85),
                    'completed_stories': random.randint(8, 15),
                    'avg_points_per_story': round(random.uniform(3.5, 8.2), 1),
                    'sprint_velocity': random.randint(20, 35)
                }
            
            metric = Metric(
                team_id=team.id,
                source='jira',
                metric_type='story_points_completed',
                metric_name='story_points_per_developer',
                value=json.dumps(story_points_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            
            # 5. Sprint Performance
            current_sprint = datetime.utcnow().strftime('Sprint %Y-W%U')
            sprint_data = {
                'current_sprint': current_sprint,
                'planned_points': 120,
                'completed_points': 98,
                'completion_rate': 81.7,
                'days_remaining': 3,
                'burndown': [120, 105, 89, 76, 58, 42, 28, 15, 8, 2],
                'daily_capacity': [12, 12, 10, 8, 12, 11, 9, 8, 7, 2],
                'team_velocity_trend': [88, 92, 85, 98, 103, 96]
            }
            
            metric = Metric(
                team_id=team.id,
                source='jira',
                metric_type='sprint_performance',
                metric_name='current_sprint_metrics',
                value=json.dumps(sprint_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            
            # 6. Issue Resolution Time
            resolution_data = {
                'avg_resolution_days': {
                    'Bug': 2.3,
                    'Story': 5.7,
                    'Improvement': 4.1,
                    'Task': 1.8
                },
                'sla_compliance': {
                    'critical': 92.3,
                    'high': 87.5,
                    'medium': 94.2,
                    'low': 98.1
                },
                'resolution_distribution': {
                    'same_day': 15,
                    'within_week': 68,
                    'within_month': 92,
                    'over_month': 8
                }
            }
            
            metric = Metric(
                team_id=team.id,
                source='jira',
                metric_type='resolution_time',
                metric_name='issue_resolution_metrics',
                value=json.dumps(resolution_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            
            # 7. Team Workload Distribution
            workload_data = {
                'assignee_distribution': {
                    'Alice Johnson': {'assigned': 12, 'in_progress': 3, 'completed': 24},
                    'Bob Smith': {'assigned': 8, 'in_progress': 4, 'completed': 19},
                    'Carol Davis': {'assigned': 10, 'in_progress': 2, 'completed': 22},
                    'David Wilson': {'assigned': 6, 'in_progress': 5, 'completed': 16},
                    'Emma Brown': {'assigned': 9, 'in_progress': 1, 'completed': 18},
                    'Unassigned': {'assigned': 5, 'in_progress': 0, 'completed': 0}
                },
                'priority_breakdown': {
                    'critical': 3,
                    'high': 15,
                    'medium': 28,
                    'low': 4
                }
            }
            
            metric = Metric(
                team_id=team.id,
                source='jira',
                metric_type='workload_distribution',
                metric_name='team_workload_metrics',
                value=json.dumps(workload_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            
            print(f"✅ Created 7 Jira metric types for team {team.name}")
        
        # Commit all changes
        db.session.commit()
        print("🎉 Sample Jira metrics created successfully!")
        
        # Print summary
        print("\n📊 Created Jira Metrics Summary:")
        print("1. Issues by Type - Distribution of Stories, Bugs, Improvements")
        print("2. Open vs Closed Trends - 6-month trend analysis")
        print("3. Bug Classification - Internal vs User-reported bugs")
        print("4. Story Points Completed - Per developer performance")
        print("5. Sprint Performance - Current sprint progress & burndown")
        print("6. Issue Resolution Time - SLA compliance & resolution metrics")
        print("7. Team Workload Distribution - Assignment and priority breakdown")

if __name__ == "__main__":
    create_sample_jira_metrics() 