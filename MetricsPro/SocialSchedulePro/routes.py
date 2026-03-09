import json
import requests
from datetime import datetime, timedelta
from flask import render_template, request, redirect, url_for, flash, session, jsonify
from database_new import db
from flask import Blueprint, current_app as app
from services.centralized_data_service import centralized_data_service

# Create a blueprint for routes
main_bp = Blueprint('main', __name__)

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
                metric_type = metric.metric_type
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
                
                print(f"DEBUG: Total lines after languages: {dashboard_data['total_lines_of_code']}")
                print(f"DEBUG: Lines by technology: {dashboard_data['lines_by_technology']}")
            
            # Process contributor data
            elif metric_type == 'contributors':
                contributors = metric_data.get('contributors', [])
                for contributor in contributors:
                    if contributor not in dashboard_data['contributor_names']:
                        dashboard_data['contributor_names'].append(contributor)
            
            # Process pull request data
            elif metric_type == 'pull_requests':
                total_prs = metric_data.get('total_prs', 0)
                dashboard_data['total_pull_requests'] += total_prs
                dashboard_data['approved_prs'] += metric_data.get('approved_prs', 0)
                dashboard_data['rejected_prs'] += metric_data.get('rejected_prs', 0)
                
                # Calculate average lines per PR from individual PR data
                pr_details = metric_data.get('pr_details', [])
                if pr_details:
                    total_lines_changed = sum(pr.get('changes', 0) for pr in pr_details)
                    if len(pr_details) > 0:
                        dashboard_data['avg_lines_per_pr'] = total_lines_changed // len(pr_details)
            
            # Process commit data
            elif metric_type == 'commits':
                dashboard_data['total_commits'] += metric_data.get('total_commits', 0)
                developer_commits = metric_data.get('developer_commits', {})
                for dev, count in developer_commits.items():
                    if dev in dashboard_data['top_committers']:
                        dashboard_data['top_committers'][dev] += count
                    else:
                        dashboard_data['top_committers'][dev] = count
        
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
        
    except Exception as e:
        print(f"Error processing GitHub metrics: {e}")
    
    return dashboard_data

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
        
        # Check if configuration exists
        config = Configuration.query.filter_by(team_id=selected_team_id, tool_name=tool).first()
        
        if url:  # Save if URL is provided
            if config:
                config.url = url
                config.api_token = token
                config.updated_at = datetime.utcnow()
                print(f"Updated {tool} configuration for team {selected_team_id}: {url}")
            else:
                config = Configuration(
                    team_id=selected_team_id,
                    tool_name=tool,
                    url=url,
                    api_token=token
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
        # Use PostgreSQL for metrics data - no MongoDB dependency
        print("📊 Using PostgreSQL for metrics data")
        
        # Get metrics from PostgreSQL with date filtering
        github_metrics_raw = postgresql_metrics_service.get_team_metrics(
            selected_team_id, source='github', days=days_filter
        )
        
        jira_metrics_raw = postgresql_metrics_service.get_team_metrics(
            selected_team_id, source='jira', days=days_filter  
        )
        
        sonar_metrics_raw = postgresql_metrics_service.get_team_metrics(
            selected_team_id, source='sonar', days=days_filter
        )
        
        # Apply repository filtering to GitHub metrics (if repositories are selected)
        if selected_repo_names:
            github_metrics_filtered = []
            for metric in github_metrics_raw:
                metadata = metric.get('metadata', {})
                repo_name = metadata.get('repository', '')
                
                # Include metric if no repository specified OR if repository is selected
                if not repo_name or repo_name in selected_repo_names:
                    github_metrics_filtered.append(metric)
            
            print(f"📊 GitHub metrics filtered by repositories: {len(github_metrics_filtered)}/{len(github_metrics_raw)} metrics")
            github_metrics_raw = github_metrics_filtered
        
        print(f"📊 PostgreSQL metrics: GitHub={len(github_metrics_raw)}, Jira={len(jira_metrics_raw)}, SonarCube={len(sonar_metrics_raw)} (last {days_filter} days)")
        
        # Convert PostgreSQL metrics to compatible format for existing dashboard code
        github_metrics = convert_pg_metrics_to_pg_format(github_metrics_raw)
        jira_metrics = convert_pg_metrics_to_pg_format(jira_metrics_raw)
        sonar_metrics = convert_pg_metrics_to_pg_format(sonar_metrics_raw)
        
        # If no PostgreSQL data exists, fall back to old PostgreSQL metrics table for backward compatibility
        if not any([github_metrics_raw, jira_metrics_raw, sonar_metrics_raw]):
            print("⚠️ No PostgreSQL enhanced data found, falling back to legacy metrics table")
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_filter)
            
            github_metrics = Metric.query.filter_by(
                team_id=selected_team_id, source='github'
            ).filter(Metric.timestamp >= cutoff_date).all()
            
            jira_metrics = Metric.query.filter_by(
                team_id=selected_team_id, source='jira'
            ).filter(Metric.timestamp >= cutoff_date).all()
            
            sonar_metrics = Metric.query.filter_by(
                team_id=selected_team_id, source='sonar'
            ).filter(Metric.timestamp >= cutoff_date).all()
            
            flash('Using legacy PostgreSQL data. Consider running batch job to populate enhanced metrics.', 'info')
        
    except Exception as e:
        print(f"❌ Error fetching PostgreSQL metrics: {e}")
        
        # Final fallback to empty data with error message
        github_metrics = []
        jira_metrics = []
        sonar_metrics = []
        
        flash('PostgreSQL unavailable, showing empty dashboard.', 'warning')
        print(f"Database Error: {e}")
    
    # Process dashboard data
    dashboard_data = process_github_metrics_for_dashboard(github_metrics)
    print(f"Dashboard data processed: {dashboard_data}")
    
    # Process PR Quality and Code Quality metrics for the merged UI
    pr_quality_metrics = process_pr_quality_metrics(github_metrics)
    code_quality_metrics = process_code_quality_metrics(github_metrics)
    print(f"PR Quality metrics processed: {pr_quality_metrics}")
    print(f"Code Quality metrics processed: {code_quality_metrics}")
    
    # Get GitHub metrics count for debugging
    github_count = len(github_metrics)
    print(f"GitHub metrics count: {github_count}")
    
    # Get team members for cost calculation
    team_members = TeamMember.query.filter_by(team_id=selected_team_id).all()
    print(f"Team members: {[member.name for member in team_members]}")
    
    # Get refresh status
    refresh_needed = check_data_refresh_needed(selected_team_id)
    last_refresh = {}
    last_refresh_time = None
    
    for source in ['github', 'jira', 'sonar']:
        refresh_record = DataRefresh.query.filter_by(
            team_id=selected_team_id, source=source
        ).first()
        if refresh_record:
            last_refresh[source] = refresh_record.last_updated
            # Set the overall last refresh time to the most recent update
            if last_refresh_time is None or refresh_record.last_updated > last_refresh_time:
                last_refresh_time = refresh_record.last_updated
    
    return render_template('metrics.html', 
                         team=team,
                         github_metrics=github_metrics,
                         jira_metrics=jira_metrics,
                         sonar_metrics=sonar_metrics,
                         dashboard_data=dashboard_data,
                         pr_quality_metrics=pr_quality_metrics,
                         code_quality_metrics=code_quality_metrics,
                         team_members=team_members,
                         refresh_needed=refresh_needed,
                         last_refresh=last_refresh,
                         last_refresh_time=last_refresh_time,
                         days_filter=days_filter,
                         selected_days=days_filter)

def convert_pg_metrics_to_pg_format(pg_metrics):
    """Convert PostgreSQL enhanced metrics to legacy Metric model format for compatibility"""
    converted_metrics = []
    
    for pg_metric in pg_metrics:
        class MockMetric:
            def __init__(self, pg_data):
                self.id = pg_data['id']
                self.team_id = pg_data['team_id']
                self.source = pg_data['source']
                self.metric_type = pg_data['metric_type']
                self.metric_name = pg_data['metric_name']
                self.value = json.dumps(pg_data['value']) if isinstance(pg_data['value'], (dict, list)) else str(pg_data['value'])
                self.timestamp = pg_data['timestamp']
        
        converted_metrics.append(MockMetric(pg_metric))
    
    return converted_metrics

@main_bp.route('/api/seed-test-data', methods=['POST'])
def seed_test_data():
    """
    Create realistic test data for development and testing.
    
    This endpoint populates the database with sample metrics WITHOUT
    making any external API calls. Useful for:
    - Development when external APIs are not available
    - Testing dashboard functionality
    - Demos and presentations
    """
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        return jsonify({'error': 'No team selected'}), 400
    
    try:
        print(f"🧪 Creating test data for team {selected_team_id}")
        
        # Use centralized service to create test data
        result = centralized_data_service.create_test_data(selected_team_id)
        
        if result['success']:
            return jsonify({
                'status': 'success',
                'message': f"Created {result['metrics_created']} test metrics",
                'data': {
                    'metrics_created': result['metrics_created'],
                    'test_data_types': result['test_data_types'],
                    'duration_seconds': result['duration_seconds']
                }
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Failed to create test data',
                'error': result.get('error', 'Unknown error')
            }), 500
            
    except Exception as e:
        print(f"❌ Error creating test data: {e}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to create test data',
            'error': str(e)
        }), 500

@main_bp.route('/refresh-data/<int:team_id>', methods=['POST'])
def manual_refresh_data(team_id):
    """
    PostgreSQL-only refresh endpoint for metrics display
    
    This endpoint refreshes the metrics display by fetching data from PostgreSQL
    filtered by the selected days and repositories. It does NOT call external APIs.
    The date filtering is applied during the PostgreSQL query.
    """
    print(f"*** REFRESH DATA - PostgreSQL Query for team {team_id} ***")
    
    try:
        # Get the days filter from request (this controls what data to show)
        days_filter = int(request.form.get('days', 30))
        
        print(f"🔄 Refreshing PostgreSQL data for team {team_id}")
        print(f"   Display filter: {days_filter} days")
        
        # Get selected repositories for this team (filter by selected repositories only)
        selected_repositories = Repository.query.filter_by(team_id=team_id, selected=True).all()
        
        if not selected_repositories:
            flash('No repositories selected for this team. Please select repositories first.', 'warning')
            return redirect(url_for('main.metrics', days=days_filter))
        
        selected_repo_names = [repo.name for repo in selected_repositories]
        print(f"   Selected repositories: {selected_repo_names}")
        
        # Fetch metrics from PostgreSQL with filtering by:
        # 1. Team ID
        # 2. Days filter (show only last N days)
        # 3. Selected repositories (if metadata contains repository info)
        
        try:
            # Get filtered metrics from PostgreSQL
            github_metrics_raw = postgresql_metrics_service.get_team_metrics(
                team_id=team_id, 
                source='github', 
                days=days_filter
            )
            
            jira_metrics_raw = postgresql_metrics_service.get_team_metrics(
                team_id=team_id, 
                source='jira', 
                days=days_filter
            )
            
            sonar_metrics_raw = postgresql_metrics_service.get_team_metrics(
                team_id=team_id, 
                source='sonar', 
                days=days_filter
            )
            
            # Additional filtering by selected repositories (if metadata contains repo info)
            github_metrics_filtered = []
            for metric in github_metrics_raw:
                # Check if metric is for a selected repository
                metadata = metric.get('metadata', {})
                repo_name = metadata.get('repository', '')
                
                # Include metric if no repository specified OR if repository is selected
                if not repo_name or repo_name in selected_repo_names:
                    github_metrics_filtered.append(metric)
            
            print(f"📊 PostgreSQL metrics filtered by {days_filter} days and selected repositories:")
            print(f"   GitHub: {len(github_metrics_filtered)}/{len(github_metrics_raw)} metrics")
            print(f"   Jira: {len(jira_metrics_raw)} metrics")
            print(f"   SonarCube: {len(sonar_metrics_raw)} metrics")
            
            total_metrics = len(github_metrics_filtered) + len(jira_metrics_raw) + len(sonar_metrics_raw)
            
            if total_metrics > 0:
                flash(f'Successfully refreshed {total_metrics} metrics from PostgreSQL for last {days_filter} days.', 'success')
            else:
                flash(f'No metrics found in PostgreSQL for the last {days_filter} days. Try increasing the date range or running data collection.', 'info')
            
        except Exception as db_error:
            print(f"❌ Error fetching from PostgreSQL: {db_error}")
            flash('Error fetching data from PostgreSQL. Please try again.', 'error')
        
        # Always redirect to metrics with the specified days filter
        return redirect(url_for('main.metrics', days=days_filter))
        
    except Exception as e:
        print(f"❌ Error in PostgreSQL refresh: {e}")
        flash('Error during data refresh. Showing existing data.', 'error')
        return redirect(url_for('main.metrics', days=30))

@main_bp.route('/insights')
def insights():
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        flash('Please select a team first!', 'warning')
        return redirect(url_for('main.index'))
    
    team = Team.query.get_or_404(selected_team_id)
    return render_template('insights.html', team=team)

@main_bp.route('/insights/generate', methods=['POST'])
def generate_insights():
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        return jsonify({'error': 'No team selected'}), 400
    
    try:
        ai_service = AIService()
        
        # Get team data
        team = Team.query.get_or_404(selected_team_id)
        metrics = Metric.query.filter_by(team_id=selected_team_id).all()
        members = TeamMember.query.filter_by(team_id=selected_team_id).all()
        
        insights = ai_service.generate_team_insights(team, metrics, members)
        
        return jsonify({'insights': insights})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@main_bp.route('/insights/chat', methods=['POST'])
def chat_insights():
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        return jsonify({'error': 'No team selected'}), 400
    
    message = request.json.get('message')
    if not message:
        return jsonify({'error': 'Message is required'}), 400
    
    try:
        ai_service = AIService()
        
        # Get team context
        team = Team.query.get_or_404(selected_team_id)
        metrics = Metric.query.filter_by(team_id=selected_team_id).all()
        members = TeamMember.query.filter_by(team_id=selected_team_id).all()
        
        response = ai_service.chat_about_team(team, metrics, members, message)
        
        return jsonify({'response': response})
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': 'Chat failed',
            'error': str(e)
        }), 500

@main_bp.route('/snapshots')
def snapshots():
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        flash('Please select a team first!', 'warning')
        return redirect(url_for('main.index'))
    
    team = Team.query.get_or_404(selected_team_id)
    return render_template('snapshots.html', team=team)

@main_bp.route('/snapshots/data')
def snapshot_data():
    selected_team_id = session.get('selected_team_id')
    snapshot_type = request.args.get('type', 'team')
    days = request.args.get('days', 30, type=int)
    
    if not selected_team_id:
        return jsonify({'error': 'No team selected'}), 400
    
    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Get metrics for the period
    metrics = Metric.query.filter(
        Metric.team_id == selected_team_id,
        Metric.timestamp >= start_date,
        Metric.timestamp <= end_date
    ).all()
    
    # Process metrics based on snapshot type
    data = process_snapshot_data(metrics, snapshot_type)
    
    return jsonify(data)

def check_data_refresh_needed(team_id):
    """Check if data refresh is needed (older than 1 day)"""
    refresh_records = DataRefresh.query.filter_by(team_id=team_id).all()
    
    if not refresh_records:
        return True
    
    for record in refresh_records:
        if record.last_updated < datetime.utcnow() - timedelta(days=1):
            return True
    
    return False

def refresh_team_data(team_id):
    """Refresh team data from all configured sources"""
    try:
        # Get team configurations
        configs = Configuration.query.filter_by(team_id=team_id).all()
        config_dict = {config.tool_name: config for config in configs}
        
        print(f"Starting data refresh for team {team_id}")
        
        # Refresh GitHub data
        if 'github' in config_dict:
            try:
                print(f"Refreshing GitHub data...")
                # Skip GitHub refresh for now to prevent hanging
                # github_service = GitHubService(config_dict['github'].url, config_dict['github'].api_token)
                # github_service.fetch_metrics(team_id)
                update_refresh_status(team_id, 'github')
                print(f"GitHub data refresh skipped (using existing data)")
            except Exception as e:
                print(f"Error refreshing GitHub data: {e}")
                return False
        
        # Refresh Jira data
        if 'jira' in config_dict:
            try:
                print(f"Refreshing Jira data...")
                jira_service = JiraService(config_dict['jira'].url, config_dict['jira'].api_token)
                jira_service.fetch_metrics(team_id)
                update_refresh_status(team_id, 'jira')
                print(f"Jira data refresh completed")
            except Exception as e:
                print(f"Error refreshing Jira data: {e}")
        
        # Refresh SonarCube data
        if 'sonar' in config_dict:
            try:
                print(f"Refreshing SonarCube data...")
                sonar_service = SonarService(config_dict['sonar'].url, config_dict['sonar'].api_token)
                sonar_service.fetch_metrics(team_id)
                update_refresh_status(team_id, 'sonar')
                print(f"SonarCube data refresh completed")
            except Exception as e:
                print(f"Error refreshing SonarCube data: {e}")
        
        print(f"Data refresh completed for team {team_id}")
        return True
    
    except Exception as e:
        print(f"Error refreshing data for team {team_id}: {str(e)}")
        return False

def update_refresh_status(team_id, source):
    """Update data refresh status"""
    refresh_record = DataRefresh.query.filter_by(team_id=team_id, source=source).first()
    
    if refresh_record:
        refresh_record.last_updated = datetime.utcnow()
        refresh_record.status = 'success'
    else:
        refresh_record = DataRefresh(
            team_id=team_id,
            source=source,
            last_updated=datetime.utcnow(),
            status='success'
        )
        db.session.add(refresh_record)
    
    db.session.commit()

def process_snapshot_data(metrics, snapshot_type):
    """Process metrics data for different snapshot types"""
    data = {
        'labels': [],
        'datasets': []
    }
    
    if snapshot_type == 'individual':
        # Collect GitHub data from actual contributors
        developer_commits = {}
        developer_prs = {}
        
        for metric in metrics:
            if metric.source == 'github':
                try:
                    metric_data = json.loads(metric.value)
                    
                    # Process commit data
                    if metric.metric_type == 'commits' and 'developer_commits' in metric_data:
                        for dev, commits in metric_data['developer_commits'].items():
                            if dev not in developer_commits:
                                developer_commits[dev] = 0
                            developer_commits[dev] += commits
                    
                    # Process PR data from actual GitHub response
                    elif metric.metric_type == 'pull_requests' and 'developer_prs' in metric_data:
                        for dev, pr_info in metric_data['developer_prs'].items():
                            if dev not in developer_prs:
                                developer_prs[dev] = 0
                            developer_prs[dev] += pr_info.get('count', 0)
                
                except (json.JSONDecodeError, KeyError) as e:
                    continue
        
        # Create chart data based on actual GitHub contributors
        if developer_commits or developer_prs:
            all_developers = set(developer_commits.keys()) | set(developer_prs.keys())
            member_names = list(all_developers)
            commit_counts = [developer_commits.get(dev, 0) for dev in member_names]
            pr_counts = [developer_prs.get(dev, 0) for dev in member_names]
            
            # Include additional data for table display with real GitHub data
            member_data = []
            for dev in member_names:
                member_data.append({
                    'name': dev,
                    'technology': 'Various',  # GitHub doesn't provide this
                    'band': 'N/A',           # GitHub doesn't provide this
                    'commits': developer_commits.get(dev, 0),
                    'prs': developer_prs.get(dev, 0)
                })
            
            data = {
                'labels': member_names,
                'datasets': [
                    {
                        'label': 'Commits',
                        'data': commit_counts,
                        'backgroundColor': 'rgba(54, 162, 235, 0.8)',
                        'borderColor': 'rgba(54, 162, 235, 1)',
                        'borderWidth': 1
                    },
                    {
                        'label': 'Pull Requests',
                        'data': pr_counts,
                        'backgroundColor': 'rgba(255, 99, 132, 0.8)',
                        'borderColor': 'rgba(255, 99, 132, 1)',
                        'borderWidth': 1
                    }
                ],
                'members': member_data
            }
        
    elif snapshot_type == 'team':
        # Aggregate team-level metrics
        total_commits = 0
        total_prs = 0
        
        for metric in metrics:
            if metric.source == 'github':
                try:
                    metric_data = json.loads(metric.value)
                    
                    if metric.metric_type == 'commits' and 'total_commits' in metric_data:
                        total_commits += metric_data['total_commits']
                    elif metric.metric_type == 'pull_requests' and isinstance(metric_data, list):
                        total_prs += len(metric_data)
                
                except (json.JSONDecodeError, KeyError):
                    continue
        
        data = {
            'labels': ['Commits', 'Pull Requests'],
            'datasets': [{
                'label': 'Team Activity',
                'data': [total_commits, total_prs],
                'backgroundColor': ['rgba(54, 162, 235, 0.8)', 'rgba(255, 99, 132, 0.8)'],
                'borderColor': ['rgba(54, 162, 235, 1)', 'rgba(255, 99, 132, 1)'],
                'borderWidth': 1
            }]
        }
    
    return data

@main_bp.route('/test-debug')
def test_debug():
    """Serve the test debug page"""
    from flask import send_from_directory
    import os
    return send_from_directory(os.getcwd(), 'test_button.html')

@main_bp.route('/test-connections', methods=['POST'])
def test_connections():
    """Test connections for all configured tools"""
    selected_team_id = session.get('selected_team_id')
    
    # Allow testing even without a selected team for debugging
    if not selected_team_id:
        print("⚠️ No team selected, but proceeding with connection test")
    
    # Get form data for testing (might be unsaved changes)
    github_url = request.form.get('github_url', '').strip()
    github_token = request.form.get('github_token', '').strip()
    jira_url = request.form.get('jira_url', '').strip()
    jira_token = request.form.get('jira_token', '').strip()
    sonar_url = request.form.get('sonar_url', '').strip()
    sonar_token = request.form.get('sonar_token', '').strip()
    
    print(f"🔍 Form data received:")
    print(f"   GitHub URL: {github_url}")
    print(f"   GitHub Token: {github_token[:10] if github_token else 'None'}...")
    print(f"   Jira URL: {jira_url}")
    print(f"   Jira Token: {jira_token[:10] if jira_token else 'None'}...")
    print(f"   Sonar URL: {sonar_url}")
    print(f"   Sonar Token: {sonar_token[:10] if sonar_token else 'None'}...")
    
    results = {}
    
    # Test GitHub connection
    if github_url and github_token:
        try:
            print(f"🔍 Testing GitHub connection: {github_url}")
            from services.github_service import GitHubService
            github_service = GitHubService(github_url, github_token)
            
            # Test basic authentication
            headers = {
                'Authorization': f'Bearer {github_token}',
                'Accept': 'application/vnd.github.v3+json'
            }
            
            # Extract base domain for API call
            if 'github.com' in github_url and 'github.ibm.com' not in github_url:
                test_url = 'https://api.github.com/user'
            else:
                url_parts = github_url.split('/')
                base_domain = f"{url_parts[0]}//{url_parts[2]}"
                test_url = f'{base_domain}/api/v3/user'
            
            response = requests.get(test_url, headers=headers, timeout=10, verify=False)
            
            if response.status_code == 200:
                user_data = response.json()
                username = user_data.get('login', 'Unknown')
                results['github'] = {
                    'status': 'success',
                    'message': f'✅ Connected successfully as {username}',
                    'details': f'Authentication successful'
                }
                print(f"✅ GitHub connection successful: {username}")
            else:
                results['github'] = {
                    'status': 'error',
                    'message': '❌ Authentication failed',
                    'details': f'HTTP {response.status_code}: {response.text[:100]}'
                }
                print(f"❌ GitHub connection failed: {response.status_code}")
                
        except Exception as e:
            results['github'] = {
                'status': 'error',
                'message': '❌ Connection failed',
                'details': str(e)[:100]
            }
            print(f"❌ GitHub connection error: {e}")
    else:
        print("⚠️ Skipping GitHub test - missing URL or token")
    
    # Test Jira connection
    if jira_url and jira_token:
        try:
            print(f"🔍 Testing Jira connection: {jira_url}")
            
            # Test Jira API
            headers = {
                'Authorization': f'Bearer {jira_token}',
                'Accept': 'application/json'
            }
            
            test_url = f"{jira_url.rstrip('/')}/rest/api/2/myself"
            response = requests.get(test_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                user_data = response.json()
                username = user_data.get('displayName', user_data.get('name', 'Unknown'))
                results['jira'] = {
                    'status': 'success',
                    'message': f'✅ Connected successfully as {username}',
                    'details': 'Authentication successful'
                }
                print(f"✅ Jira connection successful: {username}")
            else:
                results['jira'] = {
                    'status': 'error',
                    'message': '❌ Authentication failed',
                    'details': f'HTTP {response.status_code}: {response.text[:100]}'
                }
                print(f"❌ Jira connection failed: {response.status_code}")
                
        except Exception as e:
            results['jira'] = {
                'status': 'error',
                'message': '❌ Connection failed',
                'details': str(e)[:100]
            }
            print(f"❌ Jira connection error: {e}")
    else:
        print("⚠️ Skipping Jira test - missing URL or token")
    
    # Test SonarCube connection
    if sonar_url and sonar_token:
        try:
            print(f"🔍 Testing SonarCube connection: {sonar_url}")
            
            # Test SonarCube API
            headers = {
                'Authorization': f'Bearer {sonar_token}'
            }
            
            test_url = f"{sonar_url.rstrip('/')}/api/authentication/validate"
            response = requests.get(test_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('valid', False):
                    results['sonar'] = {
                        'status': 'success',
                        'message': '✅ Connected successfully',
                        'details': 'Authentication successful'
                    }
                    print(f"✅ SonarCube connection successful")
                else:
                    results['sonar'] = {
                        'status': 'error',
                        'message': '❌ Invalid token',
                        'details': 'Token validation failed'
                    }
            else:
                results['sonar'] = {
                    'status': 'error',
                    'message': '❌ Authentication failed',
                    'details': f'HTTP {response.status_code}: {response.text[:100]}'
                }
                print(f"❌ SonarCube connection failed: {response.status_code}")
                
        except Exception as e:
            results['sonar'] = {
                'status': 'error',
                'message': '❌ Connection failed',
                'details': str(e)[:100]
            }
            print(f"❌ SonarCube connection error: {e}")
    else:
        print("⚠️ Skipping SonarCube test - missing URL or token")
    
    print(f"🔍 Returning results: {results}")
    return jsonify(results)

@main_bp.route('/batch-jobs')
def batch_jobs():
    """Display batch job management interface"""
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        flash('Please select a team first!', 'warning')
        return redirect(url_for('main.index'))
    
    team = Team.query.get_or_404(selected_team_id)
    
    # Get recent batch jobs
    recent_jobs = BatchJobAudit.query.filter_by(team_id=selected_team_id).order_by(BatchJobAudit.start_time.desc()).limit(20).all()
    
    # Get scheduler status
    scheduler_status = batch_scheduler.get_job_status()
    
    # Get batch job configuration
    configs = BatchJobConfig.query.all()
    config_dict = {config.key: config for config in configs}
    
    return render_template('batch_jobs.html', 
                         team=team, 
                         recent_jobs=recent_jobs,
                         scheduler_status=scheduler_status,
                         configs=config_dict)

@main_bp.route('/batch-jobs/trigger', methods=['POST'])
def trigger_batch_job():
    """Manually trigger a batch job"""
    job_type = request.form.get('job_type', 'metrics_fetch')
    
    try:
        success = batch_scheduler.trigger_manual_job(job_type)
        if success:
            flash(f'Batch job "{job_type}" triggered successfully!', 'success')
        else:
            flash(f'Failed to trigger batch job "{job_type}"', 'error')
    except Exception as e:
        flash(f'Error triggering batch job: {str(e)}', 'error')
    
    return redirect(url_for('main.batch_jobs'))

@main_bp.route('/batch-jobs/config/update', methods=['POST'])
def update_batch_config():
    """Update batch job configuration"""
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        return jsonify({'error': 'No team selected'}), 400
    
    try:
        # Update configurations
        for key in ['metrics_fetch_interval_hours', 'metrics_fetch_enabled', 'incremental_fetch_hours']:
            value = request.form.get(key)
            if value is not None:
                config = BatchJobConfig.query.filter_by(key=key).first()
                if config:
                    config.value = value
                    config.updated_at = datetime.utcnow()
                else:
                    config = BatchJobConfig(key=key, value=value)
                    db.session.add(config)
        
        db.session.commit()
        
        # Restart scheduler with new configuration if enabled
        if request.form.get('restart_scheduler') == 'true':
            batch_scheduler.stop()
            batch_scheduler.start()
            flash('Batch job configuration updated and scheduler restarted!', 'success')
        else:
            flash('Batch job configuration updated!', 'success')
        
    except Exception as e:
        flash(f'Error updating configuration: {str(e)}', 'error')
    
    return redirect(url_for('main.batch_jobs'))

@main_bp.route('/api/metrics/<int:team_id>')
def api_team_metrics(team_id):
    """API endpoint to get team metrics from PostgreSQL"""
    try:
        days = request.args.get('days', default=30, type=int)
        source = request.args.get('source')  # Optional filter by source
        metric_type = request.args.get('metric_type')  # Optional filter by metric type
        
        # Get metrics from PostgreSQL with date filtering
        metrics = postgresql_metrics_service.get_team_metrics(
            team_id=team_id,
            source=source,
            days=days,
            metric_type=metric_type
        )
        
        return jsonify({
            'success': True,
            'team_id': team_id,
            'days_filter': days,
            'total_metrics': len(metrics),
            'metrics': metrics
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@main_bp.route('/api/metrics/summary/<int:team_id>')
def api_metrics_summary(team_id):
    """API endpoint to get metrics summary for a team"""
    try:
        days = request.args.get('days', default=30, type=int)
        
        # Get summary from PostgreSQL
        summary = postgresql_metrics_service.get_metrics_summary(team_id, days)
        
        return jsonify({
            'success': True,
            'team_id': team_id,
            'days_filter': days,
            'summary': summary
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@main_bp.route('/api/trigger-full-sync', methods=['POST'])
def trigger_full_historical_sync():
    """
    Trigger full historical data collection for ALL teams and ALL tools.
    
    This endpoint collects complete historical data from:
    - GitHub: All repositories, all commits, all PRs, all contributors
    - Jira: All issues, all story points, all sprints  
    - SonarCube: All projects, all metrics, all quality data
    
    No date filtering is applied during collection - everything is fetched.
    """
    try:
        print("🚀 Full historical sync triggered via API")
        
        # Start data collection in background thread
        import threading
        from flask import copy_current_request_context
        
        @copy_current_request_context
        def background_full_sync():
            """Run full historical sync in background thread"""
            try:
                print("🚀 Starting full historical sync for ALL teams")
                result = centralized_data_service.collect_all_team_data(full_historical_sync=True)
                if result.get('teams_successful', 0) > 0:
                    print(f"✅ Full historical sync completed successfully")
                    print(f"📊 Teams processed: {result.get('teams_successful', 0)}/{result.get('teams_processed', 0)}")
                    print(f"📊 Total metrics: {result.get('total_metrics_collected', 0)}")
                else:
                    print(f"⚠️ Full historical sync failed: {result.get('errors', [])}")
            except Exception as e:
                print(f"❌ Full historical sync exception: {e}")
        
        # Start background thread
        thread = threading.Thread(target=background_full_sync)
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'status': 'success',
            'message': 'Full historical data collection started for all teams',
            'mode': 'full_historical',
            'note': 'This will collect ALL historical data from GitHub, Jira, and SonarCube. Check console logs for progress.'
        })
        
    except Exception as e:
        print(f"❌ Error triggering full historical sync: {e}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to trigger full historical sync',
            'error': str(e)
        }), 500

@main_bp.route('/api/trigger-incremental-sync', methods=['POST'])
def trigger_incremental_sync():
    """
    Trigger incremental data collection for ALL teams and ALL tools.
    
    This is the default sync mode that collects recent updates.
    """
    try:
        print("🚀 Incremental sync triggered via API")
        
        # Start data collection in background thread
        import threading
        from flask import copy_current_request_context
        
        @copy_current_request_context
        def background_incremental_sync():
            """Run incremental sync in background thread"""
            try:
                print("🚀 Starting incremental sync for ALL teams")
                result = centralized_data_service.collect_all_team_data(full_historical_sync=False)
                if result.get('teams_successful', 0) > 0:
                    print(f"✅ Incremental sync completed successfully")
                    print(f"📊 Teams processed: {result.get('teams_successful', 0)}/{result.get('teams_processed', 0)}")
                    print(f"📊 Total metrics: {result.get('total_metrics_collected', 0)}")
                else:
                    print(f"⚠️ Incremental sync failed: {result.get('errors', [])}")
            except Exception as e:
                print(f"❌ Error triggering incremental sync: {e}")
                return jsonify({
                    'status': 'error',
                    'message': 'Failed to trigger incremental sync',
                    'error': str(e)
                }), 500
        
        # Start background thread
        thread = threading.Thread(target=background_incremental_sync)
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'status': 'success', 
            'message': 'Incremental data collection started for all teams',
            'mode': 'incremental',
            'note': 'This will collect recent data updates from all tools. Check console logs for progress.'
        })
        
    except Exception as e:
        print(f"❌ Error triggering incremental sync: {e}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to trigger incremental sync',
            'error': str(e)
        }), 500

@main_bp.route('/api/refresh-postgres-data/<int:team_id>', methods=['POST'])
def refresh_postgres_data(team_id):
    """
    API endpoint for PostgreSQL-only data refresh
    
    This endpoint fetches and returns filtered metrics data from PostgreSQL
    based on the days filter and selected repositories. No external API calls.
    """
    try:
        # Get parameters from request
        days_filter = int(request.json.get('days', 30))
        
        print(f"🔄 API: Fetching PostgreSQL data for team {team_id}, last {days_filter} days")
        
        # Get selected repositories for filtering
        selected_repositories = Repository.query.filter_by(team_id=team_id, selected=True).all()
        
        if not selected_repositories:
            return jsonify({
                'success': False,
                'error': 'No repositories selected for this team',
                'message': 'Please select repositories first in the Repository Management tab'
            }), 400
        
        selected_repo_names = [repo.name for repo in selected_repositories]
        
        # Fetch filtered metrics from PostgreSQL
        github_metrics_raw = postgresql_metrics_service.get_team_metrics(
            team_id=team_id, 
            source='github', 
            days=days_filter
        )
        
        jira_metrics_raw = postgresql_metrics_service.get_team_metrics(
            team_id=team_id, 
            source='jira', 
            days=days_filter
        )
        
        sonar_metrics_raw = postgresql_metrics_service.get_team_metrics(
            team_id=team_id, 
            source='sonar', 
            days=days_filter
        )
        
        # Filter GitHub metrics by selected repositories
        github_metrics_filtered = []
        for metric in github_metrics_raw:
            metadata = metric.get('metadata', {})
            repo_name = metadata.get('repository', '')
            
            # Include metric if no repository specified OR if repository is selected
            if not repo_name or repo_name in selected_repo_names:
                github_metrics_filtered.append(metric)
        
        # Calculate statistics
        total_metrics = len(github_metrics_filtered) + len(jira_metrics_raw) + len(sonar_metrics_raw)
        
        print(f"📊 API: Returning {total_metrics} metrics filtered by {days_filter} days and selected repositories")
        
        return jsonify({
            'success': True,
            'team_id': team_id,
            'days_filter': days_filter,
            'selected_repositories': selected_repo_names,
            'metrics_summary': {
                'github': {
                    'total': len(github_metrics_raw),
                    'filtered': len(github_metrics_filtered)
                },
                'jira': len(jira_metrics_raw),
                'sonar': len(sonar_metrics_raw),
                'total_metrics': total_metrics
            },
            'data': {
                'github_metrics': github_metrics_filtered,
                'jira_metrics': jira_metrics_raw,
                'sonar_metrics': sonar_metrics_raw
            },
            'message': f'Successfully fetched {total_metrics} metrics from PostgreSQL for last {days_filter} days'
        })
        
    except Exception as e:
        print(f"❌ API: Error fetching PostgreSQL data for team {team_id}: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'message': 'Failed to fetch data from PostgreSQL'
        }), 500