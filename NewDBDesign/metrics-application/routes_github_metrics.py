from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request, session
from services.github_metrics_service import GitHubMetricsService
from models_github_metrics import GitHubOrganization, GitHubRepository
from database_new import db

github_metrics = Blueprint('github_metrics', __name__)

@github_metrics.route('/api/github/metrics', methods=['GET'])
def get_metrics():
    """Get metrics for selected repositories within date range"""
    try:
        # Get parameters from request
        repository_ids = request.args.getlist('repository_ids[]', type=int)
        days = request.args.get('days', type=int, default=30)
        
        if not repository_ids:
            return jsonify({'error': 'No repositories selected'}), 400
        
        # Calculate date range
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # Get organization ID from session
        organization_id = session.get('selected_organization_id')
        if not organization_id:
            return jsonify({'error': 'No organization selected'}), 400
        
        # Initialize service and get metrics
        service = GitHubMetricsService(organization_id)
        metrics = service.get_repository_metrics(repository_ids, start_date, end_date)
        
        return jsonify(metrics)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@github_metrics.route('/api/github/organizations', methods=['GET'])
def get_organizations():
    """Get list of GitHub organizations for the current user"""
    try:
        organizations = GitHubOrganization.query.all()
        return jsonify([{
            'id': org.id,
            'name': org.name,
            'url': org.url
        } for org in organizations])
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@github_metrics.route('/api/github/repositories', methods=['GET'])
def get_repositories():
    """Get list of repositories for selected organization"""
    try:
        organization_id = request.args.get('organization_id', type=int)
        if not organization_id:
            return jsonify({'error': 'No organization selected'}), 400
        
        repositories = GitHubRepository.query.filter_by(
            organization_id=organization_id
        ).all()
        
        return jsonify([{
            'id': repo.id,
            'name': repo.name,
            'full_name': repo.full_name,
            'url': repo.url,
            'language': repo.language,
            'size': repo.size,
            'stars_count': repo.stars_count,
            'forks_count': repo.forks_count
        } for repo in repositories])
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@github_metrics.route('/api/github/snapshot', methods=['POST'])
def create_snapshot():
    """Create a metrics snapshot for a repository"""
    try:
        repository_id = request.json.get('repository_id')
        if not repository_id:
            return jsonify({'error': 'No repository selected'}), 400
        
        organization_id = session.get('selected_organization_id')
        if not organization_id:
            return jsonify({'error': 'No organization selected'}), 400
        
        service = GitHubMetricsService(organization_id)
        service.create_metrics_snapshot(repository_id)
        
        return jsonify({'message': 'Snapshot created successfully'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@github_metrics.route('/api/github/snapshots', methods=['GET'])
def get_snapshots():
    """Get metrics snapshots for a repository"""
    try:
        repository_id = request.args.get('repository_id', type=int)
        if not repository_id:
            return jsonify({'error': 'No repository selected'}), 400
        
        snapshots = GitHubMetricsSnapshot.query.filter_by(
            repository_id=repository_id
        ).order_by(
            GitHubMetricsSnapshot.snapshot_date.desc()
        ).all()
        
        return jsonify([{
            'id': snapshot.id,
            'date': snapshot.snapshot_date.isoformat(),
            'metrics': {
                'pull_requests': {
                    'total': snapshot.total_prs,
                    'approved': snapshot.approved_prs,
                    'rejected': snapshot.rejected_prs,
                    'developer': snapshot.developer_prs,
                    'avg_review_time': snapshot.avg_review_time,
                    'avg_reviewers': snapshot.avg_reviewers,
                    'size_distribution': {
                        'small': snapshot.small_prs,
                        'medium': snapshot.medium_prs,
                        'large': snapshot.large_prs
                    }
                },
                'commits': {
                    'total': snapshot.total_commits,
                    'developer': snapshot.developer_commits
                },
                'contributors': {
                    'total': snapshot.total_contributors,
                    'active': snapshot.active_contributors
                },
                'code_quality': {
                    'total_lines': snapshot.total_lines,
                    'languages': snapshot.languages,
                    'complexity': snapshot.complexity_score,
                    'files': {
                        'total': snapshot.tracked_files,
                        'large': snapshot.large_files
                    }
                }
            }
        } for snapshot in snapshots])
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500 