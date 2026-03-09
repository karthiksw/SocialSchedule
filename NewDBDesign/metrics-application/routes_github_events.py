#!/usr/bin/env python3
"""
GitHub Events Dashboard Routes
Routes for displaying real GitHub event data instead of cumulative values
"""

from flask import Blueprint, request, jsonify, render_template
from datetime import datetime, timedelta
from services.github_events_query_service import github_events_query_service
from services.github_events_service import create_github_events_service
import os

# Create blueprint
github_events_bp = Blueprint('github_events', __name__, url_prefix='/github-events')

@github_events_bp.route('/dashboard/<int:team_id>')
def dashboard(team_id):
    """Main dashboard showing real GitHub events"""
    return render_template('github_events_dashboard.html', team_id=team_id)

@github_events_bp.route('/api/events-summary/<int:team_id>')
def events_summary(team_id):
    """API endpoint for events summary"""
    days = request.args.get('days', 30, type=int)
    repository = request.args.get('repository', None)
    
    try:
        summary = github_events_query_service.get_repository_events_summary(
            team_id=team_id,
            repository_name=repository,
            days=days
        )
        
        return jsonify({
            'success': True,
            'data': summary
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@github_events_bp.route('/api/commits/<int:team_id>')
def get_commits(team_id):
    """API endpoint for individual commits"""
    days = request.args.get('days', 30, type=int)
    repository = request.args.get('repository', None)
    author = request.args.get('author', None)
    
    try:
        commits = github_events_query_service.get_commits_by_filters(
            team_id=team_id,
            repository_name=repository,
            days=days,
            author_name=author
        )
        
        return jsonify({
            'success': True,
            'count': len(commits),
            'data': commits
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@github_events_bp.route('/api/pull-requests/<int:team_id>')
def get_pull_requests(team_id):
    """API endpoint for individual pull requests"""
    days = request.args.get('days', 30, type=int)
    repository = request.args.get('repository', None)
    author = request.args.get('author', None)
    state = request.args.get('state', None)
    
    try:
        prs = github_events_query_service.get_pull_requests_by_filters(
            team_id=team_id,
            repository_name=repository,
            days=days,
            author_name=author,
            state=state
        )
        
        return jsonify({
            'success': True,
            'count': len(prs),
            'data': prs
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@github_events_bp.route('/api/contributor-activity/<int:team_id>')
def get_contributor_activity(team_id):
    """API endpoint for contributor activity"""
    days = request.args.get('days', 30, type=int)
    repository = request.args.get('repository', None)
    
    try:
        activity = github_events_query_service.get_contributor_activity(
            team_id=team_id,
            repository_name=repository,
            days=days
        )
        
        return jsonify({
            'success': True,
            'count': len(activity),
            'data': activity
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@github_events_bp.route('/api/developer-timeline/<int:team_id>/<developer_name>')
def get_developer_timeline(team_id, developer_name):
    """API endpoint for individual developer timeline"""
    days = request.args.get('days', 30, type=int)
    repository = request.args.get('repository', None)
    
    try:
        timeline = github_events_query_service.get_developer_activity_timeline(
            team_id=team_id,
            developer_name=developer_name,
            days=days,
            repository_name=repository
        )
        
        return jsonify({
            'success': True,
            'data': timeline
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@github_events_bp.route('/api/week-comparison/<int:team_id>')
def get_week_comparison(team_id):
    """API endpoint for this week vs last week comparison"""
    repository = request.args.get('repository', None)
    
    try:
        comparison = github_events_query_service.get_commits_this_week_vs_last_week(
            team_id=team_id,
            repository_name=repository
        )
        
        return jsonify({
            'success': True,
            'data': comparison
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@github_events_bp.route('/api/collect-events/<int:team_id>')
def collect_events(team_id):
    """API endpoint to trigger event collection"""
    repository_url = request.args.get('repository_url', None)
    repository_name = request.args.get('repository_name', None)
    days = request.args.get('days', 30, type=int)
    
    if not repository_url or not repository_name:
        return jsonify({
            'success': False,
            'error': 'repository_url and repository_name are required'
        }), 400
    
    try:
        # Get GitHub configuration from environment
        base_url = os.getenv('GITHUB_BASE_URL', 'https://github.ibm.com')
        api_token = os.getenv('GITHUB_API_TOKEN')
        
        if not api_token:
            return jsonify({
                'success': False,
                'error': 'GITHUB_API_TOKEN not configured'
            }), 500
        
        # Create service and collect events
        github_service = create_github_events_service(base_url, api_token)
        
        results = github_service.collect_repository_events(
            team_id=team_id,
            repository_name=repository_name,
            repository_url=repository_url,
            days=days
        )
        
        return jsonify({
            'success': True,
            'message': 'Events collected successfully',
            'data': results
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# Example usage endpoints for testing

@github_events_bp.route('/test/real-data/<int:team_id>')
def test_real_data(team_id):
    """Test endpoint showing real vs cumulative data comparison"""
    try:
        # Get last 7 days of commits
        commits = github_events_query_service.get_commits_by_filters(
            team_id=team_id,
            days=7
        )
        
        # Group commits by date and repository
        daily_data = {}
        for commit in commits:
            date = datetime.fromisoformat(commit['commit_date']).date().isoformat()
            repo = commit['repository_name']
            
            if date not in daily_data:
                daily_data[date] = {}
            
            if repo not in daily_data[date]:
                daily_data[date][repo] = {
                    'commits': 0,
                    'authors': set(),
                    'changes': 0
                }
            
            daily_data[date][repo]['commits'] += 1
            daily_data[date][repo]['authors'].add(commit['author_name'])
            daily_data[date][repo]['changes'] += commit['total_changes']
        
        # Convert sets to counts
        for date in daily_data:
            for repo in daily_data[date]:
                daily_data[date][repo]['authors'] = len(daily_data[date][repo]['authors'])
        
        return jsonify({
            'title': 'Real GitHub Events Data (Last 7 Days)',
            'description': 'Individual events from GitHub API, not cumulative totals',
            'total_events': len(commits),
            'daily_breakdown': daily_data,
            'benefits': [
                'Shows actual events that happened',
                'Accurate date filtering',
                'Repository-specific data',
                'Individual commit details',
                'No duplicate aggregation'
            ]
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@github_events_bp.route('/test/filter-demo/<int:team_id>')
def test_filter_demo(team_id):
    """Demo endpoint showing different filtering capabilities"""
    try:
        results = {}
        
        # 1. Last 3 days commits
        results['last_3_days'] = github_events_query_service.get_commits_by_filters(
            team_id=team_id, days=3
        )
        
        # 2. Specific repository
        results['metrics_app_commits'] = github_events_query_service.get_commits_by_filters(
            team_id=team_id, repository_name='metrics-application', days=14
        )
        
        # 3. Week comparison
        results['week_comparison'] = github_events_query_service.get_commits_this_week_vs_last_week(
            team_id=team_id
        )
        
        # 4. Summary stats
        results['summary'] = github_events_query_service.get_repository_events_summary(
            team_id=team_id, days=14
        )
        
        return jsonify({
            'title': 'GitHub Events Filtering Demo',
            'filters_available': [
                'Last X days',
                'Specific repository',
                'Specific author', 
                'Date range',
                'PR state (open/closed/merged)'
            ],
            'results': results
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500 