import json
import requests
import logging
from datetime import datetime, timedelta
from flask import render_template, request, redirect, url_for, flash, session, jsonify
from database_new import db
from flask import Blueprint, current_app as app
from services.centralized_data_service import centralized_data_service

# Create a blueprint for routes
main_bp = Blueprint('main', __name__)

# Initialize logger
logger = logging.getLogger(__name__)

# Import models and services - moved after blueprint creation to avoid circular imports
from models_new import Team, TeamMember, Configuration, Repository, Metric, DataRefresh, BatchJobAudit, BatchJobConfig, MetricEnhanced
from services.github_service import GitHubService
from services.jira_service import JiraService
from services.sonar_service import SonarService
from services.ai_service import AIService
from services.postgresql_metrics_service import postgresql_metrics_service
from services.batch_scheduler import batch_scheduler

def process_pr_quality_metrics(github_metrics):
    """Process GitHub metrics to extract PR Quality metrics"""
    pr_quality_data = {
        'avg_time_to_review_hours': 0,
        'avg_reviewers_per_pr': 0,
        'small_prs': 0,
        'medium_prs': 0,
        'large_prs': 0,
        'prs_with_reviews': 0,
        'prs_without_reviews': 0
    }
    
    try:
        total_review_times = []
        total_reviewers = []
        pr_sizes = []
        review_counts = []
        
        for metric in github_metrics:
            # Handle both dict and object formats
            if isinstance(metric, dict):
                metric_data = metric.get('value', {})
                metric_type = metric.get('metric_type', '')
            else:
                # Handle different value formats (PostgreSQL JSONB vs JSON string)
                if metric.value is None:
                    metric_data = {}
                elif isinstance(metric.value, (dict, list)):
                    # Already parsed (PostgreSQL JSONB)
                    metric_data = metric.value
                elif isinstance(metric.value, str):
                    try:
                        metric_data = json.loads(metric.value)
                    except:
                        metric_data = {}
                else:
                    metric_data = {}
                metric_type = metric.metric_type
            
            if metric_type == 'pull_requests_quality':
                # Extract PR quality data
                avg_review_time = metric_data.get('avg_time_to_review_hours', 0)
                avg_reviewers = metric_data.get('avg_reviewers_per_pr', 0)
                size_distribution = metric_data.get('pr_size_distribution', {})
                review_distribution = metric_data.get('review_distribution', {})
                
                if avg_review_time > 0:
                    total_review_times.append(avg_review_time)
                if avg_reviewers > 0:
                    total_reviewers.append(avg_reviewers)
                
                # Aggregate size distribution
                pr_quality_data['small_prs'] += size_distribution.get('small', 0)
                pr_quality_data['medium_prs'] += size_distribution.get('medium', 0)
                pr_quality_data['large_prs'] += size_distribution.get('large', 0)
                
                # Aggregate review distribution
                pr_quality_data['prs_with_reviews'] += review_distribution.get('with_reviews', 0)
                pr_quality_data['prs_without_reviews'] += review_distribution.get('without_reviews', 0)
        
        # Calculate averages
        if total_review_times:
            pr_quality_data['avg_time_to_review_hours'] = sum(total_review_times) / len(total_review_times)
        if total_reviewers:
            pr_quality_data['avg_reviewers_per_pr'] = sum(total_reviewers) / len(total_reviewers)
            
    except Exception as e:
        print(f"Error processing PR quality metrics: {e}")
    
    return pr_quality_data

def process_code_quality_metrics(github_metrics):
    """Process GitHub metrics to extract Code Quality metrics"""
    code_quality_data = {
        'total_lines_added': 0,
        'total_lines_deleted': 0,
        'total_files_tracked': 0,
        'large_files_count': 0,
        'active_contributors_count': 0,
        'most_changed_files': [],
        'code_frequency_data': [],
        'file_change_data': []
    }
    
    try:
        contributors_set = set()
        file_changes = {}
        
        for metric in github_metrics:
            # Handle both dict and object formats
            if isinstance(metric, dict):
                metric_data = metric.get('value', {})
                metric_type = metric.get('metric_type', '')
            else:
                # Handle different value formats (PostgreSQL JSONB vs JSON string)
                if metric.value is None:
                    metric_data = {}
                elif isinstance(metric.value, (dict, list)):
                    # Already parsed (PostgreSQL JSONB)
                    metric_data = metric.value
                elif isinstance(metric.value, str):
                    try:
                        metric_data = json.loads(metric.value)
                    except:
                        metric_data = {}
                else:
                    metric_data = {}
                metric_type = metric.metric_type
            
            if metric_type == 'code_quality':
                # Extract code quality data
                code_quality_data['total_lines_added'] += metric_data.get('total_lines_added', 0)
                code_quality_data['total_lines_deleted'] += metric_data.get('total_lines_deleted', 0)
                code_quality_data['total_files_tracked'] += metric_data.get('total_files_tracked', 0)
                code_quality_data['large_files_count'] += metric_data.get('large_files_count', 0)
                
                # Most changed files
                most_changed = metric_data.get('most_changed_files', [])
                for file_data in most_changed:
                    file_name = file_data.get('file', '')
                    changes = file_data.get('changes', 0)
                    if file_name in file_changes:
                        file_changes[file_name] += changes
                    else:
                        file_changes[file_name] = changes
                
                # Contributors
                contributors = metric_data.get('active_contributors', [])
                contributors_set.update(contributors)
        
        # Process most changed files
        sorted_files = sorted(file_changes.items(), key=lambda x: x[1], reverse=True)[:10]
        code_quality_data['most_changed_files'] = [
            {'file': file_name, 'changes': changes} 
            for file_name, changes in sorted_files
        ]
        
        code_quality_data['active_contributors_count'] = len(contributors_set)
        
    except Exception as e:
        print(f"Error processing code quality metrics: {e}")
    
    return code_quality_data

def process_github_metrics_for_dashboard(github_metrics):
    """Process GitHub metrics data for dashboard tiles"""
    dashboard_data = {
        'total_lines_of_code': 0,
        'lines_by_technology': {},
        'active_contributors': 0,
        'contributor_names': [],
        'total_pull_requests': 0,
        'avg_lines_per_pr': 0,
        'approved_prs': 0,
        'rejected_prs': 0,
        'total_commits': 0,
        'top_committers': {},
        'repositories_analyzed': 0
    }
    
    try:
        for metric in github_metrics:
            # Handle both dict and object formats
            if isinstance(metric, dict):
                metric_data = metric.get('value', {})
                metric_type = metric.get('metric_type', '')
            else:
                # Handle different value formats (PostgreSQL JSONB vs JSON string)
                if metric.value is None:
                    metric_data = {}
                elif isinstance(metric.value, (dict, list)):
                    # Already parsed (PostgreSQL JSONB)
                    metric_data = metric.value
                elif isinstance(metric.value, str):
                    try:
                        metric_data = json.loads(metric.value)
                    except:
                        metric_data = {}
                else:
                    metric_data = {}
                metric_type = metric.metric_type
            
            print(f"DEBUG: Processing {metric_type} with data type: {type(metric_data)}")
            
            # Process code statistics
            if metric_type == 'code_statistics':
                dashboard_data['repositories_analyzed'] += 1
            
            # Process language statistics
            elif metric_type == 'languages':
                # The language data might be stored directly in metric_data or in a nested structure
                languages = metric_data if isinstance(metric_data, dict) else {}
                
                for lang, lines in languages.items():
                    # Skip any invalid keys that might cause conflicts
                    if (lang in ['total_lines_of_code', 'total_bytes', 'language_count'] or 
                        not isinstance(lang, str) or 
                        not isinstance(lines, (int, float))):
                        continue
                    
                    # Add to total lines of code
                    dashboard_data['total_lines_of_code'] += int(lines)
                    
                    # Track by technology
                    if lang in dashboard_data['lines_by_technology']:
                        dashboard_data['lines_by_technology'][lang] += int(lines)
                    else:
                        dashboard_data['lines_by_technology'][lang] = int(lines)
                
            # Process contributor data
            elif metric_type == 'contributors':
                contributors = metric_data.get('contributors', [])
                for contributor in contributors:
                    if contributor not in dashboard_data['contributor_names']:
                        dashboard_data['contributor_names'].append(contributor)
            
            # Process pull request data
            elif metric_type == 'pull_requests':
                # Only count PRs that are within the date range (already filtered)
                pr_details = metric_data.get('pr_details', [])
                if pr_details:
                    dashboard_data['total_pull_requests'] += len(pr_details)
                    total_lines_changed = sum(pr.get('changes', 0) for pr in pr_details)
                    if len(pr_details) > 0:
                        dashboard_data['avg_lines_per_pr'] = total_lines_changed // len(pr_details)
                    
                    # Count approved/rejected PRs
                    for pr in pr_details:
                        if pr.get('state') == 'closed':
                            if pr.get('merged', False):
                                dashboard_data['approved_prs'] += 1
                            else:
                                dashboard_data['rejected_prs'] += 1
            
            # Process commit data
            elif metric_type == 'commits':
                # Only count commits that are within the date range (already filtered)
                commit_details = metric_data.get('commit_details', [])
                if commit_details:
                    dashboard_data['total_commits'] += len(commit_details)
                    
                    # Track commits by developer
                    for commit in commit_details:
                        author = commit.get('author', 'Unknown')
                        if author in dashboard_data['top_committers']:
                            dashboard_data['top_committers'][author] += 1
                        else:
                            dashboard_data['top_committers'][author] = 1
        
        # Calculate final metrics
        dashboard_data['active_contributors'] = len(dashboard_data['contributor_names'])
        
        # Sort top committers
        dashboard_data['top_committers'] = dict(
            sorted(dashboard_data['top_committers'].items(), 
                   key=lambda x: x[1], reverse=True)[:10]
        )
        
        # Sort technologies by lines of code
        dashboard_data['lines_by_technology'] = dict(
            sorted(dashboard_data['lines_by_technology'].items(), 
                   key=lambda x: x[1], reverse=True)
        )
        
        print(f"📊 Dashboard data processed: {json.dumps(dashboard_data, indent=2)}")
        
    except Exception as e:
        print(f"❌ Error processing GitHub metrics: {e}")
    
    return dashboard_data

@main_bp.route('/')
def index():
    teams = Team.query.all()
    selected_team_id = session.get('selected_team_id')
    selected_team = None
    if selected_team_id:
        selected_team = Team.query.get(selected_team_id)
    return render_template('index.html', teams=teams, selected_team=selected_team)

@main_bp.route('/select_team/<int:team_id>')
def select_team(team_id):
    team = Team.query.get_or_404(team_id)
    session['selected_team_id'] = team_id
    flash(f'Team "{team.name}" selected successfully!', 'success')
    return redirect(url_for('main.index'))

@main_bp.route('/teams')
def teams():
    teams = Team.query.all()
    
    # Get configurations for the selected team if available
    configs = {}
    selected_team_id = session.get('selected_team_id')
    if selected_team_id:
        team_configs = Configuration.query.filter_by(team_id=selected_team_id).all()
        configs = {config.tool_name: config for config in team_configs}
    
    return render_template('teams.html', teams=teams, configs=configs)

@main_bp.route('/teams/new')
def new_team():
    return render_template('team_form.html')

@main_bp.route('/teams/create', methods=['POST'])
def create_team():
    name = request.form.get('name')
    if not name:
        flash('Team name is required!', 'error')
        return redirect(url_for('main.new_team'))
    
    # Check if team already exists
    existing_team = Team.query.filter_by(name=name).first()
    if existing_team:
        flash('Team with this name already exists!', 'error')
        return redirect(url_for('main.new_team'))
    
    team = Team(name=name)
    db.session.add(team)
    db.session.commit()
    
    flash('Team created successfully!', 'success')
    return redirect(url_for('main.teams'))

@main_bp.route('/teams/<int:team_id>/edit')
def edit_team(team_id):
    team = Team.query.get_or_404(team_id)
    return render_template('team_form.html', team=team)

@main_bp.route('/teams/<int:team_id>/update', methods=['POST'])
def update_team(team_id):
    team = Team.query.get_or_404(team_id)
    name = request.form.get('name')
    
    if not name:
        flash('Team name is required!', 'error')
        return redirect(url_for('main.edit_team', team_id=team_id))
    
    # Check if another team has this name
    existing_team = Team.query.filter(Team.name == name, Team.id != team_id).first()
    if existing_team:
        flash('Team with this name already exists!', 'error')
        return redirect(url_for('main.edit_team', team_id=team_id))
    
    team.name = name
    team.updated_at = datetime.utcnow()
    db.session.commit()
    
    flash('Team updated successfully!', 'success')
    return redirect(url_for('main.teams'))

@main_bp.route('/teams/<int:team_id>/delete', methods=['POST'])
def delete_team(team_id):
    team = Team.query.get_or_404(team_id)
    
    # Clear session if deleting selected team
    if session.get('selected_team_id') == team_id:
        session.pop('selected_team_id', None)
    
    db.session.delete(team)
    db.session.commit()
    
    flash('Team deleted successfully!', 'success')
    return redirect(url_for('main.teams'))

@main_bp.route('/teams/<int:team_id>/members')
def team_members(team_id):
    team = Team.query.get_or_404(team_id)
    return render_template('team_form.html', team=team, show_members=True)

@main_bp.route('/teams/<int:team_id>/members/add', methods=['POST'])
def add_team_member(team_id):
    team = Team.query.get_or_404(team_id)
    
    name = request.form.get('name')
    technology = request.form.get('technology')
    band = request.form.get('band')
    cost_per_hour = request.form.get('cost_per_hour', type=float)
    
    if not all([name, technology, band, cost_per_hour is not None]):
        flash('All fields are required!', 'error')
        return redirect(url_for('main.team_members', team_id=team_id))
    
    member = TeamMember(
        team_id=team_id,
        name=name,
        technology=technology,
        band=band,
        cost_per_hour=cost_per_hour
    )
    
    db.session.add(member)
    db.session.commit()
    
    flash('Team member added successfully!', 'success')
    return redirect(url_for('main.team_members', team_id=team_id))

@main_bp.route('/teams/<int:team_id>/members/<int:member_id>/delete', methods=['POST'])
def delete_team_member(team_id, member_id):
    member = TeamMember.query.filter_by(id=member_id, team_id=team_id).first_or_404()
    db.session.delete(member)
    db.session.commit()
    
    flash('Team member removed successfully!', 'success')
    return redirect(url_for('main.team_members', team_id=team_id))

# Removed duplicate configurations route - use /teams with tabs instead

@main_bp.route('/configurations/save', methods=['POST'])
def save_configurations():
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        flash('Please select a team first!', 'warning')
        return redirect(url_for('main.index'))
    
    tools = ['github', 'jira', 'sonar']
    saved_count = 0
    
    for tool in tools:
        url = request.form.get(f'{tool}_url', '').strip()
        token = request.form.get(f'{tool}_token', '').strip()
        username = request.form.get(f'{tool}_username', '').strip() if tool == 'jira' else None
        project_key = request.form.get(f'{tool}_project_key', '').strip() if tool == 'jira' else None
        # Check if configuration exists
        config = Configuration.query.filter_by(team_id=selected_team_id, tool_name=tool).first()
        
        if url:  # Save if URL is provided
            if config:
                config.url = url
                if tool == 'jira':
                    config.username = username
                if tool == 'sonar':
                    config.project_key = project_key
                config.api_token = token
                config.updated_at = datetime.utcnow()
                print(f"Updated {tool} configuration for team {selected_team_id}: {url}")
            else:
                config = Configuration(
                    team_id=selected_team_id,
                    tool_name=tool,
                    url=url,
                    api_token=token,
                    username=username if tool == 'jira' else None,
                    project_key=project_key if tool == 'sonar' else None
                )
                db.session.add(config)
                print(f"Created new {tool} configuration for team {selected_team_id}: {url}")
            saved_count += 1
        else:
            # Remove configuration if URL is empty
            if config:
                db.session.delete(config)
                print(f"Removed {tool} configuration for team {selected_team_id}")
    
    try:
        db.session.commit()
        print(f"Successfully committed {saved_count} configurations for team {selected_team_id}")
        
        if saved_count > 0:
            flash(f'Successfully saved {saved_count} tool configuration(s)!', 'success')
        else:
            flash('All tool configurations cleared.', 'info')
    except Exception as e:
        print(f"Error saving configurations: {e}")
        db.session.rollback()
        flash('Error saving configurations. Please try again.', 'error')
    
    return redirect(url_for('main.teams'))

@main_bp.route('/repositories')
def repositories():
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        flash('Please select a team first!', 'warning')
        return redirect(url_for('main.index'))
    
    team = Team.query.get_or_404(selected_team_id)
    repos = Repository.query.filter_by(team_id=selected_team_id).all()
    
    return render_template('repositories.html', team=team, repositories=repos)

@main_bp.route('/repositories/scan', methods=['POST'])
def scan_repositories():
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        return jsonify({'error': 'No team selected'}), 400
    
    # Get GitHub configuration
    github_config = Configuration.query.filter_by(team_id=selected_team_id, tool_name='github').first()
    if not github_config:
        return jsonify({'error': 'GitHub configuration not found'}), 400
    
    try:
        github_service = GitHubService(github_config.url, github_config.api_token)
        repos = github_service.get_repositories()
        
        # Clear existing repositories
        Repository.query.filter_by(team_id=selected_team_id).delete()
        
        # Add new repositories
        for repo in repos:
            repository = Repository(
                team_id=selected_team_id,
                name=repo['name'],
                url=repo['url'],
                selected=True
            )
            db.session.add(repository)
        
        db.session.commit()
        
        return jsonify({'success': True, 'count': len(repos)})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@main_bp.route('/repositories/update', methods=['POST'])
def update_repositories():
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        return jsonify({'error': 'No team selected'}), 400
    
    selected_repos = request.json.get('repositories', [])
    
    try:
        # Update repository selections
        repositories = Repository.query.filter_by(team_id=selected_team_id).all()
        total_repos = len(repositories)
        updated_count = 0
        
        for repo in repositories:
            was_selected = repo.selected
            repo.selected = repo.id in selected_repos
            if was_selected != repo.selected:
                updated_count += 1
        
        db.session.commit()
        
        # Auto-refresh data if repositories are selected (ASYNC)
        refresh_triggered = False
        if selected_repos:
            print(f"🔄 Triggering ASYNC data collection for team {selected_team_id}")
            try:
                # Start data collection in background thread
                import threading
                from flask import copy_current_request_context
                
                @copy_current_request_context
                def background_data_collection():
                    """Run data collection in background thread"""
                    try:
                        print(f"🚀 Starting background data collection for team {selected_team_id}")
                        result = centralized_data_service.collect_team_data(selected_team_id)
                        if result['success']:
                            print(f"✅ Background data collection completed successfully for team {selected_team_id}")
                        else:
                            print(f"⚠️ Background data collection failed for team {selected_team_id}: {result.get('error', 'Unknown error')}")
                    except Exception as e:
                        print(f"❌ Background data collection exception for team {selected_team_id}: {e}")
                
                # Start background thread
                thread = threading.Thread(target=background_data_collection)
                thread.daemon = True
                thread.start()
                refresh_triggered = True
                print(f"✅ Background data collection thread started for team {selected_team_id}")
                
            except Exception as e:
                print(f"⚠️ Failed to start background data collection: {e}")
                # Don't fail the repository update if thread creation fails
        
        return jsonify({
            'success': True,
            'message': f'Updated {updated_count} repositories',
            'details': {
                'total_repositories': total_repos,
                'selected_repositories': len(selected_repos),
                'updated_count': updated_count,
                'refresh_triggered': refresh_triggered,
                'note': 'Data collection started in background' if refresh_triggered else 'No data collection needed'
            }
        })
        
    except Exception as e:
        print(f"❌ Error updating repositories: {e}")
        return jsonify({
            'success': False,
            'error': f'Failed to update repositories: {str(e)}'
        }), 500

@main_bp.route('/metrics')
def metrics():
    """Enhanced metrics dashboard using PostgreSQL-only architecture"""
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        flash('Please select a team first.', 'warning')
        return redirect(url_for('main.teams'))
    
    team = Team.query.get_or_404(selected_team_id)
    days_filter = int(request.args.get('days', 30))
    
    print(f"📅 Filtering metrics for last {days_filter} days")
    
    # Get selected repositories for filtering
    selected_repositories = Repository.query.filter_by(team_id=selected_team_id, selected=True).all()
    selected_repo_names = [repo.name for repo in selected_repositories] if selected_repositories else []
    
    print(f"📁 Selected repositories for filtering: {selected_repo_names}")
    
    try:
        cutoff_date = datetime.utcnow() - timedelta(days=days_filter)
        
        # Get all GitHub metrics first
        github_metrics_raw = Metric.query.filter_by(
            team_id=selected_team_id, source='github'
        ).all()
        
        # Filter GitHub metrics based on event dates
        github_metrics = []
        for metric in github_metrics_raw:
            try:
                value = json.loads(metric.value) if metric.value else {}
                
                # Check event dates based on metric type
                if metric.metric_type == 'pull_requests':
                    # Check PR creation dates
                    pr_details = value.get('pr_details', [])
                    for pr in pr_details:
                        if 'created_at' in pr:
                            pr_date = datetime.fromisoformat(pr['created_at'].replace('Z', '+00:00'))
                            if pr_date >= cutoff_date:
                                github_metrics.append(metric)
                                break
                
                elif metric.metric_type == 'commits':
                    # Check commit dates
                    commit_details = value.get('commit_details', [])
                    for commit in commit_details:
                        if 'date' in commit:
                            commit_date = datetime.fromisoformat(commit['date'].replace('Z', '+00:00'))
                            if commit_date >= cutoff_date:
                                github_metrics.append(metric)
                                break
                
                elif metric.metric_type in ['repository_details', 'code_statistics']:
                    # Check repository update dates
                    if 'updated_at' in value:
                        repo_date = datetime.fromisoformat(value['updated_at'].replace('Z', '+00:00'))
                        if repo_date >= cutoff_date:
                            github_metrics.append(metric)
                
                elif metric.metric_type in ['contributors', 'languages', 'code_frequency']:
                    # Include these metrics if they exist within the time range
                    if metric.timestamp >= cutoff_date:
                        github_metrics.append(metric)
                
            except Exception as e:
                print(f"❌ Error processing metric {metric.id}: {e}")
                continue
        
        # Apply repository filtering to GitHub metrics
        if selected_repo_names:
            github_metrics_filtered = []
            for metric in github_metrics:
                try:
                    value = json.loads(metric.value) if metric.value else {}
                    repo_name = value.get('repository', '')
                    if not repo_name or repo_name in selected_repo_names:
                        github_metrics_filtered.append(metric)
                except:
                    continue
            github_metrics = github_metrics_filtered
        
        print(f"📊 GitHub metrics after filtering: {len(github_metrics)} metrics")
        
        # Get Jira and SonarCube metrics with regular timestamp filtering
        jira_metrics = Metric.query.filter_by(
            team_id=selected_team_id, source='jira'
        ).filter(Metric.timestamp >= cutoff_date).all()
        
        sonar_metrics = Metric.query.filter_by(
            team_id=selected_team_id, source='sonar'
        ).filter(Metric.timestamp >= cutoff_date).all()
        
        print(f"📊 Metrics count: GitHub={len(github_metrics)}, Jira={len(jira_metrics)}, SonarCube={len(sonar_metrics)} (last {days_filter} days)")
        
    except Exception as e:
        print(f"❌ Error fetching metrics: {e}")
        github_metrics = []
        jira_metrics = []
        sonar_metrics = []
        flash('Error fetching metrics data.', 'warning')
    
    # Process dashboard data
    dashboard_data = process_github_metrics_for_dashboard(github_metrics)
    print(f"📊 Dashboard data processed successfully")
    
    # Process PR Quality and Code Quality metrics for the merged UI
    pr_quality_metrics = process_pr_quality_metrics(github_metrics)
    code_quality_metrics = process_code_quality_metrics(github_metrics)
    print(f"📊 Quality metrics processed successfully")
    
    return render_template('metrics.html',
                         team=team,
                         dashboard_data=dashboard_data,
                         pr_quality_metrics=pr_quality_metrics,
                         code_quality_metrics=code_quality_metrics,
                         days_filter=days_filter)

@main_bp.route('/api/sprint-progress')
def sprint_progress():
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        return jsonify({'error': 'No team selected'}), 400
    
    try:
        # Get the last 14 days of data
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=14)
        
        # Fetch Jira data from database
        jira_metrics = Metric.query.filter(
            Metric.team_id == selected_team_id,
            Metric.source == 'jira',
            Metric.metric_type.in_(['story_points_completed', 'issues_by_type']),
            Metric.timestamp >= start_date
        ).order_by(Metric.timestamp).all()
        
        # Fetch GitHub commits data from database
        github_metrics = Metric.query.filter(
            Metric.team_id == selected_team_id,
            Metric.source == 'github',
            Metric.metric_type == 'commits',
            Metric.timestamp >= start_date
        ).order_by(Metric.timestamp).all()
        
        # Process Jira data
        jira_data = {
            'stories': {},
            'bugs': {},
            'points': {}
        }
        
        for metric in jira_metrics:
            date_str = metric.timestamp.strftime('%Y-%m-%d')
            
            try:
                metric_value = json.loads(metric.value)
                
                if metric.metric_type == 'issues_by_type':
                    # Initialize counters for this date if not exists
                    if date_str not in jira_data['stories']:
                        jira_data['stories'][date_str] = 0
                    if date_str not in jira_data['bugs']:
                        jira_data['bugs'][date_str] = 0
                    
                    # Count stories and bugs
                    jira_data['stories'][date_str] = metric_value.get('by_type', {}).get('Story', 0)
                    jira_data['bugs'][date_str] = metric_value.get('by_type', {}).get('Bug', 0)
                
                elif metric.metric_type == 'story_points_completed':
                    if date_str not in jira_data['points']:
                        jira_data['points'][date_str] = 0
                    
                    # Sum up story points for the day
                    if isinstance(metric_value, dict):
                        for developer_data in metric_value.values():
                            jira_data['points'][date_str] += developer_data.get('total_points', 0)
            
            except json.JSONDecodeError:
                continue
        
        # Process GitHub data
        github_data = {}
        for metric in github_metrics:
            date_str = metric.timestamp.strftime('%Y-%m-%d')
            if date_str not in github_data:
                github_data[date_str] = 0
            try:
                metric_value = json.loads(metric.value)
                if isinstance(metric_value, dict):
                    github_data[date_str] += (
                        metric_value.get('commit_count', 0) or
                        metric_value.get('total_commits', 0)
                    )
                elif isinstance(metric_value, int):
                    github_data[date_str] += metric_value
            except json.JSONDecodeError:
                continue
        
        # Generate date range
        dates = []
        current_date = start_date
        while current_date <= end_date:
            dates.append(current_date.strftime('%Y-%m-%d'))
            current_date += timedelta(days=1)
        
        # Prepare data arrays
        stories = [jira_data['stories'].get(date, 0) for date in dates]
        bugs = [jira_data['bugs'].get(date, 0) for date in dates]
        points = [jira_data['points'].get(date, 0) for date in dates]
        commits = [github_data.get(date, 0) for date in dates]
        
        # Calculate totals
        total_stories = sum(stories)
        total_bugs = sum(bugs)
        total_points = sum(points)
        total_commits = sum(commits)
        
        # Calculate completion rate based on the last sprint's data
        last_sprint_metric = Metric.query.filter(
            Metric.team_id == selected_team_id,
            Metric.source == 'jira',
            Metric.metric_type == 'sprint_completion_rate'
        ).order_by(Metric.timestamp.desc()).first()
        
        completion_rate = 0
        if last_sprint_metric:
            try:
                sprint_data = json.loads(last_sprint_metric.value)
                completion_rate = sprint_data.get('average_rate', 0)
            except json.JSONDecodeError:
                pass
        
        return jsonify({
            'labels': dates,
            'stories': stories,
            'bugs': bugs,
            'points': points,
            'commits': commits,
            'totalStories': total_stories,
            'totalBugs': total_bugs,
            'totalPoints': total_points,
            'totalCommits': total_commits,
            'completionRate': round(completion_rate, 1)
        })
        
    except Exception as e:
        current_app.logger.error(f"Error fetching sprint progress: {str(e)}")
        return jsonify({'error': str(e)}), 500

@main_bp.route('/api/sprint-burndown')
def sprint_burndown():
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        return jsonify({'error': 'No team selected'}), 400

    try:
        # Fetch the last 3 burndown metrics for the team (most recent first)
        burndown_metrics = (
            Metric.query.filter(
                Metric.team_id == selected_team_id,
                Metric.source == 'jira',
                Metric.metric_type == 'burndown'
            )
            .order_by(Metric.timestamp.desc())
            .limit(3)
            .all()
        )

        sprints = []
        for metric in reversed(burndown_metrics):  # reverse to get oldest first
            try:
                value = json.loads(metric.value)
                # value is a dict: {sprint_name: {total_points, remaining_points, completed_points}}
                for sprint_name, sprint_data in value.items():
                    # For each sprint, build a burndown array (remaining points per day)
                    # If only a single value, just use remaining_points
                    # If you have daily breakdown, adjust here
                    sprints.append({
                        'name': sprint_name,
                        'labels': ['Start', 'End'],
                        'story_points': [sprint_data.get('total_points', 0), sprint_data.get('remaining_points', 0)]
                    })
            except Exception as e:
                continue

        return jsonify({'sprints': sprints})
    except Exception as e:
        current_app.logger.error(f"Error fetching sprint burndown: {str(e)}")
        return jsonify({'error': str(e)}), 500

@main_bp.route('/migrate-metrics', methods=['POST'])
def migrate_metrics():
    """Migrate metrics from legacy Metric table to MetricEnhanced table"""
    try:
        team_id = session.get('selected_team_id')
        if not team_id:
            flash('Please select a team first.', 'warning')
            return redirect(url_for('main.teams'))
        
        # Migrate metrics for the selected team
        result = postgresql_metrics_service.migrate_legacy_metrics(team_id)
        
        if result['errors'] > 0:
            flash(f"Migration completed with {result['errors']} errors. {result['migrated']} metrics migrated successfully.", 'warning')
        else:
            flash(f"Successfully migrated {result['migrated']} metrics!", 'success')
        
        return redirect(url_for('main.metrics'))
        
    except Exception as e:
        flash(f'Error during migration: {str(e)}', 'error')
        return redirect(url_for('main.metrics'))