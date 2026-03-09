import json
import requests
from datetime import datetime, timedelta
from flask import render_template, request, redirect, url_for, flash, session, jsonify, send_from_directory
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
                metric_data = json.loads(metric.value) if metric.value else {}
                metric_type = metric.metric_type
            
            # Process code statistics
            if metric_type == 'code_statistics':
                dashboard_data['repositories_analyzed'] += 1
            
            # Process language statistics
            elif metric_type == 'languages':
                # The language data might be stored directly in metric_data or in a nested structure
                languages = metric_data if isinstance(metric_data, dict) else {}
                
                for lang, lines in languages.items():
                    # Add to total lines of code
                    dashboard_data['total_lines_of_code'] += lines
                    
                    # Track by technology
                    if lang in dashboard_data['lines_by_technology']:
                        dashboard_data['lines_by_technology'][lang] += lines
                    else:
                        dashboard_data['lines_by_technology'][lang] = lines
            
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
    
    # Clear any cached data when switching teams
    old_team_id = session.get('selected_team_id')
    if old_team_id and old_team_id != team_id:
        # Clear session-based cache for the old team
        cache_keys_to_clear = [f'metrics_cache_{old_team_id}', f'dashboard_data_{old_team_id}', 
                              f'last_refresh_{old_team_id}', f'team_data_{old_team_id}']
        for key in cache_keys_to_clear:
            session.pop(key, None)
    
    session['selected_team_id'] = team_id
    flash(f'Team "{team.name}" selected successfully!', 'success')
    
    # Redirect to teams management page instead of index
    return redirect(url_for('main.teams'))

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
    
    # Clear any cached data to ensure fresh load for team switching
    cache_key = f'team_metrics_{selected_team_id}_{days_filter}'
    if cache_key in session:
        del session[cache_key]
    
    print(f"📅 Filtering metrics for last {days_filter} days")
    
    # Get selected repositories for filtering
    selected_repositories = Repository.query.filter_by(team_id=selected_team_id, selected=True).all()
    selected_repo_names = [repo.name for repo in selected_repositories] if selected_repositories else []
    
    print(f"📁 Selected repositories for filtering: {selected_repo_names}")
    
    # Initialize empty defaults to ensure zero values instead of old data
    github_metrics = []
    jira_metrics = []
    sonar_metrics = []
    github_data = process_github_metrics([], days_filter)  # Initialize empty github_data
    dashboard_data = {
        'total_commits': 0,
        'total_prs': 0,
        'total_issues': 0,
        'code_coverage': 0,
        'avg_pr_time': 0,
        'active_contributors': 0
    }
    
    try:
        # Use PostgreSQL for metrics data - no MongoDB dependency
        print("📊 Using PostgreSQL for metrics data")
        print(f"   Selected team ID: {selected_team_id}")
        print(f"   Days filter: {days_filter}")
        print(f"   Selected repositories: {selected_repo_names}")
        
        # Get metrics from PostgreSQL with team and date filtering
        github_metrics_raw = postgresql_metrics_service.get_team_metrics(
            selected_team_id, source='github', days=days_filter
        )
        
        # Get commits using Git timestamp filtering (not collection timestamp)
        github_commits_filtered = postgresql_metrics_service.get_commits_summary_for_dashboard(
            selected_team_id, days=days_filter
        )
        
        # Remove commits from regular metrics since we're handling them separately
        github_metrics_non_commits = [
            metric for metric in github_metrics_raw 
            if (hasattr(metric, 'metric_type') and metric.metric_type not in ['commits', 'commit', 'commits_summary']) or
               (isinstance(metric, dict) and metric.get('metric_type') not in ['commits', 'commit', 'commits_summary'])
        ]
        
        # Combine filtered commits with other metrics
        github_metrics_raw = github_commits_filtered + github_metrics_non_commits
        
        jira_metrics_raw = postgresql_metrics_service.get_team_metrics(
            selected_team_id, source='jira', days=days_filter  
        )
        
        sonar_metrics_raw = postgresql_metrics_service.get_team_metrics(
            selected_team_id, source='sonar', days=days_filter
        )
        
        print(f"   Raw metrics fetched: GitHub={len(github_metrics_raw)}, Jira={len(jira_metrics_raw)}, SonarCube={len(sonar_metrics_raw)}")
        
        # Apply repository filtering to GitHub metrics (if repositories are selected)
        github_metrics_filtered = []
        repositories_in_metrics = set()
        
        if selected_repo_names:
            print(f"🔍 Applying repository filtering...")
            
            for metric in github_metrics_raw:
                # Handle both dictionary and MockMetric object formats
                if hasattr(metric, 'metadata'):
                    # MockMetric object format (from converted data)
                    metadata = metric.metadata if metric.metadata else {}
                elif isinstance(metric, dict):
                    # Raw dictionary format (direct from PostgreSQL service)
                    metadata = metric.get('metadata', {}) or metric.get('metric_metadata', {}) or {}
                else:
                    # Fallback: try to get metadata if available
                    metadata = getattr(metric, 'metadata', {}) or {}
                
                repo_name = metadata.get('repository', '') if isinstance(metadata, dict) else ''
                
                # Track all repository names found in metrics for debugging
                if repo_name:
                    repositories_in_metrics.add(repo_name)
                
                # Include metric if:
                # 1. No repository specified in metadata (legacy data)
                # 2. Repository name matches selected repositories
                if not repo_name or repo_name in selected_repo_names:
                    github_metrics_filtered.append(metric)
            
            print(f"📊 Repository filtering results:")
            print(f"   Total GitHub metrics: {len(github_metrics_raw)}")
            print(f"   Repository names in metrics: {list(repositories_in_metrics)}")
            print(f"   Selected repository names: {selected_repo_names}")
            print(f"   Filtered GitHub metrics: {len(github_metrics_filtered)}")
            
            # Show warning if no matches found
            if github_metrics_raw and not github_metrics_filtered:
                mismatch_msg = f"Repository name mismatch detected. Metrics contain: {list(repositories_in_metrics)}, but selected repos are: {selected_repo_names}. Showing all data."
                print(f"⚠️ {mismatch_msg}")
                flash(mismatch_msg, 'warning')
                github_metrics_filtered = github_metrics_raw  # Show all data if mismatch
            
            github_metrics_raw = github_metrics_filtered
        else:
            print(f"📊 No repositories selected - showing all GitHub metrics: {len(github_metrics_raw)}")
        
        print(f"📊 Final PostgreSQL metrics: GitHub={len(github_metrics_raw)}, Jira={len(jira_metrics_raw)}, SonarCube={len(sonar_metrics_raw)} (last {days_filter} days)")
        
        # Use PostgreSQL metrics directly - no conversion needed
        github_metrics = github_metrics_raw
        jira_metrics = jira_metrics_raw
        sonar_metrics = sonar_metrics_raw
        
        # If data exists, process it; otherwise keep zero defaults
        if any([github_metrics_raw, jira_metrics_raw, sonar_metrics_raw]):
            # Process dashboard data using PostgreSQL dictionary format directly
            github_data = process_github_metrics(github_metrics, days_filter)
            # Calculate total lines of code from technology breakdown
            total_lines_of_code = sum(github_data['languages'].values()) if github_data['languages'] else 0
            
            dashboard_data = {
                'total_commits': github_data['commits']['total'],
                'total_prs': github_data['pull_requests']['total'],
                'total_pull_requests': github_data['pull_requests']['total'],  # Template expects this field name
                'total_issues': 0,  # From Jira metrics
                'code_coverage': 0,  # From SonarQube metrics
                'avg_pr_time': github_data['pull_request_quality']['timing_metrics']['avg_merge_time_hours'],
                'avg_lines_per_pr': github_data['pull_request_quality'].get('avg_lines_per_pr', 0),
                'active_contributors': len(github_data['contributors']),
                # Add Total Lines of Code (sum of all technologies)
                'total_lines_of_code': total_lines_of_code,
                # Add repositories analyzed count
                'repositories_analyzed': github_data.get('repositories_analyzed', 0),
                # Add Technology Distribution data
                'lines_by_technology': github_data['languages'],
                # Add Team Contributors data 
                'contributor_names': [contributor.get('login', contributor.get('name', str(contributor))) 
                                    for contributor in github_data['contributors'] if contributor]
            }
            print(f"Dashboard data processed: {dashboard_data}")
        else:
            print("📊 No PostgreSQL enhanced data found, checking legacy metrics table")
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_filter)
            
            github_metrics_legacy = Metric.query.filter_by(
                team_id=selected_team_id, source='github'
            ).filter(Metric.timestamp >= cutoff_date).all()
            
            jira_metrics_legacy = Metric.query.filter_by(
                team_id=selected_team_id, source='jira'
            ).filter(Metric.timestamp >= cutoff_date).all()
            
            sonar_metrics_legacy = Metric.query.filter_by(
                team_id=selected_team_id, source='sonar'
            ).filter(Metric.timestamp >= cutoff_date).all()
            
            if any([github_metrics_legacy, jira_metrics_legacy, sonar_metrics_legacy]):
                github_metrics = github_metrics_legacy
                jira_metrics = jira_metrics_legacy
                sonar_metrics = sonar_metrics_legacy
                github_data = process_github_metrics(github_metrics, days_filter)
                # Calculate total lines of code from technology breakdown
                total_lines_of_code = sum(github_data['languages'].values()) if github_data['languages'] else 0
                
                dashboard_data = {
                    'total_commits': github_data['commits']['total'],
                    'total_prs': github_data['pull_requests']['total'],
                    'total_pull_requests': github_data['pull_requests']['total'],  # Template expects this field name
                    'total_issues': 0,
                    'code_coverage': 0,
                    'avg_pr_time': github_data['pull_request_quality']['timing_metrics']['avg_merge_time_hours'],
                    'avg_lines_per_pr': github_data['pull_request_quality'].get('avg_lines_per_pr', 0),
                    'active_contributors': len(github_data['contributors']),
                    # Add Total Lines of Code (sum of all technologies)
                    'total_lines_of_code': total_lines_of_code,
                    # Add repositories analyzed count
                    'repositories_analyzed': github_data.get('repositories_analyzed', 0),
                    # Add Technology Distribution data
                    'lines_by_technology': github_data['languages'],
                    # Add Team Contributors data 
                    'contributor_names': [contributor.get('login', contributor.get('name', str(contributor))) 
                                        for contributor in github_data['contributors'] if contributor]
                }
                flash('Using legacy PostgreSQL data. Consider running batch job to populate enhanced metrics.', 'info')
            else:
                # No data found anywhere - display zero values
                print("📊 No metrics data found for this team and time period - displaying zero values")
                github_data = process_github_metrics([], days_filter)  # Empty data returns zeros
                flash('No metrics data available for the selected time period. Try collecting data or selecting a different time range.', 'info')
        
    except Exception as e:
        print(f"❌ Error fetching PostgreSQL metrics: {e}")
        print(f"   Error type: {type(e).__name__}")
        print(f"   Selected team ID: {selected_team_id}")
        print(f"   Days filter: {days_filter}")
        
        # Import traceback for better error reporting
        import traceback
        print("📄 Full traceback:")
        traceback.print_exc()
        
        # Ensure zero values on error
        github_metrics = []
        jira_metrics = []
        sonar_metrics = []
        github_data = process_github_metrics([], days_filter)  # Initialize empty github_data on error
        dashboard_data = {
            'total_commits': 0,
            'total_prs': 0,
            'total_pull_requests': 0,  # Template expects this field name
            'total_issues': 0,
            'code_coverage': 0,
            'avg_pr_time': 0,
            'avg_lines_per_pr': 0,
            'active_contributors': 0,
            # Add empty Total Lines of Code
            'total_lines_of_code': 0,
            # Add empty repositories analyzed count
            'repositories_analyzed': 0,
            # Add empty Technology Distribution data
            'lines_by_technology': {},
            # Add empty Team Contributors data 
            'contributor_names': []
        }
        
        flash(f'PostgreSQL query error: {str(e)[:100]}... Check logs for details.', 'warning')
        print(f"Database Error: {e}")
    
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
                         github_data=github_data,
                         jira_metrics=jira_metrics,
                         sonar_metrics=sonar_metrics,
                         dashboard_data=dashboard_data,
                         team_members=team_members,
                         refresh_needed=refresh_needed,
                         last_refresh=last_refresh,
                         last_refresh_time=last_refresh_time,
                         days_filter=days_filter,
                         selected_days=days_filter)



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
        
        # Get selected repositories for filtering
        selected_repositories = Repository.query.filter_by(team_id=team_id, selected=True).all()
        selected_repo_names = [repo.name for repo in selected_repositories] if selected_repositories else []
        
        print(f"   Selected repositories for filtering: {selected_repo_names}")
        
        # Fetch metrics from PostgreSQL with filtering by:
        # 1. Team ID
        # 2. Days filter (show only last N days)
        # 3. Selected repositories (if metadata contains repository info)
        
        try:
            # Get filtered metrics from PostgreSQL by team and time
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
            
            # Apply repository filtering to GitHub metrics (if repositories are selected)
            github_metrics_filtered = []
            repositories_in_metrics = set()
            
            if selected_repo_names:
                print(f"🔍 Applying repository filtering during refresh...")
                
                for metric in github_metrics_raw:
                    # Handle both dictionary and MockMetric object formats
                    if hasattr(metric, 'metadata'):
                        # MockMetric object format
                        metadata = metric.metadata if metric.metadata else {}
                    elif isinstance(metric, dict):
                        # Raw dictionary format (direct from PostgreSQL service)
                        metadata = metric.get('metadata', {}) or metric.get('metric_metadata', {}) or {}
                    else:
                        # Fallback: try to get metadata if available
                        metadata = getattr(metric, 'metadata', {}) or {}
                    
                    repo_name = metadata.get('repository', '') if isinstance(metadata, dict) else ''
                    
                    # Track repository names found in metrics
                    if repo_name:
                        repositories_in_metrics.add(repo_name)
                    
                    # Include metric if no repository specified OR if repository is selected
                    if not repo_name or repo_name in selected_repo_names:
                        github_metrics_filtered.append(metric)
                
                print(f"📊 Refresh repository filtering results:")
                print(f"   Repository names in metrics: {list(repositories_in_metrics)}")
                print(f"   Selected repository names: {selected_repo_names}")
                print(f"   GitHub metrics after filtering: {len(github_metrics_filtered)}/{len(github_metrics_raw)}")
                
                # Handle repository name mismatch gracefully
                if github_metrics_raw and not github_metrics_filtered:
                    print(f"⚠️ API: Repository name mismatch - showing all data")
                    github_metrics_filtered = github_metrics_raw
                
                github_metrics_raw = github_metrics_filtered
            
            total_metrics = len(github_metrics_raw) + len(jira_metrics_raw) + len(sonar_metrics_raw)
            
            print(f"📊 PostgreSQL metrics after filtering:")
            print(f"   GitHub: {len(github_metrics_raw)} metrics")
            print(f"   Jira: {len(jira_metrics_raw)} metrics")
            print(f"   SonarCube: {len(sonar_metrics_raw)} metrics")
            print(f"   Total: {total_metrics} metrics")
            
            if total_metrics > 0:
                flash(f'Successfully refreshed {total_metrics} metrics from PostgreSQL for last {days_filter} days and selected repositories.', 'success')
            else:
                flash(f'No metrics found for the last {days_filter} days and selected repositories. Try adjusting filters or running data collection.', 'info')
            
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
        selected_repo_names = [repo.name for repo in selected_repositories] if selected_repositories else []
        
        # Fetch metrics from PostgreSQL by team and time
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
        
        # Apply repository filtering to GitHub metrics (if repositories are selected)
        github_metrics_filtered = []
        repositories_in_metrics = set()
        
        if selected_repo_names:
            print(f"🔍 API: Applying repository filtering...")
            
            for metric in github_metrics_raw:
                # Handle both dictionary and MockMetric object formats
                if hasattr(metric, 'metadata'):
                    # MockMetric object format (from converted data)
                    metadata = metric.metadata if metric.metadata else {}
                elif isinstance(metric, dict):
                    # Raw dictionary format (direct from PostgreSQL service)
                    metadata = metric.get('metadata', {}) or metric.get('metric_metadata', {}) or {}
                else:
                    # Fallback: try to get metadata if available
                    metadata = getattr(metric, 'metadata', {}) or {}
                
                repo_name = metadata.get('repository', '') if isinstance(metadata, dict) else ''
                
                # Track repository names found in metrics
                if repo_name:
                    repositories_in_metrics.add(repo_name)
                
                # Include metric if no repository specified OR if repository is selected
                if not repo_name or repo_name in selected_repo_names:
                    github_metrics_filtered.append(metric)
            
            print(f"📊 API repository filtering results:")
            print(f"   Repository names in metrics: {list(repositories_in_metrics)}")
            print(f"   Selected repository names: {selected_repo_names}")
            print(f"   GitHub metrics after filtering: {len(github_metrics_filtered)}/{len(github_metrics_raw)}")
            
            # Handle repository name mismatch gracefully
            if github_metrics_raw and not github_metrics_filtered:
                print(f"⚠️ API: Repository name mismatch - showing all data")
                github_metrics_filtered = github_metrics_raw
            
            github_metrics_raw = github_metrics_filtered
        else:
            print(f"📊 API: No repositories selected - showing all GitHub metrics")
        
        # Calculate statistics
        total_metrics = len(github_metrics_raw) + len(jira_metrics_raw) + len(sonar_metrics_raw)
        
        print(f"📊 API: Returning {total_metrics} metrics filtered by {days_filter} days and selected repositories")
        
        return jsonify({
            'success': True,
            'team_id': team_id,
            'days_filter': days_filter,
            'selected_repositories': selected_repo_names,
            'repositories_in_metrics': list(repositories_in_metrics),
            'metrics_summary': {
                'github': len(github_metrics_raw),
                'jira': len(jira_metrics_raw),
                'sonar': len(sonar_metrics_raw),
                'total_metrics': total_metrics
            },
            'data': {
                'github_metrics': github_metrics_raw,
                'jira_metrics': jira_metrics_raw,
                'sonar_metrics': sonar_metrics_raw
            },
            'message': f'Successfully fetched {total_metrics} metrics from PostgreSQL for last {days_filter} days and selected repositories'
        })
        
    except Exception as e:
        print(f"❌ API: Error fetching PostgreSQL data for team {team_id}: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'message': 'Failed to fetch data from PostgreSQL'
        }), 500

@main_bp.route('/test-dropdown')
def test_dropdown():
    """Simple test page for dropdown functionality"""
    return send_from_directory('.', 'test_dropdown_simple.html')

@main_bp.route('/test-team-switching')
def test_team_switching():
    """Test page for team switching functionality"""
    from flask import send_from_directory
    import os
    return send_from_directory(os.getcwd(), 'test_team_switching.html')

@main_bp.route('/test-technology-chart')
def test_technology_chart():
    """Test page for technology chart functionality"""
    from flask import send_from_directory
    import os
    return send_from_directory(os.getcwd(), 'test_technology_chart.html')

@main_bp.route('/test-contributor-views')
def test_contributor_views():
    """Test page for contributor view switching functionality"""
    from flask import send_from_directory
    import os
    return send_from_directory(os.getcwd(), 'test_contributor_views.html')

def process_github_metrics(github_metrics, days):
    """Process GitHub metrics for dashboard display - works with PostgreSQL dictionary format"""
    result = {
        'languages': {},
        'contributors': [],
        'pull_requests': {
            'total': 0,
            'merged': 0,
            'open': 0,
            'closed': 0,
            'authors': {},
            'avg_lines_per_pr': 0
        },
        'pull_request_quality': {
            'review_metrics': {
                'avg_reviewers_per_pr': 0,
                'avg_time_to_first_review_hours': 0,
                'total_reviews': 0,
                'prs_with_reviews': 0
            },
            'comment_metrics': {
                'avg_comments_per_pr': 0,
                'total_review_comments': 0,
                'discussion_depth': {
                    'light': 0,
                    'moderate': 0,
                    'heavy': 0
                }
            },
            'timing_metrics': {
                'avg_merge_time_hours': 0,
                'fastest_merge_hours': 0,
                'slowest_merge_hours': 0
            },
            'rejection_metrics': {
                'rejection_rate': 0,
                'total_rejected': 0
            }
        },
        'commits': {
            'total': 0,
            'developers': {},
            'monthly_distribution': {}
        },
        'repositories': [],
        
        # New quality and complexity metrics
        'code_quality': {
            'complexity_indicators': {
                'large_commits': 0,
                'small_commits': 0,
                'medium_commits': 0
            },
            'commit_patterns': {
                'fix_commits': 0,
                'feature_commits': 0,
                'refactor_commits': 0,
                'docs_commits': 0,
                'test_commits': 0
            },
            'code_churn': {
                'avg_files_per_commit': 0,
                'max_files_in_commit': 0,
                'total_repositories': 0
            },
            'quality_score': 'good'  # poor, fair, good, excellent
        },
        
        'code_frequency': {
            'total_additions_year': 0,
            'total_deletions_year': 0,
            'net_lines_year': 0,
            'avg_weekly_additions': 0,
            'avg_weekly_deletions': 0,
            'activity_trend': 'stable',
            'recent_activity': {
                'total_additions': 0,
                'total_deletions': 0,
                'avg_weekly_activity': 0
            },
            'repositories_analyzed': 0
        },
        
        'file_change_patterns': {
            'frequently_changed_files': [],
            'file_extensions': {},
            'hotspot_analysis': {
                'maintenance_burden': 'low',
                'high_churn_files': 0,
                'total_files': 0,
                'churn_ratio': 0
            },
            'file_change_types': {
                'modifications': 0,
                'additions': 0,
                'deletions': 0,
                'renames': 0
            }
        },
        
        'code_ownership': {
            'contributors_summary': {},
            'ownership_distribution': {
                'primary_owners': {},
                'shared_ownership': {},
                'orphaned_files': []
            },
            'bus_factor': {
                'risk_score': 'low',
                'ownership_concentration': 0,
                'critical_files_count': 0
            },
            'collaboration_patterns': {
                'cross_developer_files': 0,
                'collaborative_developers': [],
                'siloed_developers': []
            }
        }
    }
    
    # Process each metric
    for metric in github_metrics:
        # Handle both dictionary (PostgreSQL) and object (legacy) formats
        if isinstance(metric, dict):
            metric_type = metric.get('metric_type')
            metric_value = metric.get('value', {})
        else:
            # Legacy object format (MockMetric or SQLAlchemy model)
            metric_type = getattr(metric, 'metric_type', None)
            # Parse metric value from JSON string if necessary
            try:
                if hasattr(metric, 'value'):
                    if isinstance(metric.value, str):
                        metric_value = json.loads(metric.value)
                    else:
                        metric_value = metric.value
                else:
                    metric_value = {}
            except (json.JSONDecodeError, AttributeError):
                print(f"⚠️ Warning: Could not parse metric value for {metric_type}, skipping")
                continue
    
        if metric_type == 'languages':
            # Aggregate language data across repositories
            for language, lines in metric_value.items():
                if language != 'repository':  # Skip metadata field
                    result['languages'][language] = result['languages'].get(language, 0) + lines
        
        elif metric_type == 'contributors':
            # Aggregate contributors
            # Handle both list format and dict format with 'contributors' key
            contributors_list = metric_value if isinstance(metric_value, list) else metric_value.get('contributors', [])
            
            for contributor in contributors_list:
                if isinstance(contributor, dict):
                    existing = next((c for c in result['contributors'] if c.get('login') == contributor.get('login')), None)
                    if existing:
                        existing['contributions'] += contributor.get('contributions', 0)
                    else:
                        result['contributors'].append(contributor)
        
        elif metric_type == 'pull_requests':
            # Aggregate basic pull request metrics
            pr_data = metric_value
            result['pull_requests']['total'] += pr_data.get('total_prs', 0)
            result['pull_requests']['merged'] += pr_data.get('merged_prs', 0)
            result['pull_requests']['open'] += pr_data.get('open_prs', 0)
            result['pull_requests']['closed'] += pr_data.get('closed_prs', 0)
            
            # Aggregate PR authors
            pr_authors = pr_data.get('pr_authors', {})
            for author, count in pr_authors.items():
                result['pull_requests']['authors'][author] = result['pull_requests']['authors'].get(author, 0) + count
            
            # Calculate weighted average for lines per PR
            if 'avg_lines_per_pr' in pr_data and pr_data.get('total_prs', 0) > 0:
                current_total = result['pull_requests']['avg_lines_per_pr'] * (result['pull_requests']['total'] - pr_data.get('total_prs', 0))
                new_total = current_total + (pr_data['avg_lines_per_pr'] * pr_data.get('total_prs', 0))
                result['pull_requests']['avg_lines_per_pr'] = new_total / result['pull_requests']['total'] if result['pull_requests']['total'] > 0 else 0
        
        elif metric_type == 'pull_requests_quality':
            # Aggregate PR quality metrics
            pr_quality = metric_value
            
            # Review metrics aggregation
            review_metrics = pr_quality.get('review_metrics', {})
            current_reviews = result['pull_request_quality']['review_metrics']
            
            total_prs_with_reviews = current_reviews['prs_with_reviews'] + review_metrics.get('prs_with_reviews', 0)
            total_reviews = current_reviews['total_reviews'] + review_metrics.get('total_reviews', 0)
            
            if total_prs_with_reviews > 0:
                current_reviews['avg_reviewers_per_pr'] = round(total_reviews / total_prs_with_reviews, 2)
            
            # Weighted average for time to first review
            if review_metrics.get('avg_time_to_first_review_hours', 0) > 0 and review_metrics.get('prs_with_reviews', 0) > 0:
                current_weighted_time = current_reviews['avg_time_to_first_review_hours'] * current_reviews['prs_with_reviews']
                new_weighted_time = review_metrics['avg_time_to_first_review_hours'] * review_metrics['prs_with_reviews']
                current_reviews['avg_time_to_first_review_hours'] = round((current_weighted_time + new_weighted_time) / total_prs_with_reviews, 2)
            
            current_reviews['total_reviews'] = total_reviews
            current_reviews['prs_with_reviews'] = total_prs_with_reviews
            
            # Comment metrics aggregation
            comment_metrics = pr_quality.get('comment_metrics', {})
            current_comments = result['pull_request_quality']['comment_metrics']
            
            current_comments['total_review_comments'] += comment_metrics.get('total_review_comments', 0)
            
            # Weighted average for comments per PR
            total_prs = result['pull_requests']['total']
            if total_prs > 0:
                current_comments['avg_comments_per_pr'] = round(current_comments['total_review_comments'] / total_prs, 2)
            
            # Discussion depth aggregation
            depth = comment_metrics.get('discussion_depth', {})
            current_depth = current_comments['discussion_depth']
            current_depth['light'] += depth.get('light', 0)
            current_depth['moderate'] += depth.get('moderate', 0)
            current_depth['heavy'] += depth.get('heavy', 0)
            
            # Timing metrics aggregation (weighted averages)
            timing_metrics = pr_quality.get('timing_metrics', {})
            current_timing = result['pull_request_quality']['timing_metrics']
            
            merged_prs = result['pull_requests']['merged']
            if timing_metrics.get('avg_merge_time_hours', 0) > 0 and merged_prs > 0:
                # This is a simplified aggregation - in practice you'd want to track individual merge times
                current_timing['avg_merge_time_hours'] = timing_metrics.get('avg_merge_time_hours', 0)
                
                if timing_metrics.get('fastest_merge_hours') is not None:
                    if current_timing['fastest_merge_hours'] == 0:
                        current_timing['fastest_merge_hours'] = timing_metrics['fastest_merge_hours']
                    else:
                        current_timing['fastest_merge_hours'] = min(current_timing['fastest_merge_hours'], timing_metrics['fastest_merge_hours'])
                
                if timing_metrics.get('slowest_merge_hours') is not None:
                    current_timing['slowest_merge_hours'] = max(current_timing['slowest_merge_hours'], timing_metrics['slowest_merge_hours'])
            
            # Rejection metrics aggregation
            rejection_metrics = pr_quality.get('rejection_metrics', {})
            current_rejection = result['pull_request_quality']['rejection_metrics']
            
            current_rejection['total_rejected'] += rejection_metrics.get('total_rejected', 0)
            
            total_prs = result['pull_requests']['total']
            if total_prs > 0:
                current_rejection['rejection_rate'] = round((current_rejection['total_rejected'] / total_prs) * 100, 2)
        
        elif metric_type in ['commits', 'commits_summary']:
            # Aggregate commit metrics
            commit_data = metric_value
            result['commits']['total'] += commit_data.get('total_commits', 0)
            
            # Aggregate developers (handle both 'developers' and 'developer_commits' keys)
            developers = commit_data.get('developers', commit_data.get('developer_commits', {}))
            for dev, count in developers.items():
                result['commits']['developers'][dev] = result['commits']['developers'].get(dev, 0) + count
            
            # Aggregate monthly distribution (handle both 'monthly_distribution' and 'commits_by_month' keys)
            monthly = commit_data.get('monthly_distribution', commit_data.get('commits_by_month', {}))
            for month, count in monthly.items():
                result['commits']['monthly_distribution'][month] = result['commits']['monthly_distribution'].get(month, 0) + count
        
        elif metric_type == 'code_quality':
            # Aggregate code quality metrics
            quality_data = metric_value
            current_quality = result['code_quality']
            
            # Aggregate complexity indicators
            complexity = quality_data.get('complexity_indicators', {})
            current_quality['complexity_indicators']['large_commits'] += complexity.get('large_commits', 0)
            current_quality['complexity_indicators']['small_commits'] += complexity.get('small_commits', 0)
            current_quality['complexity_indicators']['medium_commits'] += complexity.get('medium_commits', 0)
            
            # Aggregate commit patterns
            patterns = quality_data.get('commit_patterns', {})
            for pattern_type, count in patterns.items():
                current_quality['commit_patterns'][pattern_type] = current_quality['commit_patterns'].get(pattern_type, 0) + count
            
            # Aggregate code churn
            churn = quality_data.get('code_churn', {})
            current_quality['code_churn']['total_repositories'] += 1
            if churn.get('avg_files_per_commit', 0) > 0:
                # Weighted average across repositories
                total_repos = current_quality['code_churn']['total_repositories']
                current_avg = current_quality['code_churn']['avg_files_per_commit']
                new_avg = churn.get('avg_files_per_commit', 0)
                current_quality['code_churn']['avg_files_per_commit'] = ((current_avg * (total_repos - 1)) + new_avg) / total_repos
            
            current_quality['code_churn']['max_files_in_commit'] = max(
                current_quality['code_churn']['max_files_in_commit'],
                churn.get('max_files_in_commit', 0)
            )
            
            # Calculate quality score
            total_commits = sum(current_quality['complexity_indicators'].values())
            if total_commits > 0:
                large_ratio = current_quality['complexity_indicators']['large_commits'] / total_commits
                fix_ratio = current_quality['commit_patterns']['fix_commits'] / total_commits
                
                if large_ratio > 0.3 or fix_ratio > 0.4:
                    current_quality['quality_score'] = 'poor'
                elif large_ratio > 0.2 or fix_ratio > 0.25:
                    current_quality['quality_score'] = 'fair'
                elif large_ratio < 0.1 and fix_ratio < 0.15:
                    current_quality['quality_score'] = 'excellent'
                else:
                    current_quality['quality_score'] = 'good'
        
        elif metric_type == 'code_frequency':
            # Aggregate code frequency metrics
            frequency_data = metric_value
            current_frequency = result['code_frequency']
            
            current_frequency['total_additions_year'] += frequency_data.get('total_additions_year', 0)
            current_frequency['total_deletions_year'] += frequency_data.get('total_deletions_year', 0)
            current_frequency['net_lines_year'] += frequency_data.get('net_lines_year', 0)
            current_frequency['repositories_analyzed'] += 1
            
            # Calculate weighted averages
            repos_count = current_frequency['repositories_analyzed']
            if repos_count > 0:
                current_avg_add = current_frequency['avg_weekly_additions']
                current_avg_del = current_frequency['avg_weekly_deletions']
                new_avg_add = frequency_data.get('avg_weekly_additions', 0)
                new_avg_del = frequency_data.get('avg_weekly_deletions', 0)
                
                current_frequency['avg_weekly_additions'] = ((current_avg_add * (repos_count - 1)) + new_avg_add) / repos_count
                current_frequency['avg_weekly_deletions'] = ((current_avg_del * (repos_count - 1)) + new_avg_del) / repos_count
            
            # Determine activity trend
            recent_activity = frequency_data.get('recent_activity', {})
            if recent_activity:
                current_frequency['recent_activity']['total_additions'] += recent_activity.get('total_additions', 0)
                current_frequency['recent_activity']['total_deletions'] += recent_activity.get('total_deletions', 0)
                current_frequency['recent_activity']['avg_weekly_activity'] += recent_activity.get('avg_weekly_activity', 0)
        
        elif metric_type == 'file_change_patterns':
            # Aggregate file change pattern metrics
            patterns_data = metric_value
            current_patterns = result['file_change_patterns']
            
            # Aggregate frequently changed files
            freq_files = patterns_data.get('frequently_changed_files', [])
            existing_files = {f['file']: f for f in current_patterns['frequently_changed_files']}
            
            for file_data in freq_files:
                file_name = file_data.get('file')
                if file_name in existing_files:
                    existing_files[file_name]['changes'] += file_data.get('changes', 0)
                else:
                    current_patterns['frequently_changed_files'].append(file_data)
            
            # Aggregate file extensions
            extensions = patterns_data.get('file_extensions', {})
            for ext, count in extensions.items():
                current_patterns['file_extensions'][ext] = current_patterns['file_extensions'].get(ext, 0) + count
            
            # Aggregate hotspot analysis
            hotspot = patterns_data.get('hotspot_analysis', {})
            current_hotspot = current_patterns['hotspot_analysis']
            current_hotspot['high_churn_files'] += hotspot.get('high_churn_files', 0)
            current_hotspot['total_files'] += hotspot.get('total_files', 0)
            
            # Calculate churn ratio
            if current_hotspot['total_files'] > 0:
                current_hotspot['churn_ratio'] = current_hotspot['high_churn_files'] / current_hotspot['total_files']
                
                if current_hotspot['churn_ratio'] > 0.3:
                    current_hotspot['maintenance_burden'] = 'high'
                elif current_hotspot['churn_ratio'] > 0.15:
                    current_hotspot['maintenance_burden'] = 'medium'
                else:
                    current_hotspot['maintenance_burden'] = 'low'
            
            # Aggregate file change types
            change_types = patterns_data.get('file_change_types', {})
            for change_type, count in change_types.items():
                current_patterns['file_change_types'][change_type] = current_patterns['file_change_types'].get(change_type, 0) + count
        
        elif metric_type == 'code_ownership':
            # Aggregate code ownership metrics
            ownership_data = metric_value
            current_ownership = result['code_ownership']
            
            # Aggregate contributors summary
            contributors = ownership_data.get('contributors_summary', {})
            for contributor, files in contributors.items():
                current_ownership['contributors_summary'][contributor] = current_ownership['contributors_summary'].get(contributor, 0) + files
            
            # Aggregate ownership distribution
            ownership_dist = ownership_data.get('ownership_distribution', {})
            primary_owners = ownership_dist.get('primary_owners', {})
            for file_path, owner in primary_owners.items():
                current_ownership['ownership_distribution']['primary_owners'][file_path] = owner
            
            shared_ownership = ownership_dist.get('shared_ownership', {})
            for file_path, owners in shared_ownership.items():
                if file_path in current_ownership['ownership_distribution']['shared_ownership']:
                    current_ownership['ownership_distribution']['shared_ownership'][file_path].extend(owners)
                else:
                    current_ownership['ownership_distribution']['shared_ownership'][file_path] = owners
            
            orphaned_files = ownership_dist.get('orphaned_files', [])
            current_ownership['ownership_distribution']['orphaned_files'].extend(orphaned_files)
            
            # Aggregate bus factor analysis
            bus_factor = ownership_data.get('bus_factor', {})
            current_bus = current_ownership['bus_factor']
            current_bus['critical_files_count'] += bus_factor.get('critical_files_count', 0)
            
            # Calculate ownership concentration
            total_contributors = len(current_ownership['contributors_summary'])
            if total_contributors > 0:
                # Simple concentration metric: files per contributor
                total_files = sum(current_ownership['contributors_summary'].values())
                current_bus['ownership_concentration'] = total_files / total_contributors
                
                # Risk assessment
                if total_contributors <= 2:
                    current_bus['risk_score'] = 'high'
                elif total_contributors <= 4:
                    current_bus['risk_score'] = 'medium'
                else:
                    current_bus['risk_score'] = 'low'
            
            # Aggregate collaboration patterns
            collab = ownership_data.get('collaboration_patterns', {})
            current_collab = current_ownership['collaboration_patterns']
            current_collab['cross_developer_files'] += collab.get('cross_developer_files', 0)
            
            # Merge collaborative and siloed developers lists
            current_collab['collaborative_developers'].extend(collab.get('collaborative_developers', []))
            current_collab['siloed_developers'].extend(collab.get('siloed_developers', []))
            
            # Remove duplicates
            current_collab['collaborative_developers'] = list(set(current_collab['collaborative_developers']))
            current_collab['siloed_developers'] = list(set(current_collab['siloed_developers']))
    
    # Final calculations and cleanup
    
    # Sort frequently changed files by change count
    result['file_change_patterns']['frequently_changed_files'].sort(
        key=lambda x: x.get('changes', 0), reverse=True
    )
    # Keep only top 10
    result['file_change_patterns']['frequently_changed_files'] = result['file_change_patterns']['frequently_changed_files'][:10]
    
    # Calculate overall activity trend for code frequency
    if result['code_frequency']['repositories_analyzed'] > 0:
        avg_recent = result['code_frequency']['recent_activity']['avg_weekly_activity'] / result['code_frequency']['repositories_analyzed']
        avg_overall = (result['code_frequency']['avg_weekly_additions'] + result['code_frequency']['avg_weekly_deletions']) / 2
        
        if avg_recent > avg_overall * 1.2:
            result['code_frequency']['activity_trend'] = 'increasing'
        elif avg_recent < avg_overall * 0.8:
            result['code_frequency']['activity_trend'] = 'decreasing'
        else:
            result['code_frequency']['activity_trend'] = 'stable'
    
    # Sort contributors by contributions
    result['contributors'].sort(key=lambda x: x.get('contributions', 0), reverse=True)
    
    return result