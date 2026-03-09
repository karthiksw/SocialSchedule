import pytest
from datetime import datetime, timedelta, UTC
import json
from services.postgresql_metrics_service import PostgreSQLMetricsService
from models_new import Metric, db

@pytest.fixture
def metrics_service(app):
    return PostgreSQLMetricsService()

@pytest.fixture
def sample_github_data(app, team_id=1):
    """Create sample GitHub metrics data for testing"""
    # Current time for reference
    now = datetime.now(UTC)
    
    # Create test data spanning last 10 days
    metrics = []
    
    # PR data from 8 days ago
    old_pr_data = {
        'total_prs': 2,
        'pr_details': [
            {
                'number': 1,
                'title': 'Old PR',
                'created_at': (now - timedelta(days=8)).isoformat(),
                'author': 'test_user'
            }
        ]
    }
    metrics.append(
        Metric(
            team_id=team_id,
            source='github',
            metric_type='pull_requests',
            metric_name='test_repo_prs',
            value=json.dumps(old_pr_data),
            metadata=json.dumps({'repo': 'test_repo'}),
            timestamp=now
        )
    )
    
    # PR data from 5 days ago
    recent_pr_data = {
        'total_prs': 3,
        'pr_details': [
            {
                'number': 2,
                'title': 'Recent PR',
                'created_at': (now - timedelta(days=5)).isoformat(),
                'author': 'test_user'
            }
        ]
    }
    metrics.append(
        Metric(
            team_id=team_id,
            source='github',
            metric_type='pull_requests',
            metric_name='test_repo_prs',
            value=json.dumps(recent_pr_data),
            metadata=json.dumps({'repo': 'test_repo'}),
            timestamp=now
        )
    )
    
    # Commit data with mixed dates
    commit_data = {
        'total_commits': 5,
        'developer_commits': {'test_user': 5},
        'commit_dates': [
            (now - timedelta(days=8)).isoformat(),
            (now - timedelta(days=6)).isoformat(),
            (now - timedelta(days=4)).isoformat()
        ]
    }
    metrics.append(
        Metric(
            team_id=team_id,
            source='github',
            metric_type='commits',
            metric_name='test_repo_commits',
            value=json.dumps(commit_data),
            metadata=json.dumps({'repo': 'test_repo'}),
            timestamp=now
        )
    )
    
    # Code statistics data
    code_stats_data = {
        'total_lines': 1000,
        'updated_at': (now - timedelta(days=3)).isoformat()
    }
    metrics.append(
        Metric(
            team_id=team_id,
            source='github',
            metric_type='code_statistics',
            metric_name='test_repo_stats',
            value=json.dumps(code_stats_data),
            metadata=json.dumps({'repo': 'test_repo'}),
            timestamp=now
        )
    )
    
    return metrics

def test_github_date_filtering(app, db_session, metrics_service, sample_github_data):
    """Test that GitHub metrics are filtered correctly by date"""
    # Setup
    team_id = 1
    
    # Add sample data
    for metric in sample_github_data:
        db_session.add(metric)
    db_session.commit()
    
    # Test 7-day filter
    seven_day_metrics = metrics_service.get_team_metrics(team_id, source='github', days=7)
    
    # Verify results
    assert len(seven_day_metrics) > 0, "Should return some metrics"
    
    # Check that only recent PRs are included
    pr_metrics = [m for m in seven_day_metrics if m['metric_type'] == 'pull_requests']
    for pr_metric in pr_metrics:
        for pr in pr_metric['value']['pr_details']:
            pr_date = datetime.fromisoformat(pr['created_at'].replace('Z', '+00:00'))
            assert (datetime.now(UTC) - pr_date.replace(tzinfo=UTC)).days <= 7, "PR should be within last 7 days"
    
    # Check that commits are filtered correctly
    commit_metrics = [m for m in seven_day_metrics if m['metric_type'] == 'commits']
    for commit_metric in commit_metrics:
        recent_commits = [
            date for date in commit_metric['value']['commit_dates']
            if (datetime.now(UTC) - datetime.fromisoformat(date.replace('Z', '+00:00')).replace(tzinfo=UTC)).days <= 7
        ]
        assert len(recent_commits) > 0, "Should have some recent commits"
    
    # Check code statistics
    code_stats_metrics = [m for m in seven_day_metrics if m['metric_type'] == 'code_statistics']
    for stat_metric in code_stats_metrics:
        updated_at = datetime.fromisoformat(stat_metric['value']['updated_at'].replace('Z', '+00:00'))
        assert (datetime.now(UTC) - updated_at.replace(tzinfo=UTC)).days <= 7, "Code stats should be recent"

def test_non_github_date_filtering(app, db_session, metrics_service):
    """Test that non-GitHub metrics use timestamp-based filtering"""
    # Setup
    team_id = 1
    now = datetime.now(UTC)
    
    # Create some non-GitHub metrics
    old_metric = Metric(
        team_id=team_id,
        source='jira',
        metric_type='issues',
        metric_name='test_issues',
        value=json.dumps({'total_issues': 5}),
        timestamp=now - timedelta(days=10)
    )
    
    recent_metric = Metric(
        team_id=team_id,
        source='jira',
        metric_type='issues',
        metric_name='test_issues',
        value=json.dumps({'total_issues': 3}),
        timestamp=now - timedelta(days=3)
    )
    
    db_session.add(old_metric)
    db_session.add(recent_metric)
    db_session.commit()
    
    # Test 7-day filter
    seven_day_metrics = metrics_service.get_team_metrics(team_id, source='jira', days=7)
    
    # Verify results
    assert len(seven_day_metrics) == 1, "Should only return the recent metric"
    assert seven_day_metrics[0]['metric_name'] == 'test_issues'
    assert seven_day_metrics[0]['value']['total_issues'] == 3

def test_edge_case_empty_dates(app, db_session, metrics_service):
    """Test handling of metrics with missing or empty dates"""
    team_id = 1
    now = datetime.now(UTC)
    
    # Create metrics with missing dates
    metrics = [
        # PR with no created_at
        Metric(
            team_id=team_id,
            source='github',
            metric_type='pull_requests',
            metric_name='test_repo_prs',
            value=json.dumps({
                'total_prs': 1,
                'pr_details': [{'number': 1, 'title': 'PR without date'}]
            }),
            timestamp=now
        ),
        # Commit data with empty dates array
        Metric(
            team_id=team_id,
            source='github',
            metric_type='commits',
            metric_name='test_repo_commits',
            value=json.dumps({
                'total_commits': 1,
                'developer_commits': {},
                'commit_dates': []
            }),
            timestamp=now
        ),
        # Code stats without updated_at
        Metric(
            team_id=team_id,
            source='github',
            metric_type='code_statistics',
            metric_name='test_repo_stats',
            value=json.dumps({'total_lines': 1000}),
            timestamp=now
        )
    ]
    
    for metric in metrics:
        db_session.add(metric)
    db_session.commit()
    
    # Test 7-day filter
    seven_day_metrics = metrics_service.get_team_metrics(team_id, source='github', days=7)
    
    # These metrics should be included by default since they have no dates
    assert len(seven_day_metrics) == 3, "Should include metrics with missing dates"

def test_edge_case_invalid_dates(app, db_session, metrics_service):
    """Test handling of metrics with invalid date formats"""
    team_id = 1
    now = datetime.now(UTC)
    
    # Create metrics with invalid dates
    metrics = [
        # PR with invalid created_at
        Metric(
            team_id=team_id,
            source='github',
            metric_type='pull_requests',
            metric_name='test_repo_prs',
            value=json.dumps({
                'total_prs': 1,
                'pr_details': [
                    {
                        'number': 1,
                        'title': 'PR with invalid date',
                        'created_at': 'invalid-date'
                    }
                ]
            }),
            timestamp=now
        ),
        # Commit data with invalid dates
        Metric(
            team_id=team_id,
            source='github',
            metric_type='commits',
            metric_name='test_repo_commits',
            value=json.dumps({
                'total_commits': 1,
                'developer_commits': {},
                'commit_dates': ['not-a-date', '2024']
            }),
            timestamp=now
        )
    ]
    
    for metric in metrics:
        db_session.add(metric)
    db_session.commit()
    
    # Test 7-day filter
    seven_day_metrics = metrics_service.get_team_metrics(team_id, source='github', days=7)
    
    # These metrics should be handled gracefully
    assert len(seven_day_metrics) == 2, "Should handle invalid dates gracefully"

def test_edge_case_exact_boundary(app, db_session, metrics_service):
    """Test filtering of metrics exactly on the 7-day boundary"""
    team_id = 1
    now = datetime.now(UTC)
    exactly_seven_days = now - timedelta(days=7)
    
    # Create metrics exactly on the boundary
    metrics = [
        # PR created exactly 7 days ago
        Metric(
            team_id=team_id,
            source='github',
            metric_type='pull_requests',
            metric_name='test_repo_prs',
            value=json.dumps({
                'total_prs': 1,
                'pr_details': [
                    {
                        'number': 1,
                        'title': 'Boundary PR',
                        'created_at': exactly_seven_days.isoformat()
                    }
                ]
            }),
            timestamp=now
        ),
        # Commit exactly 7 days ago
        Metric(
            team_id=team_id,
            source='github',
            metric_type='commits',
            metric_name='test_repo_commits',
            value=json.dumps({
                'total_commits': 1,
                'developer_commits': {},
                'commit_dates': [exactly_seven_days.isoformat()]
            }),
            timestamp=now
        )
    ]
    
    for metric in metrics:
        db_session.add(metric)
    db_session.commit()
    
    # Test 7-day filter
    seven_day_metrics = metrics_service.get_team_metrics(team_id, source='github', days=7)
    
    # These boundary metrics should be included (inclusive boundary)
    assert len(seven_day_metrics) == 2, "Should include metrics exactly on 7-day boundary"

def test_edge_case_mixed_teams(app, db_session, metrics_service):
    """Test that metrics from different teams don't interfere"""
    now = datetime.now(UTC)
    
    # Create metrics for two different teams
    team1_metric = Metric(
        team_id=1,
        source='github',
        metric_type='pull_requests',
        metric_name='test_repo_prs',
        value=json.dumps({
            'total_prs': 1,
            'pr_details': [
                {
                    'number': 1,
                    'title': 'Team 1 PR',
                    'created_at': (now - timedelta(days=5)).isoformat()
                }
            ]
        }),
        timestamp=now
    )
    
    team2_metric = Metric(
        team_id=2,
        source='github',
        metric_type='pull_requests',
        metric_name='test_repo_prs',
        value=json.dumps({
            'total_prs': 1,
            'pr_details': [
                {
                    'number': 2,
                    'title': 'Team 2 PR',
                    'created_at': (now - timedelta(days=5)).isoformat()
                }
            ]
        }),
        timestamp=now
    )
    
    db_session.add(team1_metric)
    db_session.add(team2_metric)
    db_session.commit()
    
    # Test filtering for team 1
    team1_metrics = metrics_service.get_team_metrics(team_id=1, source='github', days=7)
    assert len(team1_metrics) == 1, "Should only return team 1 metrics"
    assert team1_metrics[0]['value']['pr_details'][0]['title'] == 'Team 1 PR'
    
    # Test filtering for team 2
    team2_metrics = metrics_service.get_team_metrics(team_id=2, source='github', days=7)
    assert len(team2_metrics) == 1, "Should only return team 2 metrics"
    assert team2_metrics[0]['value']['pr_details'][0]['title'] == 'Team 2 PR' 