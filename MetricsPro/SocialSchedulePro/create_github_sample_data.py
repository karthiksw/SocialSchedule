#!/usr/bin/env python3
"""
Create comprehensive sample GitHub metrics data
This script generates realistic GitHub metrics including technology breakdown and contributors
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app, db
import json
from datetime import datetime, timedelta
import random

def create_sample_github_metrics():
    """Create comprehensive sample GitHub metrics for all teams"""
    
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
            print(f"🎯 Creating GitHub sample data for team: {team.name} (ID: {team.id})")
            
            # Clear existing GitHub metrics for this team
            existing_metrics = Metric.query.filter_by(team_id=team.id, source='github').all()
            for metric in existing_metrics:
                db.session.delete(metric)
            
            # 1. Languages/Technology Breakdown
            languages_data = {
                'Python': 45230,
                'JavaScript': 32100,
                'TypeScript': 28750,
                'HTML': 15420,
                'CSS': 12180,
                'Java': 8960,
                'Shell': 3240,
                'SQL': 2850,
                'Dockerfile': 1120,
                'YAML': 890
            }
            
            metric = Metric(
                team_id=team.id,
                source='github',
                metric_type='languages',
                metric_name='language_breakdown',
                value=json.dumps(languages_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            
            # 2. Contributors Data
            contributors_data = {
                'total_contributors': 8,
                'contributors': [
                    'alice.johnson@company.com',
                    'bob.smith@company.com',
                    'carol.davis@company.com',
                    'david.wilson@company.com',
                    'emma.brown@company.com',
                    'frank.miller@company.com',
                    'grace.lee@company.com',
                    'henry.garcia@company.com'
                ],
                'active_contributors': 6,
                'contribution_breakdown': {
                    'alice.johnson@company.com': {'commits': 45, 'lines_added': 3420, 'lines_deleted': 1230},
                    'bob.smith@company.com': {'commits': 38, 'lines_added': 2890, 'lines_deleted': 980},
                    'carol.davis@company.com': {'commits': 52, 'lines_added': 4160, 'lines_deleted': 1450},
                    'david.wilson@company.com': {'commits': 31, 'lines_added': 2340, 'lines_deleted': 780},
                    'emma.brown@company.com': {'commits': 29, 'lines_added': 2120, 'lines_deleted': 650},
                    'frank.miller@company.com': {'commits': 22, 'lines_added': 1680, 'lines_deleted': 520}
                }
            }
            
            metric = Metric(
                team_id=team.id,
                source='github',
                metric_type='contributors',
                metric_name='contributor_stats',
                value=json.dumps(contributors_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            
            # 3. Commits Data
            commits_data = {
                'total_commits': 217,
                'developer_commits': {
                    'alice.johnson': 45,
                    'bob.smith': 38,
                    'carol.davis': 52,
                    'david.wilson': 31,
                    'emma.brown': 29,
                    'frank.miller': 22
                },
                'commits_by_month': {
                    '2024-12': 32,
                    '2025-01': 38,
                    '2025-02': 41,
                    '2025-03': 35,
                    '2025-04': 39,
                    '2025-05': 32
                },
                'avg_commits_per_day': 2.4
            }
            
            metric = Metric(
                team_id=team.id,
                source='github',
                metric_type='commits',
                metric_name='commit_statistics',
                value=json.dumps(commits_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            
            # 4. Pull Requests Data
            pr_data = {
                'total_prs': 89,
                'approved_prs': 76,
                'rejected_prs': 8,
                'pending_prs': 5,
                'pr_details': [
                    {
                        'number': 234,
                        'title': 'Add user authentication module',
                        'author': 'alice.johnson',
                        'state': 'merged',
                        'lines_added': 458,
                        'lines_deleted': 23,
                        'changes': 481,
                        'reviewers': ['bob.smith', 'carol.davis'],
                        'review_time_hours': 8.5
                    },
                    {
                        'number': 233,
                        'title': 'Fix database connection pooling',
                        'author': 'bob.smith',
                        'state': 'merged',
                        'lines_added': 124,
                        'lines_deleted': 67,
                        'changes': 191,
                        'reviewers': ['david.wilson'],
                        'review_time_hours': 4.2
                    },
                    {
                        'number': 232,
                        'title': 'Update API documentation',
                        'author': 'carol.davis',
                        'state': 'merged',
                        'lines_added': 89,
                        'lines_deleted': 12,
                        'changes': 101,
                        'reviewers': ['alice.johnson', 'emma.brown'],
                        'review_time_hours': 2.8
                    }
                ],
                'avg_review_time_hours': 5.2,
                'avg_reviewers_per_pr': 1.8
            }
            
            metric = Metric(
                team_id=team.id,
                source='github',
                metric_type='pull_requests',
                metric_name='pr_statistics',
                value=json.dumps(pr_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            
            # 5. Code Statistics
            code_stats_data = {
                'total_files': 324,
                'total_lines': sum(languages_data.values()),
                'avg_file_size': 467,
                'largest_files': [
                    {'file': 'src/database/models.py', 'lines': 1250, 'language': 'Python'},
                    {'file': 'frontend/src/components/Dashboard.tsx', 'lines': 890, 'language': 'TypeScript'},
                    {'file': 'src/api/routes.py', 'lines': 780, 'language': 'Python'},
                    {'file': 'frontend/src/services/ApiService.js', 'lines': 650, 'language': 'JavaScript'},
                    {'file': 'src/utils/data_processor.py', 'lines': 545, 'language': 'Python'}
                ],
                'code_frequency': [
                    {'week': '2025-W01', 'additions': 2340, 'deletions': 890},
                    {'week': '2025-W02', 'additions': 1890, 'deletions': 650},
                    {'week': '2025-W03', 'additions': 2100, 'deletions': 780},
                    {'week': '2025-W04', 'additions': 1750, 'deletions': 420}
                ]
            }
            
            metric = Metric(
                team_id=team.id,
                source='github',
                metric_type='code_statistics',
                metric_name='code_stats',
                value=json.dumps(code_stats_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            
            # 6. Repository Information
            repositories_data = {
                'repositories': [
                    {
                        'name': 'social-schedule-frontend',
                        'language': 'TypeScript',
                        'size_kb': 12450,
                        'contributors': 4,
                        'commits': 89,
                        'last_updated': '2025-06-05T18:30:00Z'
                    },
                    {
                        'name': 'social-schedule-backend',
                        'language': 'Python',
                        'size_kb': 8960,
                        'contributors': 5,
                        'commits': 76,
                        'last_updated': '2025-06-05T16:45:00Z'
                    },
                    {
                        'name': 'social-schedule-database',
                        'language': 'SQL',
                        'size_kb': 2340,
                        'contributors': 3,
                        'commits': 34,
                        'last_updated': '2025-06-04T14:20:00Z'
                    }
                ],
                'total_repositories': 3,
                'total_size_mb': 23.8,
                'most_active_repo': 'social-schedule-frontend'
            }
            
            metric = Metric(
                team_id=team.id,
                source='github',
                metric_type='repositories',
                metric_name='repository_overview',
                value=json.dumps(repositories_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            
            print(f"✅ Created 6 GitHub metric types for team {team.name}")
        
        # Commit all changes
        db.session.commit()
        print("🎉 Sample GitHub metrics created successfully!")
        
        # Print summary
        print("\n📊 Created GitHub Metrics Summary:")
        print("1. Languages - Python, JavaScript, TypeScript breakdown with line counts")
        print("2. Contributors - 8 developers with detailed contribution stats")
        print("3. Commits - 217 total commits with developer breakdown")
        print("4. Pull Requests - 89 PRs with approval/rejection stats")
        print("5. Code Statistics - File counts, sizes, and frequency data")
        print("6. Repositories - 3 repos with detailed metadata")

if __name__ == "__main__":
    create_sample_github_metrics() 