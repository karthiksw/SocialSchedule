import requests
import json
from datetime import datetime, timedelta
from database_new import db
from github_model import Metric


class JiraService:
    def __init__(self, jira_url, username, api_token):
        # Extract base URL and project key from the configured URL
        self.project_key = self._extract_project_key(jira_url)
        self.base_url = self._extract_base_url(jira_url)
        self.username = username
        self.api_token = api_token

        # Set up authentication headers
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        # IBM Jira enterprise authentication - try multiple methods
        import base64

        # Method 1: Basic auth with token as username (most common for IBM)
        credentials = base64.b64encode(
            f"{username}:{api_token}".encode()).decode()
        self.headers["Authorization"] = f"Basic {credentials}"

        # Add IBM-specific headers for enterprise authentication
        self.headers.update(
            {
                "X-Atlassian-Token": "no-check",
                "X-Requested-With": "XMLHttpRequest",
                "User-Agent": "Performance-Insights-App/1.0",
            }
        )

        # Add IBM-specific headers if needed
        if self.base_url and "ibm.com" in self.base_url:
            self.headers["X-Atlassian-Token"] = "no-check"

    def _extract_base_url(self, jira_url):
        """Extract base URL from configured Jira URL"""
        if "/browse/" in jira_url:
            # URL like https://jsw.ibm.com/browse/ICAPML
            return jira_url.split("/browse/")[0]
        elif "/projects/" in jira_url:
            # URL like https://jsw.ibm.com/projects/ICA1
            return jira_url.split("/projects/")[0]
        else:
            # Assume it's already a base URL
            return jira_url.rstrip("/")

    def _extract_project_key(self, jira_url):
        """Extract project key from configured Jira URL"""
        if "/browse/" in jira_url:
            # URL like https://jsw.ibm.com/browse/ICAPML
            return jira_url.split("/browse/")[-1].split("/")[0]
        elif "/projects/" in jira_url:
            # URL like https://jsw.ibm.com/projects/ICA1
            return jira_url.split("/projects/")[-1].split("/")[0]
        else:
            # If no project key found, return None
            return None

    def fetch_metrics(self, team_id):
        """Fetch Jira metrics for a team"""
        print(f"=== JIRA SERVICE STARTED for team {team_id} ===")
        print(f"Base URL: {self.base_url}")
        print(f"Project Key: {self.project_key}")
        print(f"Token available: {'Yes' if self.api_token else 'No'}")

        try:
            # Fetch issues by type
            print("Starting issues by type fetch...")
            self._fetch_issues_by_type(team_id)

            # Fetch open vs closed trends
            print("Starting open/closed trends fetch...")
            self._fetch_open_closed_trends(team_id)

            # Fetch bug classification (internal vs user reported)
            print("Starting bug classification fetch...")
            self._fetch_bug_classification(team_id)

            # Fetch story points per developer
            print("Starting story points per developer fetch...")
            self._fetch_story_points_per_developer(team_id)

            # Fetch sprint assignments
            print("Starting sprint assignments fetch...")
            self._fetch_sprint_assignments(team_id)

            # New metrics
            self._fetch_sprint_completion_rate(team_id)
            self._fetch_issue_cycle_time(team_id)
            self._fetch_burndown_data(team_id)
            self._fetch_sprint_velocity(team_id)
            self._fetch_sprint_progress_comparison(team_id)

            print("=== JIRA SERVICE COMPLETED ===")

        except Exception as e:
            print(f"JIRA SERVICE ERROR: {str(e)}")
            raise Exception(f"Failed to fetch Jira metrics: {str(e)}")

    def _fetch_issues_by_type(self, team_id):
        """Fetch total issues by type (Story, Improvement, Bug) with status breakdown"""
        try:
            print(f"Fetching Jira issues by type for team {team_id}")

            # Define base issue types to query
            base_issue_types = ["Story", "Improvement", "Bug"]
            issues_data = {
                "total_issues": 0,
                "by_type": {
                    "Story": {"completed": 0, "open": 0, "in_progress": 0, "total": 0},
                    "Improvement": {
                        "completed": 0,
                        "open": 0,
                        "in_progress": 0,
                        "total": 0,
                    },
                    "Bug": {"completed": 0, "open": 0, "in_progress": 0, "total": 0},
                    "Tech Debts": {
                        "completed": 0,
                        "open": 0,
                        "in_progress": 0,
                        "total": 0,
                    },
                    "Pre-existing Bugs": {
                        "completed": 0,
                        "open": 0,
                        "in_progress": 0,
                        "total": 0,
                    },
                },
            }

            # Iterate through each issue type
            for issue_type in base_issue_types:
                try:
                    # Query for all issues of this type
                    jql = f'issuetype = "{issue_type}" and sprint in openSprints()'
                    if self.project_key:
                        jql = f'project = "{self.project_key}" AND {jql}'

                    print(f"Executing JQL: {jql}")
                    result = self._search_issues(
                        jql, fields=["key", "labels", "issuetype", "status"]
                    )

                    issues = result.get("issues", []) if result else []
                    for issue in issues:
                        fields = issue.get("fields", {})
                        labels = [label.lower()
                                  for label in fields.get("labels", [])]
                        status = fields.get(
                            "status", {}).get(
                            "name", "").lower()

                        # Determine status category
                        if status in [
                            "done",
                            "ready to deploy",
                            "completed",
                                "closed"]:
                            status_key = "completed"
                        elif status in ["open", "to do", "backlog"]:
                            status_key = "open"
                        else:
                            status_key = "in_progress"

                        # Check if it's a Tech Debt
                        if "tech-debt" in labels and issue_type == "Story":
                            issues_data["by_type"]["Tech Debts"][status_key] += 1
                            issues_data["by_type"]["Tech Debts"]["total"] += 1
                        # Check if it's a Pre-existing Bug
                        elif issue_type == "Bug" and "pre-existing-bug" in labels:
                            issues_data["by_type"]["Pre-existing Bugs"][status_key] += 1
                            issues_data["by_type"]["Pre-existing Bugs"]["total"] += 1
                        else:
                            issues_data["by_type"][issue_type][status_key] += 1
                            issues_data["by_type"][issue_type]["total"] += 1

                        issues_data["total_issues"] += 1

                    print(
                        f"Processed {
                            len(issues)} issues of type {issue_type}")
                except Exception as e:
                    print(f"Error fetching {issue_type} issues: {e}")
                    issues_data["by_type"][issue_type] = {
                        "completed": 0,
                        "open": 0,
                        "in_progress": 0,
                        "total": 0,
                    }

            # Store the metric
            metric = Metric(
                team_id=team_id,
                source="jira",
                metric_type="issues_by_type",
                metric_name="total_issues_by_type",
                value=json.dumps(issues_data),
                timestamp=datetime.utcnow(),
            )
            db.session.add(metric)
            db.session.commit()

            print(f"Stored issues by type data: {issues_data}")

        except Exception as e:
            print(f"Error in _fetch_issues_by_type: {e}")
            raise

    def _fetch_open_closed_trends(self, team_id):
        """Fetch open vs closed trends for last 6 months"""
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=180)  # 6 months

            # Get monthly data
            trends_data = {
                "months": [],
                "open_issues": [],
                "closed_issues": []}

            current_date = start_date
            while current_date <= end_date:
                month_str = current_date.strftime("%Y-%m")
                trends_data["months"].append(month_str)

                # Count open issues for this month
                open_jql = f'project = "{
                    self.project_key}" AND status in ("Open", "In Progress", "To Do") AND created <= "{
                    current_date.strftime("%Y-%m-%d")}"'
                open_issues = self._search_issues(open_jql)["issues"]
                trends_data["open_issues"].append(len(open_issues))

                # Count closed issues for this month
                closed_jql = f'project = "{
                    self.project_key}" AND status in ("Done", "Ready to Deploy", "Closed", "Resolved") AND resolved >= "{
                    current_date.strftime("%Y-%m-%d")}" AND resolved < "{
                    (
                        current_date +
                        timedelta(
                            days=32)).strftime("%Y-%m-%d")}"'
                closed_issues = self._search_issues(closed_jql)["issues"]
                trends_data["closed_issues"].append(len(closed_issues))

                # Move to next month
                if current_date.month == 12:
                    current_date = current_date.replace(
                        year=current_date.year + 1, month=1
                    )
                else:
                    current_date = current_date.replace(
                        month=current_date.month + 1)

            # Save metrics
            metric = Metric(
                team_id=team_id,
                source="jira",
                metric_type="open_closed_trends",
                metric_name="open_closed_trends",
                value=json.dumps(trends_data),
                timestamp=datetime.utcnow(),
            )
            db.session.add(metric)
            db.session.commit()

        except Exception as e:
            print(f"Error fetching open/closed trends: {str(e)}")

    def _fetch_bug_classification(self, team_id):
        """Fetch internal vs user reported bugs based on Customer-Support label"""
        try:
            # User Req bugs (with Customer-Support label)
            if self.project_key:
                user_jql = f'project = "{
                    self.project_key}" AND sprint in openSprints() AND issuetype = Bug AND labels in (Customer-Support) and (labels not in (pre-existing-bug) or labels is EMPTY)'
                internal_jql = f'project = "{
                    self.project_key}" AND sprint in openSprints() AND issuetype = Bug AND (labels not in (Customer-Support) or labels is EMPTY) and (labels not in (pre-existing-bug) or labels is EMPTY)'
            else:
                user_jql = "sprint in openSprints() AND issuetype = Bug AND labels in (Customer-Support) and (labels not in (pre-existing-bug) or labels is EMPTY)"
                internal_jql = "sprint in openSprints() AND issuetype = Bug AND (labels not in (Customer-Support) or labels is EMPTY) and (labels not in (pre-existing-bug) or labels is EMPTY)"

            internal_bugs = self._search_issues(internal_jql)["issues"]
            user_bugs = self._search_issues(user_jql)["issues"]

            bug_data = {
                "internal_bugs": len(internal_bugs),
                "user_reported_bugs": len(user_bugs),
                "total_bugs": len(internal_bugs) + len(user_bugs),
            }

            # Save metrics
            metric = Metric(
                team_id=team_id,
                source="jira",
                metric_type="bug_classification",
                metric_name="bug_classification",
                value=json.dumps(bug_data),
                timestamp=datetime.utcnow(),
            )
            db.session.add(metric)
            db.session.commit()

        except Exception as e:
            print(f"Error fetching bug classification: {str(e)}")

    def _fetch_story_points_per_developer(self, team_id):
        """Fetch story points per developer per release completed"""
        try:
            # Get completed stories
            if self.project_key:
                jql = f'project = "{
                    self.project_key}" AND (status in ("Done", "Ready to Deploy") AND "Story Points" is not EMPTY)'
            else:
                jql = 'status in ("Done", "Ready to Deploy") AND "Story Points" is not EMPTY'
            result = self._search_issues(
                jql, fields=["assignee", "customfield_10106", "fixVersions"]
            )
            completed_stories = result["issues"]

            developer_points = {}

            for issue in completed_stories:
                assignee = issue.get("fields", {}).get("assignee")
                story_points = issue.get("fields", {}).get(
                    "customfield_10106"
                )  # Common story points field
                fix_versions = issue.get("fields", {}).get("fixVersions", [])

                if assignee and story_points:
                    developer_name = assignee.get("displayName", "Unknown")

                    if developer_name not in developer_points:
                        developer_points[developer_name] = {
                            "total_points": 0,
                            "by_release": {},
                        }

                    developer_points[developer_name]["total_points"] += story_points

                    # Group by release
                    for version in fix_versions:
                        version_name = version.get("name", "No Release")
                        if (
                                version_name not in developer_points[developer_name]["by_release"]):
                            developer_points[developer_name]["by_release"][
                                version_name
                            ] = 0
                        developer_points[developer_name]["by_release"][
                            version_name
                        ] += story_points

            # Save metrics
            metric = Metric(
                team_id=team_id,
                source="jira",
                metric_type="story_points_completed",
                metric_name="story_points_per_developer",
                value=json.dumps(developer_points),
                timestamp=datetime.utcnow(),
            )
            db.session.add(metric)
            db.session.commit()

        except Exception as e:
            print(f"Error fetching story points per developer: {str(e)}")

    def _fetch_sprint_assignments(self, team_id):
        """Fetch story points assigned per sprint per developer"""
        try:
            # Get in-progress stories
            if self.project_key:
                jql = f'project = "{
                    self.project_key}" AND (status != Done AND "Story Points" is not EMPTY)'
            else:
                jql = 'status != Done AND "Story Points" is not EMPTY'
            result = self._search_issues(
                jql,
                fields=[
                    "assignee",
                    "customfield_10106",
                    "customfield_10104"])
            in_progress_stories = result["issues"]

            sprint_assignments = {}

            for issue in in_progress_stories:
                assignee = issue.get("fields", {}).get("assignee")
                story_points = issue.get("fields", {}).get("customfield_10106")
                sprint_field = issue.get("fields", {}).get(
                    "customfield_10104", {}
                )  # This might vary based on Jira configuration

                if assignee and story_points:
                    developer_name = assignee.get("displayName", "Unknown")
                    sprint_name = (
                        "Current Sprint"  # Default if sprint info not available
                    )

                    if sprint_field:
                        # Extract sprint name from sprint field (format varies)
                        if isinstance(sprint_field, list) and sprint_field:
                            temp = sprint_field[0].split(",")
                            for i in temp:
                                if "name" in i:
                                    sprint_name = i.split("=")[1]
                                    break
                        elif isinstance(sprint_field, dict):
                            sprint_name = sprint_field.get(
                                "name", "Current Sprint")

                    if sprint_name not in sprint_assignments:
                        sprint_assignments[sprint_name] = {}

                    if developer_name not in sprint_assignments[sprint_name]:
                        sprint_assignments[sprint_name][developer_name] = 0

                    sprint_assignments[sprint_name][developer_name] += story_points

            # Save metrics
            metric = Metric(
                team_id=team_id,
                source="jira",
                metric_type="story_points_assigned",
                metric_name="story_points_per_sprint",
                value=json.dumps(sprint_assignments),
                timestamp=datetime.utcnow(),
            )
            db.session.add(metric)
            db.session.commit()

        except Exception as e:
            print(f"Error fetching sprint assignments: {str(e)}")

    def _search_issues(self, jql, fields=None):
        """Search for issues using JQL with multiple authentication attempts"""
        api_url = f"{self.base_url}/rest/api/2/search"
        params = {
            "jql": jql,
            "maxResults": 1000,
            "fields": fields
            or [
                "summary",
                "status",
                "issuetype",
                "assignee",
                "labels",
                "fixVersion",
                "customfield_10020",
            ],
        }

        print(f"Jira API URL: {api_url}")
        print(f"JQL Query: {jql}")

        # Use standard Personal Access Token authentication
        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        try:
            print(f"Calling Jira API: {api_url}")
            # response = requests.post(api_url, headers=headers, json=payload, timeout=30)
            from requests.auth import HTTPBasicAuth

            response = requests.get(
                api_url,
                headers=headers,
                params=params,
                auth=HTTPBasicAuth(self.username, self.api_token),
            )
            if response.status_code == 200:
                result = response.json()
                print(
                    f"✓ Jira API success! Found {
                        result.get(
                            'total',
                            0)} issues")
                return result
            else:
                print(f"Jira API failed: {response.status_code}")
                print(f"Response: {response.text[:200]}")
                return None

        except Exception as e:
            print(f"Jira API error: {str(e)}")
            return None

    def _fetch_sprint_completion_rate(self, team_id):
        """Calculate % of issues completed vs. committed at sprint start"""
        try:
            # Get completed sprints
            jql = f'project = "{self.project_key}" and sprint in openSprints()'
            result = self._search_issues(
                jql, fields=["customfield_10104", "status"])

            if not result or "issues" not in result:
                print("No sprints found")
                return

            sprints_data = result["issues"]
            sprint_stats = {}
            total_completion_rate = 0
            sprint_count = 0

            for issue in sprints_data:
                sprint = issue.get("fields", {}).get("customfield_10104", {})
                status = issue.get("fields", {}).get("status", {}).get("name")

                if sprint:
                    temp = sprint[0].split(",")
                    for i in temp:
                        if "name" in i:
                            sprint_name = i.split("=")[1]
                            break
                    # sprint_name = sprint.get('name', 'Unknown Sprint')
                    if sprint_name not in sprint_stats:
                        sprint_stats[sprint_name] = {
                            "total": 0, "completed": 0}

                    sprint_stats[sprint_name]["total"] += 1
                    if status and status.lower() in [
                        "done",
                        "ready to deploy",
                        "completed",
                        "closed",
                    ]:
                        sprint_stats[sprint_name]["completed"] += 1

            # Calculate completion rates
            for sprint, stats in sprint_stats.items():
                if stats["total"] > 0:
                    completion_rate = (
                        stats["completed"] / stats["total"]) * 100
                    total_completion_rate += completion_rate
                    sprint_count += 1

            avg_completion_rate = (
                total_completion_rate / sprint_count if sprint_count > 0 else 0
            )

            # Store metric
            metric = Metric(
                team_id=team_id,
                source="jira",
                metric_type="sprint_completion_rate",
                metric_name="sprint_completion_rate",
                value=json.dumps(
                    {"average_rate": avg_completion_rate, "sprints": sprint_stats}
                ),
                timestamp=datetime.utcnow(),
            )
            db.session.add(metric)
            db.session.commit()

            print(f"Stored sprint completion rate data: {sprint_stats}")

        except Exception as e:
            print(f"Error fetching sprint completion rate: {str(e)}")

    def _fetch_issue_cycle_time(self, team_id):
        """Calculate time from issue creation to Done status"""
        try:
            jql = f'project = "{
                self.project_key}" AND status in ("Done", "Ready to Deploy")'
            result = self._search_issues(
                jql,
                fields=[
                    "created",
                    "resolutiondate",
                    "issuetype",
                    "labels"])

            if not result or "issues" not in result:
                print("No active cycle_times found")
                return

            completed_issues = result["issues"]

            cycle_times = {
                "story": [],
                "bug": [],
                "Tech Debts": [],
                "Pre-existing Bugs": [],
                "Improvement": [],
            }

            for issue in completed_issues:
                fields = issue.get("fields", {})
                created = fields.get("created")
                resolved = fields.get("resolutiondate")
                issue_type = fields.get(
                    "issuetype", {}).get(
                    "name", "").lower()
                labels = [
                    label.lower() for label in issue.get(
                        "fields", {}).get(
                        "labels", [])]

                if created and resolved:
                    created_date = datetime.strptime(
                        created, "%Y-%m-%dT%H:%M:%S.%f%z")
                    resolved_date = datetime.strptime(
                        resolved, "%Y-%m-%dT%H:%M:%S.%f%z"
                    )
                    cycle_time = (resolved_date - created_date).days

                    if "tech-debt" in labels:
                        cycle_times["Tech Debts"].append(cycle_time)
                    elif issue_type == "Bug" and "pre-existing bug" in labels:
                        cycle_times["Pre-existing Bugs"].append(cycle_time)
                    elif issue_type in cycle_times:
                        cycle_times[issue_type].append(cycle_time)

            # Calculate averages
            avg_cycle_times = {}
            for type_, times in cycle_times.items():
                avg_cycle_times[type_] = sum(
                    times) / len(times) if times else 0

            # Store metric
            metric = Metric(
                team_id=team_id,
                source="jira",
                metric_type="cycle_time",
                metric_name="issue_cycle_time",
                value=json.dumps(
                    {"average_cycle_times": avg_cycle_times, "raw_data": cycle_times}
                ),
                timestamp=datetime.utcnow(),
            )
            db.session.add(metric)
            db.session.commit()

        except Exception as e:
            print(f"Error fetching issue cycle time: {str(e)}")

    def _fetch_burndown_data(self, team_id):
        """Fetch remaining effort vs. timeline for active sprints"""
        try:
            jql = f'project = "{self.project_key}" AND sprint in openSprints()'
            result = self._search_issues(
                jql,
                fields=[
                    "customfield_10104",
                    "status",
                    "customfield_10106"])

            if not result or "issues" not in result:
                print("No active sprint issues found")
                return

            active_sprint_issues = result["issues"]
            sprint_data = {}

            for issue in active_sprint_issues:
                fields = issue.get("fields", {})
                sprint = fields.get("customfield_10104", {})
                status = fields.get("status", {}).get("name", "")
                story_points = fields.get(
                    "customfield_10106", 0)  # Story points field

                if sprint:
                    temp = sprint[0].split(",")
                    for i in temp:
                        if "name" in i:
                            sprint_name = i.split("=")[1]
                            break
                    # sprint_name = sprint.get('name', 'Current Sprint')
                    if sprint_name not in sprint_data:
                        sprint_data[sprint_name] = {
                            "total_points": 0,
                            "remaining_points": 0,
                            "completed_points": 0,
                        }

                    sprint_data[sprint_name]["total_points"] += story_points or 0
                    if status.lower() not in [
                        "done",
                        "ready to deploy",
                        "completed",
                        "closed",
                    ]:
                        sprint_data[sprint_name]["remaining_points"] += (
                            story_points or 0
                        )
                    else:
                        sprint_data[sprint_name]["completed_points"] += (
                            story_points or 0
                        )

            # Store metric
            metric = Metric(
                team_id=team_id,
                source="jira",
                metric_type="burndown",
                metric_name="sprint_burndown",
                value=json.dumps(sprint_data),
                timestamp=datetime.utcnow(),
            )
            db.session.add(metric)
            db.session.commit()

            print(f"Stored burndown data: {sprint_data}")

        except Exception as e:
            print(f"Error fetching burndown data: {str(e)}")
            raise

    def _fetch_sprint_velocity(self, team_id):
        """Calculate completed story points in one sprint"""
        try:
            jql = f'project = "{
                self.project_key}" AND sprint not in (openSprints(), futureSprints()) AND status in ("Done", "Ready to Deploy")'
            result = self._search_issues(
                jql, fields=["customfield_10104", "customfield_10106"]
            )

            if not result or "issues" not in result:
                print("No completed sprint issues found")
                return

            completed_sprint_issues = result["issues"]
            sprint_velocity = {}

            for issue in completed_sprint_issues:
                fields = issue.get("fields", {})
                sprint = fields.get("customfield_10104", {})
                story_points = fields.get("customfield_10106", 0)

                if sprint:
                    temp = sprint[0].split(",")
                    for i in temp:
                        if "name" in i:
                            sprint_name = i.split("=")[1]
                            break
                    # sprint_name = sprint.get('name', 'Unknown Sprint')
                    if sprint_name not in sprint_velocity:
                        sprint_velocity[sprint_name] = 0
                    sprint_velocity[sprint_name] += story_points or 0

            # Calculate average velocity
            velocities = list(sprint_velocity.values())
            avg_velocity = sum(velocities) / \
                len(velocities) if velocities else 0

            # Store metric
            metric = Metric(
                team_id=team_id,
                source="jira",
                metric_type="velocity",
                metric_name="sprint_velocity",
                value=json.dumps(
                    {
                        "average_velocity": avg_velocity,
                        "sprint_velocities": sprint_velocity,
                    }
                ),
                timestamp=datetime.utcnow(),
            )
            db.session.add(metric)
            db.session.commit()

            print(f"Stored sprint velocity data: {sprint_velocity}")

        except Exception as e:
            print(f"Error fetching sprint velocity: {str(e)}")

    def _fetch_sprint_progress_comparison(self, team_id):
        """Fetch daily story points completion data for the last 30 days"""
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=30)

            # Initialize data structure for daily progress
            progress_data = {
                "dates": [],
                "story_points": [],
                "stories_completed": [],
                "bugs_completed": [],
            }

            # Get all completed issues in the last 30 days
            if self.project_key:
                jql = f'project = "{
                    self.project_key}" AND status in ("Done", "Ready to Deploy") AND resolutiondate >= "{
                    start_date.strftime("%Y-%m-%d")}" AND resolutiondate <= "{
                    end_date.strftime("%Y-%m-%d")}"'
            else:
                jql = f'status in ("Done", "Ready to Deploy") AND resolutiondate >= "{
                    start_date.strftime("%Y-%m-%d")}" AND resolutiondate <= "{
                    end_date.strftime("%Y-%m-%d")}"'

            result = self._search_issues(
                jql,
                fields=[
                    "resolutiondate",
                    "issuetype",
                    "customfield_10106"])

            if not result or "issues" not in result:
                print("No completed issues found in the last 30 days")
                return

            # Initialize daily counters
            current_date = start_date
            while current_date <= end_date:
                date_str = current_date.strftime("%Y-%m-%d")
                progress_data["dates"].append(date_str)
                progress_data["story_points"].append(0)
                progress_data["stories_completed"].append(0)
                progress_data["bugs_completed"].append(0)
                current_date += timedelta(days=1)

            # Process completed issues
            for issue in result["issues"]:
                fields = issue.get("fields", {})
                resolution_date = fields.get("resolutiondate")
                issue_type = fields.get(
                    "issuetype", {}).get(
                    "name", "").lower()
                story_points = fields.get("customfield_10106", 0)

                if resolution_date:
                    # Convert resolution date to datetime
                    resolved_date = datetime.strptime(
                        resolution_date.split("T")[0], "%Y-%m-%d"
                    )
                    date_index = (resolved_date - start_date).days

                    if 0 <= date_index < len(progress_data["dates"]):
                        progress_data["story_points"][date_index] += story_points or 0
                        if issue_type == "story":
                            progress_data["stories_completed"][date_index] += 1
                        elif issue_type == "bug":
                            progress_data["bugs_completed"][date_index] += 1

            # Store metric
            metric = Metric(
                team_id=team_id,
                source="jira",
                metric_type="sprint_progress",
                metric_name="sprint_progress_comparison",
                value=json.dumps(progress_data),
                timestamp=datetime.utcnow(),
            )
            db.session.add(metric)
            db.session.commit()

            print(f"Stored sprint progress comparison data for the last 30 days")

        except Exception as e:
            print(f"Error fetching sprint progress comparison: {str(e)}")
