import json
import requests
from datetime import datetime, timedelta
from flask import render_template, request, redirect, url_for, flash, session, jsonify, send_file
from database_new import db
from flask import Blueprint, current_app as app
from services.centralized_data_service import centralized_data_service
import logging
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
import base64
import jwt  # PyJWT library, ensure it's installed
import os
from sqlalchemy import text

logger = logging.getLogger(__name__)

# Create a blueprint for routes
main_bp = Blueprint("main", __name__)

# Import models and services - moved after blueprint creation to avoid circular imports

from models_new import JiraBugClassification, JiraIssuesByType, JiraOpenClosedTrend, JiraSprintCompletionRate, JiraBurndown, JiraVelocity, JiraSprintProgress, JiraDeveloperDetails, JiraCustomerSupportIssues, JiraReleaseDetails, JiraIssueCycleTime

from services.github_service import GitHubService
from services.jira_service import JiraService
from services.sonar_service import SonarService
from services.ai_service import AIService
from services.postgresql_metrics_service import postgresql_metrics_service
from services.batch_scheduler import batch_scheduler

# Import all models from github_model
from github_model import (
    Team,
    TeamMember,
    Configuration,
    Repository,
    GitHubCommit,
    GitHubPullRequest,
    GitHubPullRequestReview,
    GitHubLanguage,
    GitHubTeamMemberActivity,
    Metric,
    DataRefresh,
    BatchJobAudit,
    BatchJobConfig,
    db,
    User  # Ensure this import is present
)


def process_pr_quality_metrics(github_metrics):
    """Process GitHub metrics to extract PR Quality metrics"""
    pr_quality_data = {
        "avg_time_to_review_hours": 0,
        "avg_reviewers_per_pr": 0,
        "small_prs": 0,
        "medium_prs": 0,
        "large_prs": 0,
        "prs_with_reviews": 0,
        "prs_without_reviews": 0,
    }

    try:
        total_review_times = []
        total_reviewers = []
        pr_sizes = []
        review_counts = []

        for metric in github_metrics:
            # Handle both dict and object formats
            if isinstance(metric, dict):
                metric_data = metric.get("value", {})
                metric_type = metric.get("metric_type", "")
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

            if metric_type == "pull_requests_quality":
                # Extract PR quality data
                avg_review_time = metric_data.get("avg_time_to_review_hours", 0)
                avg_reviewers = metric_data.get("avg_reviewers_per_pr", 0)
                size_distribution = metric_data.get("pr_size_distribution", {})
                review_distribution = metric_data.get("review_distribution", {})

                if avg_review_time > 0:
                    total_review_times.append(avg_review_time)
                if avg_reviewers > 0:
                    total_reviewers.append(avg_reviewers)

                # Aggregate size distribution
                pr_quality_data["small_prs"] += size_distribution.get("small", 0)
                pr_quality_data["medium_prs"] += size_distribution.get("medium", 0)
                pr_quality_data["large_prs"] += size_distribution.get("large", 0)

                # Aggregate review distribution
                pr_quality_data["prs_with_reviews"] += review_distribution.get(
                    "with_reviews", 0
                )
                pr_quality_data["prs_without_reviews"] += review_distribution.get(
                    "without_reviews", 0
                )

        # Calculate averages
        if total_review_times:
            pr_quality_data["avg_time_to_review_hours"] = sum(total_review_times) / len(
                total_review_times
            )
        if total_reviewers:
            pr_quality_data["avg_reviewers_per_pr"] = sum(total_reviewers) / len(
                total_reviewers
            )

    except Exception as e:
        print(f"Error processing PR quality metrics: {e}")

    return pr_quality_data


def process_code_quality_metrics(github_metrics):
    """Process GitHub metrics to extract Code Quality metrics"""
    code_quality_data = {
        "total_lines_added": 0,
        "total_lines_deleted": 0,
        "total_files_tracked": 0,
        "large_files_count": 0,
        "active_contributors_count": 0,
        "most_changed_files": [],
        "code_frequency_data": [],
        "file_change_data": [],
    }

    try:
        contributors_set = set()
        file_changes = {}
        code_frequency = {}
        file_changes_by_date = {}

        for metric in github_metrics:
            # Handle both dict and object formats
            if isinstance(metric, dict):
                metric_data = metric.get("value", {})
                metric_type = metric.get("metric_type", "")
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

            if metric_type == "code_quality":
                # Extract code quality data
                code_quality_data["total_lines_added"] += metric_data.get(
                    "total_lines_added", 0
                )
                code_quality_data["total_lines_deleted"] += metric_data.get(
                    "total_lines_deleted", 0
                )
                code_quality_data["total_files_tracked"] += metric_data.get(
                    "total_files_tracked", 0
                )
                code_quality_data["large_files_count"] += metric_data.get(
                    "large_files_count", 0
                )

                # Most changed files
                most_changed = metric_data.get("most_changed_files", [])
                for file_data in most_changed:
                    file_name = file_data.get("file", "")
                    changes = file_data.get("changes", 0)
                    if file_name in file_changes:
                        file_changes[file_name] += changes
                    else:
                        file_changes[file_name] = changes

                # Contributors
                contributors = metric_data.get("active_contributors", [])
                contributors_set.update(contributors)

                # Code frequency data
                frequency_data = metric_data.get("code_frequency", {})
                for date, changes in frequency_data.items():
                    if date in code_frequency:
                        code_frequency[date] += changes
                    else:
                        code_frequency[date] = changes

                # File change data
                file_changes_data = metric_data.get("file_changes", {})
                for date, files in file_changes_data.items():
                    if date in file_changes_by_date:
                        file_changes_by_date[date].update(files)
                    else:
                        file_changes_by_date[date] = set(files)

        # Process most changed files
        sorted_files = sorted(file_changes.items(), key=lambda x: x[1], reverse=True)[
            :10
        ]
        code_quality_data["most_changed_files"] = [
            {"file": file_name, "changes": changes}
            for file_name, changes in sorted_files
        ]

        # Process code frequency data
        code_quality_data["code_frequency_data"] = [
            {"date": date, "changes": changes}
            for date, changes in sorted(code_frequency.items())
        ]

        # Process file change data
        code_quality_data["file_change_data"] = [
            {"date": date, "files": len(files)}
            for date, files in sorted(file_changes_by_date.items())
        ]

        code_quality_data["active_contributors_count"] = len(contributors_set)

    except Exception as e:
        print(f"Error processing code quality metrics: {e}")

    return code_quality_data


def process_github_metrics_for_dashboard(github_metrics):
    """Process GitHub metrics data for dashboard tiles"""
    dashboard_data = {
        "total_lines_of_code": 0,
        "lines_by_technology": {},
        "active_contributors": 0,
        "contributor_names": [],
        "total_pull_requests": 0,
        "avg_lines_per_pr": 0,
        "approved_prs": 0,
        "rejected_prs": 0,
        "total_commits": 0,
        "top_committers": {},
        "repositories_analyzed": 0,
        "repositories_with_code": 0,  # New field for repos with language data
    }

    try:
        print("DEBUG: Starting dashboard data processing")
        print(f"DEBUG: Processing {len(github_metrics)} GitHub metrics")
        
        # Count unique repositories analyzed
        analyzed_repos = set()
        repos_with_code = set()  # New set for repos with language data
        
        for metric in github_metrics:
            # Handle both dict and object formats
            if isinstance(metric, dict):
                metric_data = metric.get("value", {})
                metric_type = metric.get("metric_type", "")
                metric_name = metric.get("metric_name", "")
                metadata = metric.get("metadata", {})
            else:
                metric_data = metric.value if isinstance(metric.value, dict) else json.loads(metric.value) if isinstance(metric.value, str) else {}
                metric_type = metric.metric_type
                metric_name = metric.metric_name
                metadata = metric.metric_metadata if hasattr(metric, 'metric_metadata') else {}

            # Extract repository name from metadata
            repo_name = metadata.get("repository", metric_name.split("_")[0])
            analyzed_repos.add(repo_name)

            print(f"DEBUG: Processing metric type: {metric_type}, name: {metric_name}, repo: {repo_name}")

            # Process language data
            if metric_type == "languages":
                has_language_data = False
                for lang, bytes_count in metric_data.items():
                    if isinstance(bytes_count, (int, float)):
                        has_language_data = True
                        # Convert bytes to lines (rough approximation)
                        lines = int(bytes_count / 50)  # Assuming average line is 50 bytes
                        dashboard_data["total_lines_of_code"] += lines
                        if lang in dashboard_data["lines_by_technology"]:
                            dashboard_data["lines_by_technology"][lang] += lines
                        else:
                            dashboard_data["lines_by_technology"][lang] = lines
                
                if has_language_data:
                    repos_with_code.add(repo_name)

            # Process commit data
            if metric_type == "commits":
                # Get total commits
                total_commits = metric_data.get("total_commits", 0)
                dashboard_data["total_commits"] += total_commits
                print(f"DEBUG: Found {total_commits} commits in metric. Running total: {dashboard_data['total_commits']}")

                # Process developer commits
                developer_commits = metric_data.get("developer_commits", {})
                for dev, count in developer_commits.items():
                    if dev in dashboard_data["top_committers"]:
                        dashboard_data["top_committers"][dev] += count
                    else:
                        dashboard_data["top_committers"][dev] = count
                    print(f"DEBUG: Developer {dev} has {count} commits")

            # Process contributor data
            elif metric_type == "contributors":
                contributors = metric_data.get("contributors", [])
                for contributor in contributors:
                    if contributor not in dashboard_data["contributor_names"]:
                        dashboard_data["contributor_names"].append(contributor)

            # Process pull request data
            elif metric_type == "pull_requests":
                dashboard_data["total_pull_requests"] += metric_data.get("total_prs", 0)
                dashboard_data["approved_prs"] += metric_data.get("approved_prs", 0)
                dashboard_data["rejected_prs"] += metric_data.get("rejected_prs", 0)

                # Calculate average lines per PR
                total_lines = metric_data.get("total_lines_changed", 0)
                pr_count = metric_data.get("total_prs", 0)
                if pr_count > 0:
                    dashboard_data["avg_lines_per_pr"] = total_lines // pr_count

        # Update repositories counts
        dashboard_data["repositories_analyzed"] = len(analyzed_repos)
        dashboard_data["repositories_with_code"] = len(repos_with_code)
        print(f"DEBUG: Repositories analyzed: {dashboard_data['repositories_analyzed']}")
        print(f"DEBUG: Repositories with code: {dashboard_data['repositories_with_code']}")

        # Calculate final metrics
        dashboard_data["active_contributors"] = len(dashboard_data["contributor_names"])

        # Sort top committers
        dashboard_data["top_committers"] = dict(
            sorted(
                dashboard_data["top_committers"].items(),
                key=lambda x: x[1],
                reverse=True
            )[:10]
        )

        # Sort technologies by lines of code
        dashboard_data["lines_by_technology"] = dict(
            sorted(
                dashboard_data["lines_by_technology"].items(),
                key=lambda x: x[1],
                reverse=True
            )
        )

        print(f"DEBUG: Final dashboard data: {dashboard_data}")

    except Exception as e:
        print(f"Error processing GitHub metrics: {e}")
        import traceback
        traceback.print_exc()

    return dashboard_data


'''@main_bp.route("/")
def index():
    # Check if user has selected a team
    selected_team_id = session.get('selected_team_id')
    if not selected_team_id:
        # If no team is selected, redirect to teams page
        flash("Please select a team to continue", "info")
        return redirect(url_for('main.teams'))
    
    # Get the selected team
    selected_team = Team.query.get(selected_team_id)
    if not selected_team:
        # If selected team doesn't exist anymore, clear session and redirect
        session.pop('selected_team_id', None)
        flash("Selected team no longer exists. Please select another team.", "warning")
        return redirect(url_for('main.teams'))
    
    # Get all teams for the dropdown
    teams = Team.query.all()
    
    # Check if team has configurations
    team_configs = Configuration.query.filter_by(team_id=selected_team_id).all()
    if not team_configs:
        # If no configurations exist, redirect to configurations page
        flash("Please configure your team's tools to start collecting metrics", "info")
        return redirect(url_for('main.teams'))
    
    return render_template('index.html', teams=teams, selected_team=selected_team)
'''

@main_bp.route('/')
def index():
    return login()


CLIENT_ID = os.environ.get('CLIENT_ID', '')
CLIENT_SECRET = os.environ.get('CLIENT_SECRET', '')
TOKEN_ENDPOINT = os.environ.get('TOKEN_ENDPOINT', '')
REDIRECT_URL = os.environ.get('REDIRECT_URL', 'http://localhost:5000/callback')
@main_bp.route('/login', methods=['GET'])

def login():
    auth_url = f"https://prepiam.ice.ibmcloud.com/oidc/endpoint/default/authorize"
    params = {
        "response_type": "code",  # Use Authorization Code Flow
        "client_id": CLIENT_ID,
        "scope": "openid profile email",  # Request email scope
        "redirect_uri": REDIRECT_URL,
    }
    return '<html><body><script>window.location.href = "{0}?{1}";</script></body></html>'.format(
        auth_url, "&".join([f"{k}={v}" for k, v in params.items()])
    )


def extract_user_info_from_token_response(token_response):
    # This function assumes the token response contains an 'id_token' (OIDC standard)
    # and that the id_token is a JWT containing 'email' and 'name' claims.
    try:
        token_json = token_response.json()
        id_token = token_json.get('id_token')
        if not id_token:
            return None
        # Decode JWT without verification (for demo; in prod, verify signature!)
        decoded = jwt.decode(id_token, options={"verify_signature": False, "verify_aud": False})
        print("SSO userinfo (decoded JWT):", decoded)  # <-- Debug print added
        email = decoded.get('email')
        name = decoded.get('name', '')
        return {"email": email, "name": name}
    except Exception as e:
        print(f"Error extracting user info from token: {e}")
        return None


@main_bp.route("/callback", methods=["GET", "POST"])
def callback():
    print("Callback called. Method:", request.method)
    print("Request args:", request.args)
    print("Request form:", request.form)
    code = request.args.get("code")
    if not code:
        print("No code found in callback request.")
        return "Could not extract authorization code from SSO response", 400
    # Exchange code for tokens
    token_response = requests.post(
        TOKEN_ENDPOINT,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URL,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        },
    )
    user_info = extract_user_info_from_token_response(token_response)
    if not user_info or not user_info.get("email"):
        return "Could not extract user info from SSO response", 400
    email = user_info["email"]
    name = user_info.get("name", "")
    # Entitlement check
    if not is_user_allowed(email):
        return "Access Denied", 403
    user = User.query.filter_by(email=email).first()
    if not user:
        user = User(email=email, name=name)
        db.session.add(user)
    user.last_login = datetime.utcnow()
    db.session.commit()
    # --- Store user email in session for later use ---
    session['user_email'] = email
    # --- End session logic ---
    teams = Team.query.all()
    selected_team_id = session.get("selected_team_id")
    selected_team = None
    if selected_team_id:
        selected_team = Team.query.get(selected_team_id)
    return render_template("index.html", teams=teams, selected_team=selected_team)


@main_bp.route("/protected", methods=["GET"])
def protected():
    """
    Protected resource example
    ---
    responses:
      200:
        description: Success
        schema:
          type: object
          properties:
            message:
              type: string
    """
    # ... existing code ...
    return jsonify({"message": "Protected resource"})


if __name__ == "__main__":
    app.run(debug=True)


@main_bp.route("/select_team/<int:team_id>")
def select_team(team_id):
    team = Team.query.get_or_404(team_id)
    session["selected_team_id"] = team_id
    flash(f'Team "{team.name}" selected successfully!', "success")
    return redirect(url_for("main.index"))


@main_bp.route("/teams")
def teams():
    teams = Team.query.all()

    # Get configurations for the selected team if available
    configs = {}
    selected_team_id = session.get("selected_team_id")
    if selected_team_id:
        team_configs = Configuration.query.filter_by(team_id=selected_team_id).all()
        configs = {config.tool_name: config for config in team_configs}

    return render_template("teams.html", teams=teams, configs=configs)


@main_bp.route("/teams/new")
def new_team():
    return render_template("team_form.html")


@main_bp.route("/teams/create", methods=["POST"])
def create_team():
    name = request.form.get("name")
    if not name:
        flash("Team name is required!", "error")
        return redirect(url_for("main.new_team"))

    # Check if team already exists
    existing_team = Team.query.filter_by(name=name).first()
    if existing_team:
        flash("Team with this name already exists!", "error")
        return redirect(url_for("main.new_team"))

    # --- NEW LOGIC: Get current user from SSO/session ---
    # Try to get user email from session (if you store it there after login)
    user_email = None
    if 'user_email' in session:
        user_email = session['user_email']
    else:
        # Fallback: try to get from request context (if available)
        user_email = request.form.get('user_email')
    if not user_email:
        flash("Could not determine current user. Please log in again.", "error")
        return redirect(url_for("main.new_team"))
    user = User.query.filter_by(email=user_email).first()
    if not user:
        flash("User not found. Please log in again.", "error")
        return redirect(url_for("main.new_team"))
    # --- END NEW LOGIC ---

    team = Team(name=name, user_id=user.id)
    db.session.add(team)
    db.session.commit()

    # Automatically select the newly created team
    session["selected_team_id"] = team.id
    flash(f'Team "{team.name}" created successfully! Please configure your tools.', "success")
    
    # Redirect to teams page with configuration tab active
    return redirect(url_for("main.teams", _anchor="configurations"))


@main_bp.route("/teams/<int:team_id>/edit")
def edit_team(team_id):
    team = Team.query.get_or_404(team_id)
    return render_template("team_form.html", team=team)


@main_bp.route("/teams/<int:team_id>/update", methods=["POST"])
def update_team(team_id):
    team = Team.query.get_or_404(team_id)
    name = request.form.get("name")

    if not name:
        flash("Team name is required!", "error")
        return redirect(url_for("main.edit_team", team_id=team_id))

    # Check if another team has this name
    existing_team = Team.query.filter(Team.name == name, Team.id != team_id).first()
    if existing_team:
        flash("Team with this name already exists!", "error")
        return redirect(url_for("main.edit_team", team_id=team_id))

    team.name = name
    team.updated_at = datetime.utcnow()
    db.session.commit()

    flash("Team updated successfully!", "success")
    return redirect(url_for("main.teams"))


@main_bp.route("/teams/<int:team_id>/delete", methods=["POST"])
def delete_team(team_id):
    team = Team.query.get_or_404(team_id)

    # Clear session if deleting selected team
    if session.get("selected_team_id") == team_id:
        session.pop("selected_team_id", None)

    db.session.delete(team)
    db.session.commit()

    flash("Team deleted successfully!", "success")
    return redirect(url_for("main.teams"))


@main_bp.route("/teams/<int:team_id>/members")
def team_members(team_id):
    team = Team.query.get_or_404(team_id)
    return render_template("team_form.html", team=team, show_members=True)


@main_bp.route("/teams/<int:team_id>/members/add", methods=["POST"])
def add_team_member(team_id):
    team = Team.query.get_or_404(team_id)

    name = request.form.get("name")
    technology = request.form.get("technology")
    band = request.form.get("band")
    cost_per_hour = request.form.get("cost_per_hour", type=float)

    if not all([name, technology, band, cost_per_hour is not None]):
        flash("All fields are required!", "error")
        return redirect(url_for("main.team_members", team_id=team_id))

    member = TeamMember(
        team_id=team_id,
        name=name,
        technology=technology,
        band=band,
        cost_per_hour=cost_per_hour,
    )

    db.session.add(member)
    db.session.commit()

    flash("Team member added successfully!", "success")
    return redirect(url_for("main.team_members", team_id=team_id))


@main_bp.route("/teams/<int:team_id>/members/<int:member_id>/delete", methods=["POST"])
def delete_team_member(team_id, member_id):
    member = TeamMember.query.filter_by(id=member_id, team_id=team_id).first_or_404()
    db.session.delete(member)
    db.session.commit()

    flash("Team member removed successfully!", "success")
    return redirect(url_for("main.team_members", team_id=team_id))


# Removed duplicate configurations route - use /teams with tabs instead


@main_bp.route("/configurations/save", methods=["POST"])
def save_configurations():
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:
        flash("Please select a team first!", "warning")
        return redirect(url_for("main.index"))

    # Verify team exists
    team = Team.query.get(selected_team_id)
    if not team:
        # Clear invalid team selection
        session.pop("selected_team_id", None)
        flash("Selected team no longer exists! Please select a valid team.", "error")
        return redirect(url_for("main.teams"))

    tools = ["github", "jira", "sonar"]
    saved_count = 0

    for tool in tools:
        url = request.form.get(f"{tool}_url", "").strip()
        token = request.form.get(f"{tool}_token", "").strip()
        username = (
            request.form.get(f"{tool}_username", "").strip() if tool == "jira" else None
        )
        project_key = (
            request.form.get(f"{tool}_project_key", "").strip()
            if tool == "sonar"
            else None
        )
        # Check if configuration exists
        config = Configuration.query.filter_by(
            team_id=selected_team_id, tool_name=tool
        ).first()

        # --- JIRA DATA CLEANUP LOGIC ---
        if tool == "jira":
            # If updating (config exists and url is changing) or deleting (url is empty), remove all Jira data for this team
            should_delete_jira_data = False
            if config and url:
                # Update: if any of the main fields changed, treat as a new config
                if (
                    config.url != url or
                    config.username != username or
                    config.api_token != token
                ):
                    should_delete_jira_data = True
            elif config and not url:
                # Deleting config
                should_delete_jira_data = True
            if should_delete_jira_data:
                # Delete all Jira-related data for this team
                JiraBugClassification.query.filter_by(team_id=selected_team_id).delete()
                JiraIssuesByType.query.filter_by(team_id=selected_team_id).delete()
                JiraOpenClosedTrend.query.filter_by(team_id=selected_team_id).delete()
                JiraDeveloperDetails.query.filter_by(team_id=selected_team_id).delete()
                JiraSprintCompletionRate.query.filter_by(team_id=selected_team_id).delete()
                JiraBurndown.query.filter_by(team_id=selected_team_id).delete()
                JiraVelocity.query.filter_by(team_id=selected_team_id).delete()
                JiraSprintProgress.query.filter_by(team_id=selected_team_id).delete()
                JiraCustomerSupportIssues.query.filter_by(team_id=selected_team_id).delete()
                JiraReleaseDetails.query.filter_by(team_id=selected_team_id).delete()
                JiraIssueCycleTime.query.filter_by(team_id=selected_team_id).delete()
                print(f"Deleted all Jira data for team {selected_team_id}")
        # --- END JIRA DATA CLEANUP LOGIC ---

        if url:  # Save if URL is provided
            if config:
                config.url = url
                if tool == "jira":
                    config.username = username
                if tool == "sonar":
                    config.project_key = project_key
                config.api_token = token
                config.updated_at = datetime.utcnow()
                print(
                    f"Updated {tool} configuration for team {selected_team_id}: {url}"
                )
            else:
                config = Configuration(
                    team_id=selected_team_id,
                    tool_name=tool,
                    url=url,
                    api_token=token,
                    username=username if tool == "jira" else None,
                    project_key=project_key if tool == "sonar" else None,
                )
                db.session.add(config)
                print(
                    f"Created new {tool} configuration for team {selected_team_id}: {url}"
                )
            saved_count += 1
        else:
            # Remove configuration if URL is empty
            if config:
                db.session.delete(config)
                print(f"Removed {tool} configuration for team {selected_team_id}")

    try:
        db.session.commit()
        print(
            f"Successfully committed {saved_count} configurations for team {selected_team_id}"
        )

        if saved_count > 0:
            flash(f"Successfully saved {saved_count} tool configuration(s)!", "success")
        else:
            flash("All tool configurations cleared.", "info")
    except Exception as e:
        print(f"Error saving configurations: {e}")
        db.session.rollback()
        flash("Error saving configurations. Please try again.", "error")

    return redirect(url_for("main.teams"))


@main_bp.route("/repositories")
def repositories():
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:

        flash('Please select a team first!', 'warning')
        return redirect(url_for('main.index'))

    team = Team.query.get_or_404(selected_team_id)
    disable_metrics_dashboard = should_disable_metrics_dashboard(team)
    repos = Repository.query.filter_by(team_id=selected_team_id).all()
    return render_template('repositories.html', team=team, repositories=repos, disable_metrics_dashboard=disable_metrics_dashboard)


@main_bp.route("/repositories/scan", methods=["POST"])
def scan_repositories():
    """Scan GitHub repositories for the selected team."""
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:
        return jsonify({
            "success": False,
            "error": "No team selected. Please select a team first."
        }), 400

    # Get GitHub configuration
    github_config = Configuration.query.filter_by(
        team_id=selected_team_id, tool_name="github"
    ).first()
    
    if not github_config:
        return jsonify({
            "success": False,
            "error": "GitHub configuration not found. Please configure GitHub settings first."
        }), 400

    # Validate GitHub configuration
    if not github_config.url or not github_config.url.strip():
        return jsonify({
            "success": False,
            "error": "GitHub URL is not configured. Please provide a valid GitHub URL."
        }), 400

    if not github_config.api_token or not github_config.api_token.strip():
        return jsonify({
            "success": False,
            "error": "GitHub API token is not configured. Please provide a valid API token."
        }), 400

    try:
        # Initialize GitHub service
        github_service = GitHubService(github_config.url.strip(), github_config.api_token.strip())
        
        # Fetch repositories from GitHub
        print(f"🔍 Scanning repositories using URL: {github_config.url}")
        github_repos = github_service.get_repositories()
        
        if not github_repos:
            return jsonify({
                "success": False,
                "error": "No repositories found. Please check your GitHub URL and permissions."
            }), 404

        # Get all existing repositories for this team
        existing_repos = Repository.query.filter_by(team_id=selected_team_id).all()
        existing_repo_map = {repo.name: repo for repo in existing_repos}

        # Track changes
        added_repos = []
        updated_repos = []
        inactive_repos = []
        github_repo_names = set()

        # Process GitHub repositories
        for repo in github_repos:
            repo_name = repo["name"]
            github_repo_names.add(repo_name)

            if repo_name in existing_repo_map:
                # Update URL only, preserve selection status
                existing_repo = existing_repo_map[repo_name]
                if existing_repo.url != repo["url"]:
                    existing_repo.url = repo["url"]
                    updated_repos.append(repo_name)
            else:
                # Add new repository as unselected by default
                new_repo = Repository(
                    team_id=selected_team_id,
                    name=repo_name,
                    url=repo["url"],
                    selected=False  # New repos are unselected by default
                )
                db.session.add(new_repo)
                added_repos.append(repo_name)

        # Handle repositories that no longer exist in GitHub
        for repo_name, repo in existing_repo_map.items():
            if repo_name not in github_repo_names:
                # Check if repository has any GitHub data
                has_data = any([
                    GitHubPullRequest.query.filter_by(repo_id=repo.id).first() is not None,
                    GitHubCommit.query.filter_by(repo_id=repo.id).first() is not None,
                    GitHubLanguage.query.filter_by(repo_id=repo.id).first() is not None,
                    GitHubTeamMemberActivity.query.filter_by(repo_id=repo.id).first() is not None
                ])

                if has_data:
                    # If has data, just mark as unselected but keep it
                    repo.selected = False
                    inactive_repos.append(f"{repo_name} (preserved)")
                else:
                    # If no data, delete it
                    db.session.delete(repo)
                    inactive_repos.append(repo_name)

        # Commit all changes
        db.session.commit()

        # Prepare response message
        message = []
        if added_repos:
            message.append(f"Added {len(added_repos)} new repositories (unselected by default): {', '.join(added_repos)}")
        if updated_repos:
            message.append(f"Updated {len(updated_repos)} existing repositories: {', '.join(updated_repos)}")
        if inactive_repos:
            message.append(f"Marked {len(inactive_repos)} repositories as inactive: {', '.join(inactive_repos)}")

        return jsonify({
            "success": True,
            "count": len(github_repos),
            "message": ". ".join(message)
        })

    except Exception as e:
        db.session.rollback()
        error_msg = str(e)
        print(f"❌ Error scanning repositories: {error_msg}")
        
        # Make error message more user-friendly
        if "401" in error_msg:
            error_msg = "Invalid GitHub API token. Please check your GitHub configuration."
        elif "404" in error_msg:
            error_msg = "GitHub URL not found. Please check your GitHub configuration."
        elif "403" in error_msg:
            error_msg = "Access forbidden. Please check your GitHub API token permissions."
        elif "no such table" in error_msg.lower():
            error_msg = "Database tables not found. Please ensure the application is properly initialized."
        elif "connection" in error_msg.lower():
            error_msg = "Could not connect to GitHub. Please check your network connection and GitHub URL."
        
        return jsonify({
            "success": False,
            "error": f"Failed to scan repositories: {error_msg}"
        }), 500


@main_bp.route("/repositories/update", methods=["POST"])
def update_repositories():
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:
        return jsonify({"error": "No team selected"}), 400

    selected_repos = request.json.get("repositories", [])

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

        return jsonify(
            {
                "success": True,
                "message": f"Updated {updated_count} repositories",
                "details": {
                    "total_repositories": total_repos,
                    "selected_repositories": len(selected_repos),
                    "updated_count": updated_count,
                },
            }
        )

    except Exception as e:
        print(f"❌ Error updating repositories: {e}")
        return (
            jsonify(
                {"success": False, "error": f"Failed to update repositories: {str(e)}"}
            ),
            500,
        )


@main_bp.route("/metrics")
def metrics():
    """Display metrics for selected repositories with default 30-day filter."""
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:
        flash("Please select a team first.", "warning")
        return redirect(url_for("main.teams"))

    team = Team.query.get_or_404(selected_team_id)

    disable_metrics_dashboard = should_disable_metrics_dashboard(team)
    days_filter = int(request.args.get('days', 30))
    
    # Get the last completed batch job update time
    last_batch_update = BatchJobAudit.query.filter_by(
        status='completed'
    ).order_by(BatchJobAudit.end_time.desc()).first()
    
    print(f"DEBUG: Processing metrics request with {days_filter} days filter")
    current_time = datetime.utcnow()
    print(f"DEBUG: Current system time: {current_time}")
    cutoff_date = current_time - timedelta(days=days_filter)
    print(f"DEBUG: Cutoff date: {cutoff_date}")
    
    # Get all repositories for the team
    repositories = Repository.query.filter_by(team_id=selected_team_id,selected=True).order_by(Repository.name).all()
    print(f"DEBUG: All repositories: {[repo.name for repo in repositories]}")
    
    # Get selected repositories for filtering
    selected_repositories = Repository.query.filter_by(team_id=selected_team_id, selected=True).all()
    selected_repo_names = [repo.name for repo in selected_repositories] if selected_repositories else []
    print(f"DEBUG: Selected repository names: {selected_repo_names}")
    
    # Fetch sprint progress data from database (for Sprint Progress Comparison)
    sprint_progress_metric = Metric.query.filter(
        Metric.team_id == selected_team_id,
        Metric.source == 'jira',
        Metric.metric_type == 'sprint_progress',
        Metric.metric_name == 'sprint_progress_comparison',
        Metric.timestamp >= cutoff_date
    ).order_by(Metric.timestamp.desc()).first()


    try:
        # Get selected repositories for filtering
        repositories = Repository.query.filter_by(
            team_id=selected_team_id, selected=True
        ).order_by(Repository.name).all()
        
        if not repositories:
            flash("No repositories selected. Please select repositories to track metrics.", "warning")
            return redirect(url_for("main.repositories"))

        selected_repo_names = [repo.name for repo in repositories]
        print(f"📊 Fetching metrics for repositories: {', '.join(selected_repo_names)}")
        print(f"📊 Time range: Last {days_filter} days")

        # Get metrics from PostgreSQL with filtering
        github_metrics_raw = postgresql_metrics_service._get_github_metrics_from_tables(
            team_id=selected_team_id,
            days=days_filter
        )

         # Get Jira and Sonar metrics with regular timestamp filtering
        jira_metrics = Metric.query.filter_by(
            team_id=selected_team_id,
            source='jira'
        ).filter(Metric.timestamp >= cutoff_date).all()
        # Fetch latest bug classification from normalized table
        jira_bug_classification = JiraBugClassification.query.filter_by(team_id=selected_team_id).order_by(JiraBugClassification.timestamp.desc()).first()

        # Fetch latest issues by type from normalized table
        jira_issues_by_type = []
        for sprint_type in ['open', 'closed', 'future']:
            latest_ts = db.session.query(JiraIssuesByType.timestamp).filter_by(team_id=selected_team_id, sprint_type=sprint_type).order_by(JiraIssuesByType.timestamp.desc()).first()
            if latest_ts:
                rows = JiraIssuesByType.query.filter_by(team_id=selected_team_id, sprint_type=sprint_type, timestamp=latest_ts[0]).all()
                jira_issues_by_type.extend(rows)

        # Get Sonar metrics using the legacy Metric table
        sonar_metrics = Metric.query.filter_by(
            team_id=selected_team_id,
            source='sonar'
        ).filter(Metric.timestamp >= cutoff_date).all()

        # Filter GitHub metrics by selected repositories
        github_metrics_filtered = []
        for metric in github_metrics_raw:
            metadata = metric.get("metadata", {})
            repo_name = metadata.get("repository", "")
            # Include metric if no repository specified OR if repository is selected
            if not repo_name or repo_name in selected_repo_names:
                github_metrics_filtered.append(metric)

        print(f"📊 Found {len(github_metrics_filtered)} GitHub metrics for selected repositories")

        # Process data for dashboard
        dashboard_data = process_github_metrics_for_dashboard(github_metrics_filtered)
        pr_quality_metrics = process_pr_quality_metrics(github_metrics_filtered)
        code_quality_metrics = process_code_quality_metrics(github_metrics_filtered)

        # Extract language data from metrics
        language_data = {}
        for metric in github_metrics_filtered:
            if metric.get("metric_type") == "languages":
                try:
                    value = metric.get("value", {})
                    repo_name = metric.get("metadata", {}).get("repository")
                    if repo_name and value:
                        language_data[repo_name] = value
                except Exception as e:
                    print(f"Error processing language data: {e}")

       # If this is an AJAX request, return only the updated content
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return render_template(
                "main_dashboard_content.html",
                team=team,
                dashboard_data=dashboard_data,
                pr_quality_metrics=pr_quality_metrics,
                code_quality_metrics=code_quality_metrics,
                days_filter=days_filter,
                repositories=repositories,
                selected_repo_names=selected_repo_names,
                language_data=language_data,
                datetime=datetime
            )

        print(f"PR Quality metrics processed: {pr_quality_metrics}")
        print(f"Code Quality metrics processed: {code_quality_metrics}")
        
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
        
        # Get scheduler status for dashboard
        scheduler_status = batch_scheduler.get_job_status()
        
        # Fetch latest open_closed_trends from normalized table
        latest_trend_timestamp = db.session.query(JiraOpenClosedTrend.timestamp).filter_by(team_id=selected_team_id).order_by(JiraOpenClosedTrend.timestamp.desc()).first()
        jira_open_closed_trends = []
        if latest_trend_timestamp:
            jira_open_closed_trends = JiraOpenClosedTrend.query.filter_by(team_id=selected_team_id, timestamp=latest_trend_timestamp[0]).all()
        
        # Fetch all open_closed_trends for the team, ordered by month
        jira_open_closed_trends = JiraOpenClosedTrend.query.filter_by(team_id=selected_team_id).order_by(JiraOpenClosedTrend.month.asc()).all()
        
        # Fetch all sprint completion rates for the team, ordered by sprint_name
        jira_sprint_completion_rates = JiraSprintCompletionRate.query.filter_by(team_id=selected_team_id).order_by(JiraSprintCompletionRate.sprint_name.asc()).all()
        
        # Fetch all burndown data for the team (now only one sprint is stored)
        jira_burndowns = JiraBurndown.query.filter_by(team_id=selected_team_id).order_by(JiraBurndown.day.asc()).all()
        
        # Fetch all velocity data for the team, ordered by sprint_name
        jira_velocities = JiraVelocity.query.filter_by(team_id=selected_team_id).order_by(JiraVelocity.sprint_name.asc()).all()
        
        # Fetch all sprint progress data for the team, ordered by sprint_name and date
        jira_sprint_progress = JiraSprintProgress.query.filter_by(team_id=selected_team_id).order_by(JiraSprintProgress.sprint_name.asc(), JiraSprintProgress.date.asc()).all()

        # Fetch all story points completed per developer per release for the team
        jira_developer_details = JiraDeveloperDetails.query.filter_by(team_id=selected_team_id).all()

        # Fetch latest customer support issues from normalized table
        latest_cs_issues_timestamp = db.session.query(JiraCustomerSupportIssues.timestamp).filter_by(team_id=selected_team_id).order_by(JiraCustomerSupportIssues.timestamp.desc()).first()
        jira_customer_support_issues = []
        if latest_cs_issues_timestamp:
            jira_customer_support_issues = JiraCustomerSupportIssues.query.filter_by(team_id=selected_team_id, timestamp=latest_cs_issues_timestamp[0]).all()

        # Fetch all release details for the team
        jira_release_details = JiraReleaseDetails.query.filter_by(team_id=selected_team_id).all()

        # Fetch all issue cycle times for the team
        jira_issue_cycle_times = JiraIssueCycleTime.query.filter_by(team_id=selected_team_id).all()

        # Aggregate all Jira-related metrics into a single dictionary
        jira_metrics = {
            "bug_classification": jira_bug_classification,
            "issues_by_type": jira_issues_by_type,
            "sprint_completion_rates": jira_sprint_completion_rates,
            "burndowns": jira_burndowns,
            "velocities": jira_velocities,
            "sprint_progress": jira_sprint_progress,
            "developer_details": jira_developer_details,
            "customer_support_issues": jira_customer_support_issues,
            "release_details": jira_release_details,
            "issue_cycle_times": jira_issue_cycle_times
        }

        return render_template('metrics.html',
                             team=team,
                             github_metrics=github_metrics_filtered,
                             #jira_metrics=jira_metrics,  # Not used
                             jira_bug_classification=jira_bug_classification,
                             jira_issues_by_type=jira_issues_by_type,
                             sonar_metrics=sonar_metrics,
                             dashboard_data=dashboard_data,
                             pr_quality_metrics=pr_quality_metrics,
                             code_quality_metrics=code_quality_metrics,
                             team_members=team_members,
                             refresh_needed=refresh_needed,
                             last_refresh=last_refresh,
                             last_refresh_time=last_refresh_time,
                             days_filter=days_filter,
                             selected_days=days_filter,
                             scheduler_status=scheduler_status,
                             repositories=repositories,
                             sprint_progress=sprint_progress_metric,
                             jira_open_closed_trends=jira_open_closed_trends,
                             jira_sprint_completion_rates=jira_sprint_completion_rates,
                             jira_burndowns=jira_burndowns,
                             jira_velocities=jira_velocities,
                             jira_sprint_progress=jira_sprint_progress,
                             jira_developer_details=jira_developer_details,
                             jira_customer_support_issues=jira_customer_support_issues,
                             last_batch_update=last_batch_update.end_time if last_batch_update else None,
                             disable_metrics_dashboard=disable_metrics_dashboard,
                             selected_repo_names=selected_repo_names,  # Pass selected repository names
                             language_data=language_data,  # Pass language data for charts
                             datetime=datetime,
                             jira_release_details=jira_release_details,
                             jira_issue_cycle_times=jira_issue_cycle_times)

        
    except Exception as e:
        print(f"❌ Error loading metrics: {e}")
        import traceback
        traceback.print_exc()
        flash(f"Error loading metrics: {str(e)}", "error")
        return redirect(url_for("main.index"))


def convert_pg_metrics_to_pg_format(pg_metrics):
    """Convert PostgreSQL enhanced metrics to legacy Metric model format for compatibility"""
    converted_metrics = []

    for pg_metric in pg_metrics:

        class MockMetric:
            def __init__(self, pg_data):
                self.id = pg_data["id"]
                self.team_id = pg_data["team_id"]
                self.source = pg_data["source"]
                self.metric_type = pg_data["metric_type"]
                self.metric_name = pg_data["metric_name"]
                self.value = (
                    json.dumps(pg_data["value"])
                    if isinstance(pg_data["value"], (dict, list))
                    else str(pg_data["value"])
                )
                self.timestamp = pg_data["timestamp"]

        converted_metrics.append(MockMetric(pg_metric))

    return converted_metrics


@main_bp.route("/api/seed-test-data", methods=["POST"])
def seed_test_data():
    """
    Create realistic test data for development and testing.
    ---
    responses:
      200:
        description: Test data created
        schema:
          type: object
    """
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:
        return jsonify({"error": "No team selected"}), 400

    try:
        print(f"🧪 Creating test data for team {selected_team_id}")

        # Use centralized service to create test data
        result = centralized_data_service.create_test_data(selected_team_id)

        if result["success"]:
            return jsonify(
                {
                    "status": "success",
                    "message": f"Created {result['metrics_created']} test metrics",
                    "data": {
                        "metrics_created": result["metrics_created"],
                        "test_data_types": result["test_data_types"],
                        "duration_seconds": result["duration_seconds"],
                    },
                }
            )
        else:
            return (
                jsonify(
                    {
                        "status": "error",
                        "message": "Failed to create test data",
                        "error": result.get("error", "Unknown error"),
                    }
                ),
                500,
            )

    except Exception as e:
        print(f"❌ Error creating test data: {e}")
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Failed to create test data",
                    "error": str(e),
                }
            ),
            500,
        )


@main_bp.route("/refresh-data/<int:team_id>", methods=["POST"])
def manual_refresh_data(team_id):
    """
    Refresh metrics display for a team (PostgreSQL only)
    ---
    parameters:
      - name: team_id
        in: path
        type: integer
        required: true
        description: ID of the team
    responses:
      302:
        description: Redirect to metrics page
    """
    print(f"*** REFRESH DATA - PostgreSQL Query for team {team_id} ***")

    try:
        # Get the days filter from request (this controls what data to show)
        days_filter = int(request.form.get("days", 30))

        print(f"🔄 Refreshing PostgreSQL data for team {team_id}")
        print(f"   Display filter: {days_filter} days")

        # Get selected repositories for this team (filter by selected repositories only)
        selected_repositories = Repository.query.filter_by(
            team_id=team_id, selected=True
        ).all()

        if not selected_repositories:
            flash(
                "No repositories selected for this team. Please select repositories first.",
                "warning",
            )
            return redirect(url_for("main.metrics", days=days_filter))

        selected_repo_names = [repo.name for repo in selected_repositories]
        print(f"   Selected repositories: {selected_repo_names}")

        # Fetch metrics from PostgreSQL with filtering by:
        # 1. Team ID
        # 2. Days filter (show only last N days)
        # 3. Selected repositories (if metadata contains repository info)

        try:
            # Get filtered metrics from PostgreSQL
            github_metrics_raw = postgresql_metrics_service._get_github_metrics_from_tables(
                team_id=team_id, days=days_filter
            )

            jira_metrics_raw = Metric.query.filter_by(
                team_id=team_id,
                source='jira'
            ).filter(Metric.timestamp >= datetime.utcnow() - timedelta(days=days_filter)).all()

            sonar_metrics_raw = Metric.query.filter_by(
                team_id=team_id,
                source='sonar'
            ).filter(Metric.timestamp >= datetime.utcnow() - timedelta(days=days_filter)).all()

            # Additional filtering by selected repositories (if metadata contains repo info)
            github_metrics_filtered = []
            for metric in github_metrics_raw:
                # Check if metric is for a selected repository
                metadata = metric.get("metadata", {})
                repo_name = metadata.get("repository", "")

                # Include metric if no repository specified OR if repository is selected
                if not repo_name or repo_name in selected_repo_names:
                    github_metrics_filtered.append(metric)

            print(
                f"📊 PostgreSQL metrics filtered by {days_filter} days and selected repositories:"
            )
            print(
                f"   GitHub: {len(github_metrics_filtered)}/{len(github_metrics_raw)} metrics"
            )
            print(f"   Jira: {len(jira_metrics_raw)} metrics")
            print(f"   SonarCube: {len(sonar_metrics_raw)} metrics")

            total_metrics = (
                len(github_metrics_filtered)
                + len(jira_metrics_raw)
                + len(sonar_metrics_raw)
            )

            if total_metrics > 0:
                flash(
                    f"Successfully refreshed {total_metrics} metrics from PostgreSQL for last {days_filter} days.",
                    "success",
                )
            else:
                flash(
                    f"No metrics found in PostgreSQL for the last {days_filter} days. Try increasing the date range or running data collection.",
                    "info",
                )

        except Exception as db_error:
            print(f"❌ Error fetching from PostgreSQL: {db_error}")
            flash("Error fetching data from PostgreSQL. Please try again.", "error")

        # Always redirect to metrics with the specified days filter
        return redirect(url_for("main.metrics", days=days_filter))

    except Exception as e:
        print(f"❌ Error in PostgreSQL refresh: {e}")
        flash("Error during data refresh. Showing existing data.", "error")
        return redirect(url_for("main.metrics", days=30))


@main_bp.route("/insights")
def insights():
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:
        flash("Please select a team first!", "warning")
        return redirect(url_for("main.index"))

    team = Team.query.get_or_404(selected_team_id)
    return render_template("insights.html", team=team)


@main_bp.route("/insights/chat", methods=["POST"])
def chat_insights():
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:
        return jsonify({"error": "No team selected"}), 400

    message = request.json.get("message")
    if not message:
        return jsonify({"error": "Message is required"}), 400

    try:
        ai_service = AIService()

        # Get team context
        team = Team.query.get_or_404(selected_team_id)
        metrics = Metric.query.filter_by(team_id=selected_team_id).all()
        members = TeamMember.query.filter_by(team_id=selected_team_id).all()

        response = ai_service.chat_about_team(team, metrics, members, message)

        return jsonify({"response": response})

    except Exception as e:
        return (
            jsonify({"status": "error", "message": "Chat failed", "error": str(e)}),
            500,
        )


@main_bp.route("/api/ai_query", methods=["POST"])
def ai_query():
    """Proxy for AI-powered queries."""
    data = request.get_json()
    prompt = data.get("prompt")
    team_id = data.get("teamId")

    if not prompt:
        return jsonify({"error": "Prompt is required"}), 400

    try:
        # The external API endpoint
        external_api_url = "http://localhost:3000/api/query"
        
        # Prepare the payload for the external API
        payload = {"prompt": prompt}
        if team_id:
            payload["teamId"] = str(team_id)
        
        # Make the POST request to the external API
        response = requests.post(external_api_url, json=payload)
        
        # Check if the request was successful
        if response.status_code == 200:
            return jsonify(response.json())
        else:
            return jsonify({"error": "Failed to get response from AI service"}), response.status_code
            
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Error connecting to AI service: {e}"}), 500


@main_bp.route("/snapshots")
def snapshots():
    """Render the snapshots page with historical data."""
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:
        flash("Please select a team first!", "warning")
        return redirect(url_for("main.index"))

    team = Team.query.get_or_404(selected_team_id)
    return render_template("snapshots.html", team=team)


@main_bp.route("/snapshots/data")
def snapshot_data():
    selected_team_id = session.get("selected_team_id")
    snapshot_type = request.args.get("type", "team")
    days = request.args.get("days", 30, type=int)

    if not selected_team_id:
        return jsonify({"error": "No team selected"}), 400

    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    # Get metrics for the period
    metrics = Metric.query.filter(
        Metric.team_id == selected_team_id,
        Metric.timestamp >= start_date,
        Metric.timestamp <= end_date,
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
        if "github" in config_dict:
            try:
                print(f"Refreshing GitHub data...")
                # Skip GitHub refresh for now to prevent hanging
                # github_service = GitHubService(config_dict['github'].url, config_dict['github'].api_token)
                # github_service.fetch_metrics(team_id)
                update_refresh_status(team_id, "github")
                print(f"GitHub data refresh skipped (using existing data)")
            except Exception as e:
                print(f"Error refreshing GitHub data: {e}")
                return False

        # Refresh Jira data
        if "jira" in config_dict:
            try:
                print(f"Refreshing Jira data...")
                jira_config = config_dict["jira"]
                jira_service = JiraService(
                    jira_config.url, jira_config.username, jira_config.api_token
                )
                jira_service.fetch_metrics(team_id)
                update_refresh_status(team_id, "jira")
                print(f"Jira data refresh completed")
            except Exception as e:
                print(f"Error refreshing Jira data: {e}")

        # Refresh SonarCube data
        if "sonar" in config_dict:
            try:
                print(f"Refreshing SonarCube data...")
                sonar_config = config_dict["sonar"]
                sonar_service = SonarService(
                    sonar_config.url, sonar_config.api_token, sonar_config.project_key
                )
                sonar_service.fetch_metrics(team_id)
                update_refresh_status(team_id, "sonar")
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
        refresh_record.status = "success"
    else:
        refresh_record = DataRefresh(
            team_id=team_id,
            source=source,
            last_updated=datetime.utcnow(),
            status="success",
        )
        db.session.add(refresh_record)

    db.session.commit()


def process_snapshot_data(metrics, snapshot_type):
    """Process metrics data for different snapshot types"""
    data = {"labels": [], "datasets": []}

    if snapshot_type == "individual":
        # Collect GitHub data from actual contributors
        developer_commits = {}
        developer_prs = {}

        for metric in metrics:
            if metric.source == "github":
                try:
                    metric_data = json.loads(metric.value)

                    # Process commit data
                    if (
                        metric.metric_type == "commits"
                        and "developer_commits" in metric_data
                    ):
                        for dev, commits in metric_data["developer_commits"].items():
                            if dev not in developer_commits:
                                developer_commits[dev] = 0
                            developer_commits[dev] += commits

                    # Process PR data from actual GitHub response
                    elif (
                        metric.metric_type == "pull_requests"
                        and "developer_prs" in metric_data
                    ):
                        for dev, pr_info in metric_data["developer_prs"].items():
                            if dev not in developer_prs:
                                developer_prs[dev] = 0
                            developer_prs[dev] += pr_info.get("count", 0)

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
                member_data.append(
                    {
                        "name": dev,
                        "technology": "Various",  # GitHub doesn't provide this
                        "band": "N/A",  # GitHub doesn't provide this
                        "commits": developer_commits.get(dev, 0),
                        "prs": developer_prs.get(dev, 0),
                    }
                )

            data = {
                "labels": member_names,
                "datasets": [
                    {
                        "label": "Commits",
                        "data": commit_counts,
                        "backgroundColor": "rgba(54, 162, 235, 0.8)",
                        "borderColor": "rgba(54, 162, 235, 1)",
                        "borderWidth": 1,
                    },
                    {
                        "label": "Pull Requests",
                        "data": pr_counts,
                        "backgroundColor": "rgba(255, 99, 132, 0.8)",
                        "borderColor": "rgba(255, 99, 132, 1)",
                        "borderWidth": 1,
                    },
                ],
                "members": member_data,
            }

    elif snapshot_type == "team":
        # Aggregate team-level metrics
        total_commits = 0
        total_prs = 0

        for metric in metrics:
            if metric.source == "github":
                try:
                    metric_data = json.loads(metric.value)

                    if (
                        metric.metric_type == "commits"
                        and "total_commits" in metric_data
                    ):
                        total_commits += metric_data["total_commits"]
                    elif metric.metric_type == "pull_requests" and isinstance(
                        metric_data, list
                    ):
                        total_prs += len(metric_data)

                except (json.JSONDecodeError, KeyError):
                    continue

        data = {
            "labels": ["Commits", "Pull Requests"],
            "datasets": [
                {
                    "label": "Team Activity",
                    "data": [total_commits, total_prs],
                    "backgroundColor": [
                        "rgba(54, 162, 235, 0.8)",
                        "rgba(255, 99, 132, 0.8)",
                    ],
                    "borderColor": ["rgba(54, 162, 235, 1)", "rgba(255, 99, 132, 1)"],
                    "borderWidth": 1,
                }
            ],
        }

    return data


@main_bp.route("/test-debug")
def test_debug():
    """Serve the test debug page"""
    from flask import send_from_directory
    import os

    return send_from_directory(os.getcwd(), "test_button.html")


@main_bp.route("/test-connections", methods=["POST"])
def test_connections():
    """
    Test connections for all configured tools
    ---
    responses:
      200:
        description: Connection test results
        schema:
          type: object
    """
    selected_team_id = session.get("selected_team_id")

    # Allow testing even without a selected team for debugging
    if not selected_team_id:
        print("⚠️ No team selected, but proceeding with connection test")

    # Get form data for testing (might be unsaved changes)
    github_url = request.form.get("github_url", "").strip()
    github_token = request.form.get("github_token", "").strip()
    jira_url = request.form.get("jira_url", "").strip()
    jira_token = request.form.get("jira_token", "").strip()
    jira_username = request.form.get("jira_username", "").strip()
    sonar_url = request.form.get("sonar_url", "").strip()
    sonar_token = request.form.get("sonar_token", "").strip()
    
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
                "Authorization": f"token {github_token}",  # Changed from Bearer to token
                "Accept": "application/vnd.github.v3+json",
            }

            # Extract base domain for API call
            if "github.com" in github_url and "github.ibm.com" not in github_url:
                test_url = "https://api.github.com/user"
            else:
                url_parts = github_url.split("/")
                base_domain = f"{url_parts[0]}//{url_parts[2]}"
                test_url = f"{base_domain}/api/v3/user"  # Fixed duplicate api in path

            response = requests.get(test_url, headers=headers, timeout=10, verify=False)

            if response.status_code == 200:
                user_data = response.json()
                username = user_data.get("login", "Unknown")
                results["github"] = {
                    "status": "success",
                    "message": f"✅ Connected successfully as {username}",
                    "details": f"Authentication successful",
                }
                print(f"✅ GitHub connection successful: {username}")
            else:
                results["github"] = {
                    "status": "error",
                    "message": "❌ Authentication failed",
                    "details": f"HTTP {response.status_code}: {response.text[:100]}",
                }
                print(f"❌ GitHub connection failed: {response.status_code}")

        except Exception as e:
            results["github"] = {
                "status": "error",
                "message": "❌ Connection failed",
                "details": str(e)[:100],
            }
            print(f"❌ GitHub connection error: {e}")
    else:
        print("⚠️ Skipping GitHub test - missing URL or token")

    # Test Jira connection
    if jira_url and jira_token:
        try:
            print(f"🔍 Testing Jira connection: {jira_url}")

            # Test Jira API using Basic auth
            import base64
            
            credentials = base64.b64encode(f'{jira_username}:{jira_token}'.encode()).decode()
            headers = {
                "Authorization": f"Basic {credentials}",
                "Accept": "application/json",
            }

            """Extract base URL from configured Jira URL"""
            if '/browse/' in jira_url:
                # URL like https://jsw.ibm.com/browse/ICAPML
                test_jira_url = jira_url.split('/browse/')[0]
            elif '/projects/' in jira_url:
                # URL like https://jsw.ibm.com/projects/ICA1
                test_jira_url = jira_url.split('/projects/')[0]
            else:
                # Assume it's already a base URL
                test_jira_url = jira_url.rstrip('/')

            test_url = f"{test_jira_url}/rest/api/2/myself"
            response = requests.get(test_url, headers=headers, timeout=10)

            if response.status_code == 200:
                user_data = response.json()
                username = user_data.get(
                    "displayName", user_data.get("name", "Unknown")
                )
                results["jira"] = {
                    "status": "success",
                    "message": f"✅ Connected successfully as {username}",
                    "details": "Authentication successful",
                }
                print(f"✅ Jira connection successful: {username}")
            else:
                results["jira"] = {
                    "status": "error",
                    "message": "❌ Authentication failed",
                    "details": f"HTTP {response.status_code}: {response.text[:100]}",
                }
                print(f"❌ Jira connection failed: {response.status_code}")

        except Exception as e:
            results["jira"] = {
                "status": "error",
                "message": "❌ Connection failed",
                "details": str(e)[:100],
            }
            print(f"❌ Jira connection error: {e}")
    else:
        print("⚠️ Skipping Jira test - missing URL or token")

    # Test SonarCube connection
    if sonar_url and sonar_token:
        try:
            print(f"🔍 Testing SonarCube connection: {sonar_url}")

            # Test SonarCube API
            headers = {"Authorization": f"Bearer {sonar_token}"}

            test_url = f"{sonar_url.rstrip('/')}/api/authentication/validate"
            response = requests.get(test_url, headers=headers, timeout=10)

            if response.status_code == 200:
                data = response.json()
                if data.get("valid", False):
                    results["sonar"] = {
                        "status": "success",
                        "message": "✅ Connected successfully",
                        "details": "Authentication successful",
                    }
                    print(f"✅ SonarCube connection successful")
                else:
                    results["sonar"] = {
                        "status": "error",
                        "message": "❌ Invalid token",
                        "details": "Token validation failed",
                    }
            else:
                results["sonar"] = {
                    "status": "error",
                    "message": "❌ Authentication failed",
                    "details": f"HTTP {response.status_code}: {response.text[:100]}",
                }
                print(f"❌ SonarCube connection failed: {response.status_code}")

        except Exception as e:
            results["sonar"] = {
                "status": "error",
                "message": "❌ Connection failed",
                "details": str(e)[:100],
            }
            print(f"❌ SonarCube connection error: {e}")
    else:
        print("⚠️ Skipping SonarCube test - missing URL or token")

    print(f"🔍 Returning results: {results}")
    return jsonify(results)


@main_bp.route("/batch-jobs")
def batch_jobs():
    """Display batch job management interface"""
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:
        flash("Please select a team first!", "warning")
        return redirect(url_for("main.index"))

    team = Team.query.get_or_404(selected_team_id)

    # Get scheduler status
    scheduler_status = batch_scheduler.get_job_status()

    # Get batch job configuration
    configs = BatchJobConfig.query.all()
    config_dict = {config.key: config for config in configs}

    # Don't load recent_jobs here - they will be loaded via API call
    return render_template(
        "batch_jobs.html",
        team=team,
        scheduler_status=scheduler_status,
        configs=config_dict,
    )


@main_bp.route("/batch-jobs/trigger", methods=["POST"])
def trigger_batch_job():
    """
    Manually trigger a batch job
    ---
    responses:
      302:
        description: Redirect to batch jobs page
    """
    job_type = request.form.get("job_type", "metrics_fetch")

    try:
        success = batch_scheduler.trigger_manual_job(job_type)
        if success:
            flash(f'Batch job "{job_type}" triggered successfully!', "success")
        else:
            flash(f'Failed to trigger batch job "{job_type}"', "error")
    except Exception as e:
        flash(f"Error triggering batch job: {str(e)}", "error")

    return redirect(url_for("main.batch_jobs"))


@main_bp.route("/batch-jobs/config/update", methods=["POST"])
def update_batch_config():
    """
    Update batch job configuration
    ---
    responses:
      302:
        description: Redirect to batch jobs page
      200:
        description: Success (if called via AJAX)
        schema:
          type: object
    """
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:
        return jsonify({"error": "No team selected"}), 400

    try:
        # Update configurations
        for key in [
            "metrics_fetch_interval_hours",
            "metrics_fetch_enabled",
            "incremental_fetch_hours",
        ]:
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
        if request.form.get("restart_scheduler") == "true":
            try:
                # Graceful restart - stop and start in current app context
                # Note: We're already in an app context, no need to create another one
                batch_scheduler.stop()
                # Small delay to ensure clean shutdown
                import time

                time.sleep(0.5)
                batch_scheduler.init_app(app)
                batch_scheduler.start()
                flash(
                    "Batch job configuration updated and scheduler restarted!",
                    "success",
                )
            except Exception as e:
                print(f"⚠️ Scheduler restart failed: {e}")
                flash(
                    "Configuration updated, but scheduler restart failed. Please restart the application.",
                    "warning",
                )
        else:
            flash("Batch job configuration updated!", "success")

    except Exception as e:
        flash(f"Error updating configuration: {str(e)}", "error")

    return redirect(url_for("main.batch_jobs"))


@main_bp.route("/api/batch-jobs/<int:team_id>")
def api_batch_jobs_working(team_id):
    """
    Get batch jobs data for a team
    ---
    parameters:
      - name: team_id
        in: path
        type: integer
        required: true
        description: ID of the team
      - name: limit
        in: query
        type: integer
        required: false
        description: Max number of jobs to return
    responses:
      200:
        description: Batch jobs data
        schema:
          type: object
    """
    try:
        print(f"🚀 API Route accessed: /api/batch-jobs/{team_id}")
        limit = request.args.get("limit", default=20, type=int)
        print(f"🔍 Query params - limit: {limit}")

        # TODO: Add actual database query here
        from github_model import BatchJobAudit
        from database_new import db

        # Get batch jobs for the team (both team-specific and system-wide)
        query = (
            db.session.query(BatchJobAudit)
            .filter(
                (BatchJobAudit.team_id == team_id) | (BatchJobAudit.team_id.is_(None))
            )
            .order_by(BatchJobAudit.start_time.desc())
            .limit(limit)
        )

        batch_jobs = query.all()

        jobs_data = []
        for job in batch_jobs:
            # Calculate duration if both start and end times exist
            duration_seconds = None
            if job.end_time and job.start_time:
                duration_seconds = (job.end_time - job.start_time).total_seconds()

            jobs_data.append(
                {
                    "id": job.id,
                    "job_type": job.job_type,
                    "status": job.status,
                    "team_id": job.team_id,
                    "start_time": (
                        job.start_time.isoformat() if job.start_time else None
                    ),
                    "end_time": job.end_time.isoformat() if job.end_time else None,
                    "duration_seconds": duration_seconds,
                    "records_processed": job.records_processed,
                    "error_message": job.error_message,
                    "metadata": job.job_metadata,
                }
            )

        return jsonify(
            {
                "success": True,
                "team_id": team_id,
                "limit": limit,
                "total_jobs": len(jobs_data),
                "jobs": jobs_data,
                "message": "Batch jobs data retrieved successfully",
            }
        )

    except Exception as e:
        print(f"❌ API Error: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500


@main_bp.route("/api/metrics/<int:team_id>")
def api_team_metrics(team_id):
    """
    Get metrics for a specific team
    ---
    parameters:
      - name: team_id
        in: path
        type: integer
        required: true
        description: ID of the team
    responses:
      200:
        description: Metrics data for the team
        schema:
          type: object
          properties:
            metrics:
              type: array
              items:
                type: object
    """
    try:
        days = request.args.get("days", default=30, type=int)
        source = request.args.get("source")  # Optional filter by source
        metric_type = request.args.get("metric_type")  # Optional filter by metric type

        # Get metrics from PostgreSQL with date filtering
        metrics = postgresql_metrics_service.get_team_metrics(
            team_id=team_id, source=source, days=days, metric_type=metric_type
        )

        return jsonify(
            {
                "success": True,
                "team_id": team_id,
                "days_filter": days,
                "total_metrics": len(metrics),
                "metrics": metrics,
            }
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@main_bp.route("/api/metrics/summary/<int:team_id>")
def api_metrics_summary(team_id):
    """
    Get metrics summary for a team
    ---
    parameters:
      - name: team_id
        in: path
        type: integer
        required: true
        description: ID of the team
      - name: days
        in: query
        type: integer
        required: false
        description: Number of days to summarize
    responses:
      200:
        description: Metrics summary
        schema:
          type: object
    """
    try:
        days = request.args.get("days", default=30, type=int)

        # Get summary from PostgreSQL
        summary = postgresql_metrics_service.get_metrics_summary(team_id, days)

        return jsonify(
            {
                "success": True,
                "team_id": team_id,
                "days_filter": days,
                "summary": summary,
            }
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@main_bp.route("/api/trigger-full-sync", methods=["POST"])
def trigger_full_historical_sync():
    """
    Trigger full historical data collection for all teams and tools
    ---
    responses:
      200:
        description: Sync started
        schema:
          type: object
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
                result = centralized_data_service.collect_all_team_data(
                    full_historical_sync=True
                )
                if result.get("teams_successful", 0) > 0:
                    print(f"✅ Full historical sync completed successfully")
                    print(
                        f"📊 Teams processed: {result.get('teams_successful', 0)}/{result.get('teams_processed', 0)}"
                    )
                    print(
                        f"📊 Total metrics: {result.get('total_metrics_collected', 0)}"
                    )
                else:
                    print(f"⚠️ Full historical sync failed: {result.get('errors', [])}")
            except Exception as e:
                print(f"❌ Full historical sync exception: {e}")

        # Start background thread
        thread = threading.Thread(target=background_full_sync)
        thread.daemon = True
        thread.start()

        return jsonify(
            {
                "status": "success",
                "message": "Full historical data collection started for all teams",
                "mode": "full_historical",
                "note": "This will collect ALL historical data from GitHub, Jira, and SonarCube. Check console logs for progress.",
            }
        )

    except Exception as e:
        print(f"❌ Error triggering full historical sync: {e}")
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Failed to trigger full historical sync",
                    "error": str(e),
                }
            ),
            500,
        )


@main_bp.route("/api/trigger-incremental-sync", methods=["POST"])
def trigger_incremental_sync():
    """
    Trigger incremental data collection for all teams and tools
    ---
    responses:
      200:
        description: Sync started
        schema:
          type: object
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
                result = centralized_data_service.collect_all_team_data(
                    full_historical_sync=False
                )
                if result.get("teams_successful", 0) > 0:
                    print(f"✅ Incremental sync completed successfully")
                    print(
                        f"📊 Teams processed: {result.get('teams_successful', 0)}/{result.get('teams_processed', 0)}"
                    )
                    print(
                        f"📊 Total metrics: {result.get('total_metrics_collected', 0)}"
                    )
                else:
                    print(f"⚠️ Incremental sync failed: {result.get('errors', [])}")
            except Exception as e:
                print(f"❌ Error triggering incremental sync: {e}")
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": "Failed to trigger incremental sync",
                            "error": str(e),
                        }
                    ),
                    500,
                )

        # Start background thread
        thread = threading.Thread(target=background_incremental_sync)
        thread.daemon = True
        thread.start()

        return jsonify(
            {
                "status": "success",
                "message": "Incremental data collection started for all teams",
                "mode": "incremental",
                "note": "This will collect recent data updates from all tools. Check console logs for progress.",
            }
        )

    except Exception as e:
        print(f"❌ Error triggering incremental sync: {e}")
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Failed to trigger incremental sync",
                    "error": str(e),
                }
            ),
            500,
        )


@main_bp.route("/api/refresh-postgres-data/<int:team_id>", methods=["POST"])
def refresh_postgres_data(team_id):
    """
    Refresh PostgreSQL data for a team
    ---
    parameters:
      - name: team_id
        in: path
        type: integer
        required: true
        description: ID of the team
    responses:
      200:
        description: Refresh started
        schema:
          type: object
    """
    try:
        # Get parameters from request
        days_filter = int(request.json.get("days", 30))

        print(
            f"🔄 API: Fetching PostgreSQL data for team {team_id}, last {days_filter} days"
        )

        # Get selected repositories for filtering
        selected_repositories = Repository.query.filter_by(
            team_id=team_id, selected=True
        ).all()

        if not selected_repositories:
            return (
                jsonify(
                    {
                        "success": False,
                        "error": "No repositories selected for this team",
                        "message": "Please select repositories first in the Repository Management tab",
                    }
                ),
                400,
            )

        selected_repo_names = [repo.name for repo in selected_repositories]

        # Fetch filtered metrics from PostgreSQL
        github_metrics_raw = postgresql_metrics_service._get_github_metrics_from_tables(
            team_id=team_id, days=days_filter
        )

        jira_metrics_raw = Metric.query.filter_by(
            team_id=team_id,
            source='jira'
        ).filter(Metric.timestamp >= datetime.utcnow() - timedelta(days=days_filter)).all()

        sonar_metrics_raw = Metric.query.filter_by(
            team_id=team_id,
            source='sonar'
        ).filter(Metric.timestamp >= datetime.utcnow() - timedelta(days=days_filter)).all()

        # Filter GitHub metrics by selected repositories
        github_metrics_filtered = []
        for metric in github_metrics_raw:
            metadata = metric.get("metadata", {})
            repo_name = metadata.get("repository", "")

            # Include metric if no repository specified OR if repository is selected
            if not repo_name or repo_name in selected_repo_names:
                github_metrics_filtered.append(metric)

        # Calculate statistics
        total_metrics = (
            len(github_metrics_filtered)
            + len(jira_metrics_raw)
            + len(sonar_metrics_raw)
        )

        print(
            f"📊 API: Returning {total_metrics} metrics filtered by {days_filter} days and selected repositories"
        )

        return jsonify(
            {
                "success": True,
                "team_id": team_id,
                "days_filter": days_filter,
                "selected_repositories": selected_repo_names,
                "metrics_summary": {
                    "github": {
                        "total": len(github_metrics_raw),
                        "filtered": len(github_metrics_filtered),
                    },
                    "jira": len(jira_metrics_raw),
                    "sonar": len(sonar_metrics_raw),
                    "total_metrics": total_metrics,
                },
                "data": {
                    "github_metrics": github_metrics_filtered,
                    "jira_metrics": jira_metrics_raw,
                    "sonar_metrics": sonar_metrics_raw,
                },
                "message": f"Successfully fetched {total_metrics} metrics from PostgreSQL for last {days_filter} days",
            }
        )

    except Exception as e:
        print(f"❌ API: Error fetching PostgreSQL data for team {team_id}: {e}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": str(e),
                    "message": "Failed to fetch data from PostgreSQL",
                }
            ),
            500,
        )


@main_bp.route("/admin/batch-health")
def batch_health():
    """Get batch job system health status"""
    try:
        from services.batch_resilience_service import batch_resilience_service

        health = batch_resilience_service.get_job_health_status()

        return jsonify(
            {
                "success": True,
                "health_status": health,
                "timestamp": datetime.utcnow().isoformat(),
            }
        )
    except Exception as e:
        return (
            jsonify(
                {
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat(),
                }
            ),
            500,
        )


@main_bp.route("/metrics/carbon")
def metrics_carbon():
    """Carbon Design metrics page - Pilot implementation"""
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:
        flash("Please select a team first.", "warning")
        return redirect(url_for("main.teams"))

    team = Team.query.get_or_404(selected_team_id)
    days_filter = int(request.args.get("days", 30))

    # Get selected repositories for filtering
    selected_repositories = Repository.query.filter_by(
        team_id=selected_team_id, selected=True
    ).all()
    selected_repo_names = (
        [repo.name for repo in selected_repositories] if selected_repositories else []
    )

    try:
        # Use the same logic as regular metrics route
        # Get metrics from PostgreSQL with EVENT-DATE filtering (not PostgreSQL timestamp)
        github_metrics_raw = postgresql_metrics_service.get_team_metrics(
            selected_team_id, source="github", days=days_filter, use_event_dates=True
        )

        jira_metrics_raw = postgresql_metrics_service.get_team_metrics(
            selected_team_id, source="jira", days=days_filter, use_event_dates=True
        )

        sonar_metrics_raw = postgresql_metrics_service.get_team_metrics(
            selected_team_id, source="sonar", days=days_filter
        )

        # Apply repository filtering to GitHub metrics (if repositories are selected)
        if selected_repo_names:
            github_metrics_filtered = []
            for metric in github_metrics_raw:
                metadata = metric.get("metadata", {})
                repo_name = metadata.get("repository", "")

                # Include metric if no repository specified OR if repository is selected
                if not repo_name or repo_name in selected_repo_names:
                    github_metrics_filtered.append(metric)

            github_metrics_raw = github_metrics_filtered

        # Convert PostgreSQL metrics to compatible format for existing dashboard code
        github_metrics = convert_pg_metrics_to_pg_format(github_metrics_raw)
        jira_metrics = convert_pg_metrics_to_pg_format(jira_metrics_raw)
        sonar_metrics = convert_pg_metrics_to_pg_format(sonar_metrics_raw)

        # If no PostgreSQL data exists, fall back to old PostgreSQL metrics table for backward compatibility
        if not any([github_metrics_raw, jira_metrics_raw, sonar_metrics_raw]):
            cutoff_date = datetime.utcnow() - timedelta(days=days_filter)

            github_metrics = (
                Metric.query.filter_by(team_id=selected_team_id, source="github")
                .filter(Metric.timestamp >= cutoff_date)
                .all()
            )

            jira_metrics = (
                Metric.query.filter_by(team_id=selected_team_id, source="jira")
                .filter(Metric.timestamp >= cutoff_date)
                .all()
            )

            sonar_metrics = (
                Metric.query.filter_by(team_id=selected_team_id, source="sonar")
                .filter(Metric.timestamp >= cutoff_date)
                .all()
            )

        # Process data for dashboard
        pr_quality_metrics = process_pr_quality_metrics(github_metrics)
        code_quality_metrics = process_code_quality_metrics(github_metrics)
        dashboard_data = process_github_metrics_for_dashboard(github_metrics)

        # Get team members
        team_members = TeamMember.query.filter_by(team_id=selected_team_id).all()

        # Mock data for Carbon template (transform to expected format)
        pr_metrics = []
        code_metrics = []
        most_changed_files = []

        # Transform PR quality metrics to expected format
        if pr_quality_metrics:
            pr_metrics = [
                {
                    "metric_name": "avg_hours_to_first_review",
                    "avg_value": pr_quality_metrics.get("avg_time_to_review_hours", 0),
                },
                {
                    "metric_name": "avg_reviewers_per_pr",
                    "avg_value": pr_quality_metrics.get("avg_reviewers_per_pr", 0),
                },
                {
                    "metric_name": "small_prs",
                    "total_count": pr_quality_metrics.get("small_prs", 0),
                },
                {
                    "metric_name": "medium_prs",
                    "total_count": pr_quality_metrics.get("medium_prs", 0),
                },
                {
                    "metric_name": "large_prs",
                    "total_count": pr_quality_metrics.get("large_prs", 0),
                },
                {
                    "metric_name": "prs_with_reviews",
                    "total_count": pr_quality_metrics.get("prs_with_reviews", 0),
                },
                {
                    "metric_name": "prs_without_reviews",
                    "total_count": pr_quality_metrics.get("prs_without_reviews", 0),
                },
            ]

        # Transform code quality metrics to expected format
        if code_quality_metrics:
            code_metrics = [
                {
                    "metric_name": "lines_added",
                    "total_value": code_quality_metrics.get("total_lines_added", 0),
                },
                {
                    "metric_name": "lines_deleted",
                    "total_value": code_quality_metrics.get("total_lines_deleted", 0),
                },
                {
                    "metric_name": "files_changed",
                    "total_count": code_quality_metrics.get("total_files_tracked", 0),
                },
                {
                    "metric_name": "large_files",
                    "total_count": code_quality_metrics.get("large_files_count", 0),
                },
                {
                    "metric_name": "unique_contributors",
                    "total_count": code_quality_metrics.get(
                        "active_contributors_count", 0
                    ),
                },
            ]

            # Transform most changed files
            most_changed_files = []
            for file_data in code_quality_metrics.get("most_changed_files", []):
                most_changed_files.append(
                    {
                        "file_path": file_data.get("file", ""),
                        "change_count": file_data.get("changes", 0),
                        "last_modified": datetime.utcnow(),  # Placeholder
                    }
                )

        return render_template(
            "metrics_carbon.html",
            current_team=team,
            pr_metrics=pr_metrics,
            code_metrics=code_metrics,
            most_changed_files=most_changed_files,
            github_metrics=github_metrics,
            jira_metrics=jira_metrics,
            sonar_metrics=sonar_metrics,
            dashboard_data=dashboard_data,
            pr_quality_metrics=pr_quality_metrics,
            code_quality_metrics=code_quality_metrics,
            team_members=team_members,
            days_filter=days_filter,
        )

    except Exception as e:
        logger.error(f"Error loading Carbon metrics: {e}")
        flash(f"Error loading metrics: {str(e)}", "error")
        return redirect(url_for("main.index"))


@main_bp.route("/api/sprint-progress")
def sprint_progress():
    """
    Get sprint progress for all teams
    ---
    responses:
      200:
        description: Sprint progress data
        schema:
          type: object
    """
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:
        return jsonify({"error": "No team selected"}), 400

    try:
        # Get date range from request
        days = int(request.args.get("days", 30))
        start_date = datetime.utcnow() - timedelta(days=days)

        # Get metrics from PostgreSQL
        jira_metrics = postgresql_metrics_service.get_team_metrics(
            team_id=selected_team_id, source="jira", days=days
        )

        github_metrics = postgresql_metrics_service.get_team_metrics(
            team_id=selected_team_id, source="github", days=days
        )

        # Convert to legacy format for compatibility
        jira_metrics = convert_pg_metrics_to_pg_format(jira_metrics)
        github_metrics = convert_pg_metrics_to_pg_format(github_metrics)

        # Process Jira data
        jira_data = {"stories": {}, "bugs": {}, "points": {}}

        for metric in jira_metrics:
            date_str = metric.timestamp.strftime("%Y-%m-%d")

            try:
                metric_value = (
                    metric.value
                    if isinstance(metric.value, dict)
                    else json.loads(metric.value)
                )

                if metric.metric_type == "issues_by_type":
                    # Initialize counters for this date if not exists
                    if date_str not in jira_data["stories"]:
                        jira_data["stories"][date_str] = 0
                    if date_str not in jira_data["bugs"]:
                        jira_data["bugs"][date_str] = 0

                    # Count stories and bugs
                    jira_data["stories"][date_str] = metric_value.get(
                        "by_type", {}
                    ).get("Story", 0)
                    jira_data["bugs"][date_str] = metric_value.get("by_type", {}).get(
                        "Bug", 0
                    )

                elif metric.metric_type == "story_points_completed":
                    if date_str not in jira_data["points"]:
                        jira_data["points"][date_str] = 0

                    # Sum up story points for the day
                    jira_data["points"][date_str] = metric_value.get("points", 0)

            except Exception as e:
                print(f"Error processing metric: {e}")
                continue

        # Process GitHub data
        github_data = {"commits": {}, "prs": {}}

        for metric in github_metrics:
            date_str = metric.timestamp.strftime("%Y-%m-%d")

            try:
                metric_value = (
                    metric.value
                    if isinstance(metric.value, dict)
                    else json.loads(metric.value)
                )

                if metric.metric_type == "commits":
                    if date_str not in github_data["commits"]:
                        github_data["commits"][date_str] = 0

                    # Count commits for the day
                    github_data["commits"][date_str] = metric_value.get(
                        "total_commits", 0
                    )

                elif metric.metric_type == "pull_requests":
                    if date_str not in github_data["prs"]:
                        github_data["prs"][date_str] = 0

                    # Count PRs for the day
                    github_data["prs"][date_str] = metric_value.get("total_prs", 0)

            except Exception as e:
                print(f"Error processing metric: {e}")
                continue

        return jsonify({"jira": jira_data, "github": github_data})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@main_bp.route("/summary")
def summary():
    """Summary page showing key metrics and sprint progress"""
    selected_team_id = session.get("selected_team_id")
    if not selected_team_id:
        flash("Please select a team first.", "warning")
        return redirect(url_for("main.teams"))

    team = Team.query.get_or_404(selected_team_id)

    try:
        # Get the last 30 days of data for sprint progress
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=30)

        # Fetch sprint progress data from database
        sprint_progress_metric = (
            Metric.query.filter(
                Metric.team_id == selected_team_id,
                Metric.source == "jira",
                Metric.metric_type == "sprint_progress",
                Metric.metric_name == "sprint_progress_comparison",
                Metric.timestamp >= start_date,
            )
            .order_by(Metric.timestamp.desc())
            .first()
        )

        # Fetch GitHub commits data from database
        github_metrics = (
            Metric.query.filter(
                Metric.team_id == selected_team_id,
                Metric.source == "github",
                Metric.metric_type == "commits",
                Metric.timestamp >= start_date,
            )
            .order_by(Metric.timestamp)
            .all()
        )

        return render_template(
            "summary.html",
            team=team,
            sprint_progress=sprint_progress_metric,
            github_metrics=github_metrics,
        )

    except Exception as e:
        logger.error(f"Error loading summary: {e}")

        flash(f"Error loading summary: {str(e)}", "error")
        return redirect(url_for("main.index"))


@main_bp.route("/api/refresh-metrics", methods=["POST"])
def refresh_metrics():
    """
    Refresh all metrics for all teams
    ---
    responses:
      200:
        description: Refresh started
        schema:
          type: object
    """
    try:
        data = request.get_json()
        team_id = data.get("team_id")
        days = data.get("days", 30)

        if not team_id:
            return jsonify({
                "success": False,
                "message": "Team ID is required"
            }), 400

        # Get selected repositories
        repositories = Repository.query.filter_by(
            team_id=team_id, selected=True
        ).all()

        if not repositories:
            return jsonify({
                "success": False,
                "message": "No repositories selected for tracking"
            }), 400

        # Refresh metrics for each repository
        for repo in repositories:
            # Refresh GitHub metrics
            github_service = GitHubService(team_id=team_id)
            github_service.refresh_repository_metrics(repo.id)

            # Refresh Sonar metrics if configured
            sonar_config = Configuration.query.filter_by(
                team_id=team_id, tool_name="sonar"
            ).first()
            if sonar_config:
                sonar_service = SonarService(team_id=team_id)
                sonar_service.refresh_repository_metrics(repo.id)

        # Refresh Jira metrics if configured
        jira_config = Configuration.query.filter_by(
            team_id=team_id, tool_name="jira"
        ).first()
        if jira_config:
            jira_service = JiraService(team_id=team_id)
            jira_service.refresh_team_metrics()

        return jsonify({
            "success": True,
            "message": "Metrics refreshed successfully"
        })

    except Exception as e:
        print(f"❌ Error refreshing metrics: {e}")
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


@main_bp.route("/api/repository-metrics/<int:team_id>")
def repository_metrics(team_id):
    """
    Get repository metrics for a team
    ---
    parameters:
      - name: team_id
        in: path
        type: integer
        required: true
        description: ID of the team
    responses:
      200:
        description: Repository metrics
        schema:
          type: object
    """
    try:
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        # Get selected repositories for the team with pagination
        repositories = Repository.query.filter_by(team_id=team_id, selected=True)\
            .paginate(page=page, per_page=per_page, error_out=False)
        
        metrics_data = []
        for repo in repositories.items:
            # Get the latest metrics for each repository
            repo_data = {
                'repository_name': repo.name,
                'repository_url': repo.url,
                'total_commits': 0,
                'total_prs': 0,
                'open_prs': 0,
                'merged_prs': 0,
                'avg_pr_time': 0,
                'total_contributors': 0,
                'languages': [],
                'last_activity': None
            }
            
            # Get commit metrics
            commits = GitHubCommit.query.filter_by(repo_id=repo.id).all()
            repo_data['total_commits'] = len(commits)
            if commits:
                repo_data['last_activity'] = max(commit.commit_date for commit in commits)
            
            # Get PR metrics
            prs = GitHubPullRequest.query.filter_by(repo_id=repo.id).all()
            repo_data['total_prs'] = len(prs)
            repo_data['open_prs'] = len([pr for pr in prs if pr.state == 'open'])
            repo_data['merged_prs'] = len([pr for pr in prs if pr.merged_at is not None])
            
            # Calculate average PR time (for merged PRs)
            merged_prs = [pr for pr in prs if pr.merged_at is not None]
            if merged_prs:
                total_time = sum((pr.merged_at - pr.created_at).total_seconds() / 3600 for pr in merged_prs)
                repo_data['avg_pr_time'] = round(total_time / len(merged_prs), 2)
            
            # Get unique contributors
            contributors = set()
            contributors.update(commit.author_name for commit in commits if commit.author_name)
            contributors.update(pr.author_name for pr in prs if pr.author_name)
            repo_data['total_contributors'] = len(contributors)
            
            # Get language distribution
            languages = GitHubLanguage.query.filter_by(repo_id=repo.id).all()
            repo_data['languages'] = [
                {
                    'name': lang.language_name,
                    'percentage': float(lang.percentage) if lang.percentage else 0
                }
                for lang in languages
            ]
            
            metrics_data.append(repo_data)
        
        return jsonify({
            'success': True,
            'data': metrics_data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': repositories.total,
                'pages': repositories.pages,
                'has_next': repositories.has_next,
                'has_prev': repositories.has_prev
            }
        })
        
    except Exception as e:
        print(f"Error fetching repository metrics: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
      


def should_disable_metrics_dashboard(team):
    """
    Returns True if the team was created after the last completed batch job (status='completed'),
    or if any configuration for the team was updated after the last completed batch job end_time.
    """
    from github_model import BatchJobAudit, Configuration
    last_completed_batch = BatchJobAudit.query.filter_by(status='completed').order_by(BatchJobAudit.end_time.desc()).first()
    if not last_completed_batch or not last_completed_batch.end_time:
        return True  # No completed batch jobs yet
    if team.created_at > last_completed_batch.end_time:
        return True  # Team created after last batch
    # Check if any configuration was updated after the last batch end_time
    config_updated = Configuration.query.filter(
        Configuration.team_id == team.id,
        Configuration.updated_at > last_completed_batch.end_time
    ).first()
    if config_updated:
        return True
    return False


@main_bp.route("/export/jira-metrics-pdf")
def export_jira_metrics_pdf():
    try:
        selected_team_id = session.get("selected_team_id")
        if not selected_team_id:
            flash("No team selected for export.", "error")
            return redirect(url_for("main.metrics"))

        # Fetch Jira metrics (reuse logic from metrics route)
        jira_bug_classification = JiraBugClassification.query.filter_by(team_id=selected_team_id).all()
        jira_issues_by_type = JiraIssuesByType.query.filter_by(team_id=selected_team_id).all()
        jira_sprint_completion_rates = JiraSprintCompletionRate.query.filter_by(team_id=selected_team_id).order_by(JiraSprintCompletionRate.sprint_name.asc()).all()
        jira_burndowns = JiraBurndown.query.filter_by(team_id=selected_team_id).order_by(JiraBurndown.day.asc()).all()
        jira_velocities = JiraVelocity.query.filter_by(team_id=selected_team_id).order_by(JiraVelocity.sprint_name.asc()).all()
        jira_sprint_progress = JiraSprintProgress.query.filter_by(team_id=selected_team_id).order_by(JiraSprintProgress.sprint_name.asc(), JiraSprintProgress.date.asc()).all()
        jira_developer_details = JiraDeveloperDetails.query.filter_by(team_id=selected_team_id).all()
        latest_cs_issues_timestamp = db.session.query(JiraCustomerSupportIssues.timestamp).filter_by(team_id=selected_team_id).order_by(JiraCustomerSupportIssues.timestamp.desc()).first()
        jira_customer_support_issues = []
        if latest_cs_issues_timestamp:
            jira_customer_support_issues = JiraCustomerSupportIssues.query.filter_by(team_id=selected_team_id, timestamp=latest_cs_issues_timestamp[0]).all()
        jira_release_details = JiraReleaseDetails.query.filter_by(team_id=selected_team_id).all()
        jira_issue_cycle_times = JiraIssueCycleTime.query.filter_by(team_id=selected_team_id).all()

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()
        team = Team.query.get(selected_team_id)
        elements.append(Paragraph("Jira Metrics Report", styles['Title']))
        if team:
            elements.append(Paragraph(f"Team: {team.name}", styles['Heading3']))
        elements.append(Paragraph(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
        elements.append(Spacer(1, 12))

        def add_table(title, data, col_widths=None, style_overrides=None):
            elements.append(Paragraph(title, styles['Heading2']))
            t = Table(data, colWidths=col_widths)
            base_style = [
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ]
            if style_overrides:
                base_style.extend(style_overrides)
            t.setStyle(TableStyle(base_style))
            elements.append(t)
            elements.append(Spacer(1, 12))

        # Sprint Completion Rates
        if jira_sprint_completion_rates:
            data = [["Sprint", "Total Issues", "Completed Issues", "Completion Rate (%)"]]
            for row in jira_sprint_completion_rates:
                data.append([
                    row.sprint_name,
                    row.total_issues,
                    row.completed_issues,
                    f"{getattr(row, 'completion_rate', 0):.1f}"
                ])
            add_table("Sprint Completion Rates", data)

        # Velocity
        if jira_velocities:
            data = [["Sprint", "Completed Story Points"]]
            for row in jira_velocities:
                data.append([row.sprint_name, row.completed_story_points])
            add_table("Sprint Velocity", data)

        # Developer Details
        if jira_developer_details:
            data = [["Sprint", "Developer", "Stories Completed", "Stories Open", "Story Points Completed", "Story Points Remaining"]]
            for row in jira_developer_details:
                data.append([
                    getattr(row, 'sprint_name', ''),
                    row.developer_name,
                    row.stories_completed or 0,
                    row.stories_open or 0,
                    row.story_points_completed or 0,
                    row.story_points_remaining or 0
                ])
            # Use a smaller font size for this table
            add_table("Developer Details", data, style_overrides=[('FONTSIZE', (0, 0), (-1, -1), 7)])

        # Issues by Type
        if jira_issues_by_type:
            data = [["Type", "Completed", "To Do", "In Progress", "Total"]]
            for row in jira_issues_by_type:
                data.append([
                    row.issue_type,
                    row.completed,
                    row.open,
                    row.in_progress,
                    row.total
                ])
            add_table("Issues by Type", data)

        # Customer Support Issues
        if jira_customer_support_issues:
            data = [["Sprint", "Severity", "Completed", "To Do", "In Progress", "Total"]]
            for row in jira_customer_support_issues:
                data.append([
                    row.sprint_name,
                    row.severity,
                    row.completed,
                    row.open,
                    row.in_progress,
                    row.total
                ])
            add_table("Customer Support Issues", data)

        # Release Details
        if jira_release_details:
            data = [["Release Name", "Stories Completed", "Stories Open", "Story Points Completed", "Story Points Remaining"]]
            for row in jira_release_details:
                data.append([
                    row.release_name,
                    row.stories_completed,
                    row.stories_open,
                    row.story_points_completed,
                    row.story_points_remaining
                ])
            add_table("Release Details", data)

        # Issue Cycle Times
        if jira_issue_cycle_times:
            data = [["Issue Type", "Average Cycle Time (days)"]]
            for row in jira_issue_cycle_times:
                data.append([
                    row.issue_type,
                    row.average_cycle_time
                ])
            add_table("Issue Cycle Times", data)

        doc.build(elements)
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name="jira_metrics_report.pdf", mimetype="application/pdf")
    except Exception as e:
        print(f"Error exporting Jira metrics to PDF: {e}")
        flash(f"Error exporting Jira metrics: {str(e)}", "error")
        return redirect(url_for("main.metrics"))


def save_team_config(team_id, tool_name, url, token, username=None, project_key=None):
    config = Configuration.query.filter_by(team_id=team_id, tool_name=tool_name).first()
    if config:
        # Update existing config
        config.url = url
        config.api_token = token
        config.username = username
        config.project_key = project_key
        config.updated_at = datetime.utcnow()
    else:
        # Create new config
        config = Configuration(
            team_id=team_id,
            tool_name=tool_name,
            url=url,
            api_token=token,
            username=username,
            project_key=project_key
        )
        db.session.add(config)
    db.session.commit()


def is_user_allowed(email):
    # Load allowed users from config/allowed_users.json
    with open('config/allowed_users.json') as f:
        allowed = json.load(f)
    return email.lower() in [e.lower() for e in allowed['allowed_emails']]


def after_sso_login(user_info):
    email = user_info['email']
    name = user_info.get('name', '')

    if not is_user_allowed(email):
        return "Access Denied", 403

    # Create or update user in DB
    user = User.query.filter_by(email=email).first()
    if not user:
        user = User(email=email, name=name)
        db.session.add(user)
    user.last_login = datetime.utcnow()
    db.session.commit()

    # Only allow access to teams owned by this user
    # teams = Team.query.filter_by(user_id=user.id).all()
    # ... set session, etc. ...

@app.route('/timescaledb_dashboard')
def timescaledb_dashboard():
    return render_template('timescaledb_dashboard.html')

@app.route('/api/timescaledb-metrics')
def timescaledb_metrics():
    time_range = request.args.get('time_range', '30d')
    repo_filter = request.args.get('repo_filter', '')
    activity_type = request.args.get('activity_type', 'all')

    where_clauses = ["commit_date >= NOW() - INTERVAL :time_range"]
    params = {"time_range": time_range}

    if repo_filter:
        where_clauses.append("repository_name ILIKE :repo_filter")
        params["repo_filter"] = f"%{repo_filter}%"

    if activity_type == "commit":
        pass
    elif activity_type == "pr":
        where_clauses.append("pr_number IS NOT NULL")
    elif activity_type == "review":
        where_clauses.append("reviewer_name IS NOT NULL")
    elif activity_type == "contributor":
        where_clauses.append("author_name IS NOT NULL")

    where_sql = " AND ".join(where_clauses)

    sql = text(f'''
        SELECT
            COUNT(*) AS total_commits,
            COUNT(DISTINCT author_name) AS unique_contributors,
            COUNT(DISTINCT repository_name) AS repo_count,
            MIN(commit_date) AS first_commit,
            MAX(commit_date) AS last_commit
        FROM github_commits
        WHERE {where_sql}
    ''')
    result = db.session.execute(sql, params).fetchone()

    # Placeholder values for hypertable_size, chunk_count, avg_commits_per_day
    metrics = dict(result) if result else {}
    metrics['hypertable_size'] = 'N/A'
    metrics['chunk_count'] = 'N/A'
    metrics['avg_commits_per_day'] = 'N/A'

    # Commits over time (daily buckets)
    sql_time = text(f'''
        SELECT
            date_trunc('day', commit_date) AS day,
            COUNT(*) AS commits
        FROM github_commits
        WHERE {where_sql}
        GROUP BY day
        ORDER BY day
    ''')
    time_buckets = db.session.execute(sql_time, params).fetchall()
    commits_over_time = [{"day": str(row.day), "commits": row.commits} for row in time_buckets]

    # Commits by repository
    sql_repo = text(f'''
        SELECT
            repository_name,
            COUNT(*) AS commits
        FROM github_commits
        WHERE {where_sql}
        GROUP BY repository_name
        ORDER BY commits DESC
    ''')
    repo_buckets = db.session.execute(sql_repo, params).fetchall()
    commits_by_repo = [{"repo": row.repository_name, "commits": row.commits} for row in repo_buckets]

    return jsonify({
        "success": True,
        "metrics": metrics,
        "commits_over_time": commits_over_time,
        "commits_by_repo": commits_by_repo
    })
