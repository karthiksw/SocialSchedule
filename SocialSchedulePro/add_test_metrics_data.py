#!/usr/bin/env python3
"""
Add realistic test metrics data for team1 to demonstrate dashboard functionality
"""

import sys
import os
import json
from datetime import datetime, timedelta
import random

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def add_test_metrics_data():
    """Add realistic test data to team1 metrics"""
    
    print("🎯 ADDING TEST METRICS DATA FOR TEAM1")
    print("=" * 50)
    
    try:
        from app import app
        from database_new import db
        from models_new import Team, MetricEnhanced
        
        with app.app_context():
            team1 = Team.query.get(1)
            
            if not team1:
                print("   ❌ Team1 not found!")
                return False
            
            print(f"   Team: {team1.name} (ID: {team1.id})")
            
            # Check existing metrics
            existing_metrics = MetricEnhanced.query.filter_by(
                team_id=team1.id,
                source='github'
            ).filter(
                MetricEnhanced.metric_name.like('%test%')
            ).count()
            
            print(f"   Existing test metrics: {existing_metrics}")
            
            # Generate realistic test data
            current_time = datetime.utcnow()
            
            test_metrics = []
            
            # 1. Commits with realistic data
            commits_data = {
                'total_commits': 245,
                'developer_commits': {
                    'john.doe': 89,
                    'jane.smith': 67,
                    'mike.wilson': 54,
                    'sarah.jones': 35
                },
                'commits_by_month': {
                    '2025-01': 45,
                    '2025-02': 52,
                    '2025-03': 48,
                    '2025-04': 38,
                    '2025-05': 42,
                    '2025-06': 20
                },
                'repository': 'demo-project',
                'latest_commit_date': '2025-06-05T10:30:00Z',
                'earliest_commit_date': '2024-12-01T09:15:00Z'
            }
            
            test_metrics.append({
                'metric_type': 'commits_summary',
                'metric_name': 'demo-project_commits_summary_test',
                'value': commits_data,
                'metadata': {
                    'repository': 'demo-project',
                    'owner': 'testorg',
                    'collection_method': 'test_data',
                    'api_version': 'v3',
                    'is_aggregated_summary': True,
                    'individual_commits_count': 245
                }
            })
            
            # 2. Pull Requests with realistic data
            pr_data = {
                'total_prs': 67,
                'merged_prs': 58,
                'open_prs': 5,
                'closed_prs': 4,
                'pr_authors': {
                    'john.doe': 23,
                    'jane.smith': 18,
                    'mike.wilson': 15,
                    'sarah.jones': 11
                },
                'repository': 'demo-project',
                'review_metrics': {
                    'total_reviews': 134,
                    'avg_reviewers_per_pr': 2.1,
                    'avg_time_to_first_review_hours': 4.5,
                    'prs_with_reviews': 62
                },
                'comment_metrics': {
                    'total_review_comments': 289,
                    'avg_comments_per_pr': 4.8,
                    'discussion_depth': {
                        'light': 23,
                        'moderate': 32,
                        'heavy': 12
                    }
                },
                'timing_metrics': {
                    'avg_merge_time_hours': 18.5,
                    'fastest_merge_hours': 2.1,
                    'slowest_merge_hours': 72.3
                },
                'rejection_metrics': {
                    'rejection_rate': 6.0,
                    'total_rejected': 4,
                    'common_rejection_reasons': {
                        'failed_tests': 2,
                        'needs_changes': 1,
                        'conflicts': 1
                    }
                },
                'avg_lines_per_pr': 156.7
            }
            
            test_metrics.append({
                'metric_type': 'pull_requests_quality',
                'metric_name': 'demo-project_pull_requests_quality_test',
                'value': pr_data,
                'metadata': {
                    'repository': 'demo-project',
                    'owner': 'testorg',
                    'collection_method': 'test_data',
                    'api_version': 'v3',
                    'metrics_included': ['review_metrics', 'comment_metrics', 'timing_metrics', 'rejection_metrics']
                }
            })
            
            # 3. Code Quality metrics
            code_quality_data = {
                'complexity_analysis': {
                    'avg_complexity_score': 6.8,
                    'high_complexity_files': 12,
                    'complexity_trend': 'improving'
                },
                'commit_patterns': {
                    'feature_commits': 145,
                    'bug_fix_commits': 67,
                    'refactor_commits': 23,
                    'documentation_commits': 10
                },
                'code_churn': {
                    'avg_lines_changed_per_commit': 45.2,
                    'files_with_high_churn': 8,
                    'churn_trend': 'stable'
                },
                'quality_score': 'good',
                'repository': 'demo-project'
            }
            
            test_metrics.append({
                'metric_type': 'code_quality',
                'metric_name': 'demo-project_code_quality_test',
                'value': code_quality_data,
                'metadata': {
                    'repository': 'demo-project',
                    'owner': 'testorg',
                    'collection_method': 'test_data',
                    'analysis_period_days': 180
                }
            })
            
            # 4. Code Frequency metrics
            code_frequency_data = {
                'weekly_stats': {
                    'avg_additions': 1250,
                    'avg_deletions': 890,
                    'net_change': 360
                },
                'monthly_totals': {
                    'total_additions': 5420,
                    'total_deletions': 3860,
                    'net_lines': 1560
                },
                'activity_trends': {
                    'trend': 'increasing',
                    'peak_activity_day': 'Tuesday',
                    'active_hours': '09:00-17:00'
                },
                'repository': 'demo-project'
            }
            
            test_metrics.append({
                'metric_type': 'code_frequency',
                'metric_name': 'demo-project_code_frequency_test',
                'value': code_frequency_data,
                'metadata': {
                    'repository': 'demo-project',
                    'owner': 'testorg',
                    'collection_method': 'test_data',
                    'analysis_period_days': 30
                }
            })
            
            # 5. File Change Patterns
            file_patterns_data = {
                'file_changes': {
                    'src/main.py': 45,
                    'src/utils.py': 32,
                    'tests/test_main.py': 28,
                    'README.md': 15,
                    'config/settings.py': 12
                },
                'file_extensions': {
                    '.py': 142,
                    '.js': 67,
                    '.md': 23,
                    '.yml': 15,
                    '.json': 8
                },
                'directory_changes': {
                    'src/': 156,
                    'tests/': 89,
                    'config/': 23,
                    'docs/': 15
                },
                'frequently_changed_files': [
                    {'file': 'src/main.py', 'changes': 45},
                    {'file': 'src/utils.py', 'changes': 32},
                    {'file': 'tests/test_main.py', 'changes': 28}
                ],
                'file_change_types': {
                    'additions': 167,
                    'modifications': 89,
                    'deletions': 12,
                    'renames': 5
                },
                'hotspot_analysis': {
                    'critical_files': 8,
                    'maintenance_burden': 'medium',
                    'refactor_candidates': ['src/legacy.py', 'utils/old_parser.py']
                },
                'commits_analyzed': 245,
                'repository': 'demo-project'
            }
            
            test_metrics.append({
                'metric_type': 'file_change_patterns',
                'metric_name': 'demo-project_file_changes_test',
                'value': file_patterns_data,
                'metadata': {
                    'repository': 'demo-project',
                    'owner': 'testorg',
                    'collection_method': 'test_data',
                    'analysis_period_days': 180,
                    'commits_analyzed': 245
                }
            })
            
            # 6. Languages data
            languages_data = {
                'Python': 15420,
                'JavaScript': 8950,
                'HTML': 3240,
                'CSS': 1890,
                'YAML': 567
            }
            
            test_metrics.append({
                'metric_type': 'languages',
                'metric_name': 'demo-project_languages_test',
                'value': languages_data,
                'metadata': {
                    'repository': 'demo-project',
                    'owner': 'testorg',
                    'collection_method': 'test_data'
                }
            })
            
            # 7. Contributors data
            contributors_data = {
                'contributors': [
                    {'login': 'john.doe', 'contributions': 89, 'name': 'John Doe'},
                    {'login': 'jane.smith', 'contributions': 67, 'name': 'Jane Smith'},
                    {'login': 'mike.wilson', 'contributions': 54, 'name': 'Mike Wilson'},
                    {'login': 'sarah.jones', 'contributions': 35, 'name': 'Sarah Jones'}
                ],
                'total_contributors': 4,
                'active_contributors_last_month': 4,
                'repository': 'demo-project'
            }
            
            test_metrics.append({
                'metric_type': 'contributors',
                'metric_name': 'demo-project_contributors_test',
                'value': contributors_data,
                'metadata': {
                    'repository': 'demo-project',
                    'owner': 'testorg',
                    'collection_method': 'test_data'
                }
            })
            
            print(f"\n   📊 Creating {len(test_metrics)} test metrics...")
            
            # Insert test metrics
            for metric_data in test_metrics:
                new_metric = MetricEnhanced(
                    team_id=team1.id,
                    source='github',
                    metric_type=metric_data['metric_type'],
                    metric_name=metric_data['metric_name'],
                    value=metric_data['value'],
                    metric_metadata=metric_data['metadata'],
                    timestamp=current_time
                )
                
                db.session.add(new_metric)
                print(f"     ✅ Added {metric_data['metric_type']}: {metric_data['metric_name']}")
            
            # Commit the changes
            db.session.commit()
            
            print(f"\n   🎉 Successfully added {len(test_metrics)} test metrics!")
            print(f"   📈 Dashboard should now show:")
            print(f"     - Total Commits: {commits_data['total_commits']}")
            print(f"     - Total PRs: {pr_data['total_prs']}")
            print(f"     - Active Contributors: {contributors_data['total_contributors']}")
            print(f"     - Languages: {len(languages_data)}")
            print(f"     - Avg PR Merge Time: {pr_data['timing_metrics']['avg_merge_time_hours']} hours")
            
            print(f"\n   🔄 Next steps:")
            print(f"     1. Refresh the dashboard page")
            print(f"     2. Verify non-zero values are displayed")
            print(f"     3. Check all dashboard cards for data")
            
            return True
                
    except Exception as e:
        print(f"❌ Failed to add test data: {e}")
        import traceback
        print("Full traceback:")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = add_test_metrics_data()
    exit_code = 0 if success else 1
    sys.exit(exit_code) 