import requests
import json
from datetime import datetime, timedelta
from database_new import db
from models_new import JiraBugClassification, JiraIssuesByType, JiraOpenClosedTrend, JiraDeveloperDetails, JiraSprintCompletionRate, JiraBurndown, JiraVelocity, JiraSprintProgress, JiraCustomerSupportIssues, JiraReleaseDetails, JiraIssueCycleTime
import re
from dateutil import parser as date_parser

class JiraService:
    def __init__(self, jira_url, username, api_token):
        # Extract base URL and project key from the configured URL
        self.project_key = self._extract_project_key(jira_url)
        self.base_url = self._extract_base_url(jira_url)
        self.username = username
        self.api_token = api_token
        
        # Set up authentication headers
        self.headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        
        # IBM Jira enterprise authentication - try multiple methods
        import base64
        
        # Method 1: Basic auth with token as username (most common for IBM)
        credentials = base64.b64encode(f'{username}:{api_token}'.encode()).decode()
        self.headers['Authorization'] = f'Basic {credentials}'
        
        # Add IBM-specific headers for enterprise authentication
        self.headers.update({
            'X-Atlassian-Token': 'no-check',
            'X-Requested-With': 'XMLHttpRequest',
            'User-Agent': 'Performance-Insights-App/1.0'
        })
        
        # Add IBM-specific headers if needed
        if self.base_url and 'ibm.com' in self.base_url:
            self.headers['X-Atlassian-Token'] = 'no-check'
    
    def _extract_base_url(self, jira_url):
        """Extract base URL from configured Jira URL"""
        if '/browse/' in jira_url:
            # URL like https://jsw.ibm.com/browse/ICAPML
            return jira_url.split('/browse/')[0]
        elif '/projects/' in jira_url:
            # URL like https://jsw.ibm.com/projects/ICA1
            return jira_url.split('/projects/')[0]
        else:
            # Assume it's already a base URL
            return jira_url.rstrip('/')
    
    def _extract_project_key(self, jira_url):
        """Extract project key from configured Jira URL"""
        if '/browse/' in jira_url:
            # URL like https://jsw.ibm.com/browse/ICAPML
            return jira_url.split('/browse/')[-1].split('/')[0]
        elif '/projects/' in jira_url:
            # URL like https://jsw.ibm.com/projects/ICA1
            return jira_url.split('/projects/')[-1].split('/')[0]
        else:
            # If no project key found, return None
            return None
    
    def _clear_jira_data_for_team(self, team_id):
        """Clear all Jira-related tables for a given team_id before fetching new data."""
        db.session.query(JiraIssuesByType).filter_by(team_id=team_id).delete()
        db.session.query(JiraOpenClosedTrend).filter_by(team_id=team_id).delete()
        db.session.query(JiraBugClassification).filter_by(team_id=team_id).delete()
        db.session.query(JiraDeveloperDetails).filter_by(team_id=team_id).delete()
        db.session.query(JiraSprintCompletionRate).filter_by(team_id=team_id).delete()
        db.session.query(JiraBurndown).filter_by(team_id=team_id).delete()
        db.session.query(JiraVelocity).filter_by(team_id=team_id).delete()
        db.session.query(JiraSprintProgress).filter_by(team_id=team_id).delete()
        db.session.query(JiraCustomerSupportIssues).filter_by(team_id=team_id).delete()
        db.session.query(JiraReleaseDetails).filter_by(team_id=team_id).delete()
        db.session.query(JiraIssueCycleTime).filter_by(team_id=team_id).delete()
        db.session.commit()

    def fetch_metrics(self, team_id):
        """Fetch Jira metrics for a team"""
        print(f"=== JIRA SERVICE STARTED for team {team_id} ===")
        print(f"Base URL: {self.base_url}")
        print(f"Project Key: {self.project_key}")
        print(f"Token available: {'Yes' if self.api_token else 'No'}")
        
        try:
            # Clear all Jira data for this team before fetching new metrics
            self._clear_jira_data_for_team(team_id)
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
            # New metrics
            self._fetch_sprint_completion_rate(team_id)
            self._fetch_issue_cycle_time(team_id)
            self._fetch_burndown_data(team_id)
            self._fetch_sprint_velocity(team_id)
            self._fetch_sprint_progress_comparison(team_id)
            # Fetch release details for each open sprint
            print("Starting release details fetch...")
            self._fetch_release_details(team_id)
            # Fetch customer support issues for open sprints with reporter 'camdfp@us.ibm.com'
            print("Starting customer support issues fetch...")
            self._fetch_customer_support_issues(team_id)
            print("=== JIRA SERVICE COMPLETED ===")
        except Exception as e:
            print(f"JIRA SERVICE ERROR: {str(e)}")
            raise Exception(f"Failed to fetch Jira metrics: {str(e)}")
    
    def _fetch_issues_by_type(self, team_id):
        """Fetch total issues by type with status breakdown, allowing derived types from any issue type, for all sprint types"""
        try:
            print(f"Fetching Jira issues by type for team {team_id}")
            sprint_types = {
                'open': 'sprint in openSprints()',
                'closed': 'sprint not in (openSprints(),futureSprints())',
                'future': 'sprint in futureSprints()'
            }
            now = datetime.utcnow()
            for sprint_type, jql_sprint in sprint_types.items():
                issues_data = {
                    'total_issues': 0,
                    'by_type': {
                        'Story': {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0},
                        'Improvement': {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0},
                        'Bug': {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0},
                        'Tech Debts': {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0},
                        'Hotfix': {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0},
                        'Customer Support Issues': {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0},
                    }
                }
                jql = jql_sprint
                if self.project_key:
                    jql = f'project = "{self.project_key}" AND {jql_sprint}'
                print(f"Executing JQL for {sprint_type} sprints: {jql}")
                result = self._search_issues(jql, fields=['key', 'labels', 'issuetype', 'status', 'reporter'])
                issues = result.get('issues', []) if result else []
                print(f"Found {len(issues)} total issues in {sprint_type} sprints")
                for issue in issues:
                    fields = issue.get('fields', {})
                    labels = [label.lower() for label in fields.get('labels', [])]
                    status = fields.get('status', {}).get('name', '').lower()
                    reporter = fields.get('reporter', {}).get('emailAddress', '').lower()
                    issue_type = fields.get('issuetype', {}).get('name', '')
                    # Determine status category
                    if status in ['done', 'ready to deploy', 'completed', 'closed']:
                        status_key = 'completed'
                    elif status in ['open', 'to do', 'backlog']:
                        status_key = 'open'
                    else:
                        status_key = 'in_progress'
                    # Apply derived type logic first (these take precedence)
                    categorized = False
                    if reporter == 'camdfp@us.ibm.com':
                        issues_data['by_type']['Customer Support Issues'][status_key] += 1
                        issues_data['by_type']['Customer Support Issues']['total'] += 1
                        categorized = True
                    elif 'hotfix-prod' in labels:
                        issues_data['by_type']['Hotfix'][status_key] += 1
                        issues_data['by_type']['Hotfix']['total'] += 1
                        categorized = True
                    elif 'tech-debt' in labels:
                        issues_data['by_type']['Tech Debts'][status_key] += 1
                        issues_data['by_type']['Tech Debts']['total'] += 1
                        categorized = True
                    if not categorized:
                        if issue_type in issues_data['by_type']:
                            issues_data['by_type'][issue_type][status_key] += 1
                            issues_data['by_type'][issue_type]['total'] += 1
                        else:
                            print(f"Unknown issue type: {issue_type}")
                    issues_data['total_issues'] += 1
                print(f"Processed {len(issues)} total issues for {sprint_type} sprints")
                # Save normalized rows for each type and sprint_type
                for type_name, counts in issues_data['by_type'].items():
                    row = JiraIssuesByType(
                        team_id=team_id,
                        issue_type=type_name,
                        completed=counts['completed'],
                        open=counts['open'],
                        in_progress=counts['in_progress'],
                        total=counts['total'],
                        sprint_type=sprint_type,
                        timestamp=now
                    )
                    db.session.add(row)
            db.session.commit()
            print(f"Stored issues by type data in normalized table for all sprint types.")
        except Exception as e:
            print(f"Error in _fetch_issues_by_type: {e}")
            raise
    
    def _fetch_open_closed_trends(self, team_id):
        """Fetch opened vs resolved trends for last 6 months"""
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=180)  # 6 months
            trends_data = {
                'months': [],
                'opened_issues': [],
                'resolved_issues': []
            }
            current_date = start_date
            while current_date <= end_date:
                month_str = current_date.strftime('%Y-%m')
                trends_data['months'].append(month_str)
                # Count issues created in this month
                opened_jql = f'project = "{self.project_key}" AND created >= "{current_date.strftime("%Y-%m-%d")}" AND created < "{(current_date + timedelta(days=32)).strftime("%Y-%m-%d")}"'
                opened_issues = self._search_issues(opened_jql)['issues']
                trends_data['opened_issues'].append(len(opened_issues))
                # Count issues resolved in this month
                resolved_jql = f'project = "{self.project_key}" AND resolved >= "{current_date.strftime("%Y-%m-%d")}" AND resolved < "{(current_date + timedelta(days=32)).strftime("%Y-%m-%d")}"'
                resolved_issues = self._search_issues(resolved_jql)['issues']
                trends_data['resolved_issues'].append(len(resolved_issues))
                # Save normalized row for this month
                existing = JiraOpenClosedTrend.query.filter_by(team_id=team_id, month=month_str).first()
                if existing:
                    existing.open_issues = len(opened_issues)
                    existing.closed_issues = len(resolved_issues)
                    existing.timestamp = datetime.utcnow()
                else:
                    row = JiraOpenClosedTrend(
                        team_id=team_id,
                        month=month_str,
                        open_issues=len(opened_issues),
                        closed_issues=len(resolved_issues),
                        timestamp=datetime.utcnow()
                    )
                    db.session.add(row)
                # Move to next month
                if current_date.month == 12:
                    current_date = current_date.replace(year=current_date.year + 1, month=1)
                else:
                    current_date = current_date.replace(month=current_date.month + 1)
            db.session.commit()
        except Exception as e:
            print(f"Error fetching open/closed trends: {str(e)}")
    
    def _fetch_bug_classification(self, team_id):
        """Fetch internal vs user reported bugs based on Customer-Support label"""
        try:
            # User Req bugs (with Customer-Support label)
            if self.project_key:
                user_jql = f'project = "{self.project_key}" AND sprint in openSprints() AND issuetype = Bug AND labels in (Customer-Support) and (labels not in (pre-existing-bug) or labels is EMPTY)'
                internal_jql = f'project = "{self.project_key}" AND sprint in openSprints() AND issuetype = Bug AND (labels not in (Customer-Support) or labels is EMPTY) and (labels not in (pre-existing-bug) or labels is EMPTY)'
            else:
                user_jql = 'sprint in openSprints() AND issuetype = Bug AND labels in (Customer-Support) and (labels not in (pre-existing-bug) or labels is EMPTY)'
                internal_jql = 'sprint in openSprints() AND issuetype = Bug AND (labels not in (Customer-Support) or labels is EMPTY) and (labels not in (pre-existing-bug) or labels is EMPTY)'
            
            internal_bugs = self._search_issues(internal_jql)['issues']
            user_bugs = self._search_issues(user_jql)['issues']
            
            # Save metrics in normalized table
            existing = JiraBugClassification.query.filter_by(team_id=team_id).first()
            if existing:
                existing.internal_bugs = len(internal_bugs)
                existing.user_reported_bugs = len(user_bugs)
                existing.total_bugs = len(internal_bugs) + len(user_bugs)
                existing.timestamp = datetime.utcnow()
            else:
                bug_row = JiraBugClassification(
                    team_id=team_id,
                    internal_bugs=len(internal_bugs),
                    user_reported_bugs=len(user_bugs),
                    total_bugs=len(internal_bugs) + len(user_bugs),
                    timestamp=datetime.utcnow()
                )
                db.session.add(bug_row)
            db.session.commit()
        
        except Exception as e:
            print(f"Error fetching bug classification: {str(e)}")
    
    def _fetch_story_points_per_developer(self, team_id):
        """Fetch story points and story counts per developer per open sprint and save to JiraDeveloperDetails, considering all issue types and derived types, but aggregate only by developer and sprint."""
        try:
            # Fetch all issues in open sprints (not just Story)
            if self.project_key:
                jql = f'project = "{self.project_key}" AND sprint in openSprints()'
            else:
                jql = 'sprint in openSprints()'
            result = self._search_issues(jql, fields=['assignee', 'customfield_10106', 'customfield_10104', 'status', 'labels', 'reporter', 'issuetype'])
            if not result or 'issues' not in result:
                print("No open sprint issues found")
                return
            issues = result['issues']
            # Structure: {(developer_name, sprint_name): {completed, open, points_completed, points_remaining}}
            dev_sprint_data = {}
            for issue in issues:
                fields = issue.get('fields', {})
                assignee = fields.get('assignee')
                developer_name = assignee.get('displayName', 'Unknown') if assignee else 'Unassigned'
                sprint = fields.get('customfield_10104', {})
                sprint_name = None
                if sprint:
                    temp = sprint[0].split(',') if isinstance(sprint, list) and sprint else []
                    for i in temp:
                        if 'name' in i:
                            sprint_name = i.split('=')[1]
                            break
                if not sprint_name:
                    sprint_name = 'Unknown Sprint'
                story_points = fields.get('customfield_10106', 0) or 0
                status = fields.get('status', {}).get('name', '').lower()
                labels = [label.lower() for label in fields.get('labels', [])]
                reporter = fields.get('reporter', {}).get('emailAddress', '').lower()
                issue_type = fields.get('issuetype', {}).get('name', '')

                # Only consider issues that are base or derived types
                include = False
                if reporter == 'camdfp@us.ibm.com':
                    include = True
                elif 'hotfix-prod' in labels:
                    include = True
                elif 'tech-debt' in labels:
                    include = True
                elif issue_type in ['Story', 'Improvement', 'Bug']:
                    include = True
                else:
                    include = False

                if not include:
                    continue

                # Determine status category
                if status in ['done', 'ready to deploy', 'completed', 'closed']:
                    completed = True
                else:
                    completed = False

                key = (developer_name, sprint_name)
                if key not in dev_sprint_data:
                    dev_sprint_data[key] = {
                        'stories_completed': 0,
                        'stories_open': 0,
                        'story_points_completed': 0,
                        'story_points_remaining': 0
                    }
                if completed:
                    dev_sprint_data[key]['stories_completed'] += 1
                    dev_sprint_data[key]['story_points_completed'] += story_points
                else:
                    dev_sprint_data[key]['stories_open'] += 1
                    dev_sprint_data[key]['story_points_remaining'] += story_points
            # Remove old developer details for this team
            db.session.query(JiraDeveloperDetails).filter_by(team_id=team_id).delete()
            db.session.commit()
            # Store new developer details
            for (developer_name, sprint_name), data in dev_sprint_data.items():
                row = JiraDeveloperDetails(
                    team_id=team_id,
                    developer_name=developer_name,
                    sprint_name=sprint_name,
                    stories_completed=data['stories_completed'],
                    stories_open=data['stories_open'],
                    story_points_completed=data['story_points_completed'],
                    story_points_remaining=data['story_points_remaining'],
                    timestamp=datetime.utcnow()
                )
                db.session.add(row)
            db.session.commit()
            print(f"Stored developer details for open sprints: {len(dev_sprint_data)} rows")
        except Exception as e:
            print(f"Error fetching story points per developer: {str(e)}")
    
    def _search_issues(self, jql, fields=None):
        """Search for issues using JQL with multiple authentication attempts"""
        api_url = f"{self.base_url}/rest/api/2/search"
        params = {
            'jql': jql,
            'maxResults': 1000,
            'fields': fields or ['summary', 'status', 'issuetype', 'assignee', 'labels', 'fixVersion', 'customfield_10020']
        }
        
        print(f"Jira API URL: {api_url}")
        print(f"JQL Query: {jql}")
        
        # Use standard Personal Access Token authentication
        headers = {
            'Authorization': f'Bearer {self.api_token}',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        
        try:
            print(f"Calling Jira API: {api_url}")
            #response = requests.post(api_url, headers=headers, json=payload, timeout=30)
            from requests.auth import HTTPBasicAuth
            response = requests.get(api_url, headers=headers, params=params, auth=HTTPBasicAuth(self.username, self.api_token))
            if response.status_code == 200:
                result = response.json()
                print(f"✓ Jira API success! Found {result.get('total', 0)} issues")
                return result
            else:
                print(f"Jira API failed: {response.status_code}")
                print(f"Response: {response.text[:200]}")
                return None
                
        except Exception as e:
            print(f"Jira API error: {str(e)}")
            return None

    def _fetch_sprint_completion_rate(self, team_id):
        """Calculate % of issues completed vs. committed at sprint start, and populate story/defect/other columns"""
        try:
            jql = f'project = "{self.project_key}" and sprint in openSprints()'
            result = self._search_issues(jql, fields=['customfield_10104', 'status', 'issuetype', 'reporter'])
            if not result or 'issues' not in result:
                print("No sprints found")
                return
            sprints_data = result['issues']
            sprint_stats = {}
            for issue in sprints_data:
                fields = issue.get('fields', {})
                sprint = fields.get('customfield_10104', {})
                status = fields.get('status', {}).get('name', '').lower()
                issue_type = fields.get('issuetype', {}).get('name', '').lower()
                reporter = fields.get('reporter', {}).get('emailAddress', '').lower() if fields.get('reporter') else ''
                if sprint:
                    temp = sprint[0].split(',')
                    sprint_name = None
                    for i in temp:
                        if 'name' in i:
                            sprint_name = i.split('=')[1]
                            break
                    if not sprint_name:
                        sprint_name = 'Unknown Sprint'
                    if sprint_name not in sprint_stats:
                        sprint_stats[sprint_name] = {
                            'total': 0, 'completed': 0,
                            'total_stories': 0, 'completed_stories': 0,
                            'total_defects': 0, 'completed_defects': 0,
                            'total_other_issues': 0, 'completed_other_issues': 0
                        }
                    sprint_stats[sprint_name]['total'] += 1
                    is_completed = status in ['done', 'ready to deploy', 'completed', 'closed']
                    if is_completed:
                        sprint_stats[sprint_name]['completed'] += 1
                    # Classify issue
                    if issue_type == 'story':
                        sprint_stats[sprint_name]['total_stories'] += 1
                        if is_completed:
                            sprint_stats[sprint_name]['completed_stories'] += 1
                    elif reporter == 'camdfp@us.ibm.com':
                        sprint_stats[sprint_name]['total_defects'] += 1
                        if is_completed:
                            sprint_stats[sprint_name]['completed_defects'] += 1
                    else:
                        sprint_stats[sprint_name]['total_other_issues'] += 1
                        if is_completed:
                            sprint_stats[sprint_name]['completed_other_issues'] += 1
            # Save normalized rows: one per sprint
            for sprint_name, stats in sprint_stats.items():
                total = stats['total']
                completed = stats['completed']
                completion_rate = (completed / total) * 100 if total > 0 else 0
                existing = JiraSprintCompletionRate.query.filter_by(team_id=team_id, sprint_name=sprint_name).first()
                if existing:
                    existing.total_issues = total
                    existing.completed_issues = completed
                    existing.completion_rate = completion_rate
                    existing.total_stories = stats['total_stories']
                    existing.completed_stories = stats['completed_stories']
                    existing.total_defects = stats['total_defects']
                    existing.completed_defects = stats['completed_defects']
                    existing.total_other_issues = stats['total_other_issues']
                    existing.completed_other_issues = stats['completed_other_issues']
                    existing.timestamp = datetime.utcnow()
                else:
                    row = JiraSprintCompletionRate(
                        team_id=team_id,
                        sprint_name=sprint_name,
                        total_issues=total,
                        completed_issues=completed,
                        completion_rate=completion_rate,
                        total_stories=stats['total_stories'],
                        completed_stories=stats['completed_stories'],
                        total_defects=stats['total_defects'],
                        completed_defects=stats['completed_defects'],
                        total_other_issues=stats['total_other_issues'],
                        completed_other_issues=stats['completed_other_issues'],
                        timestamp=datetime.utcnow()
                    )
                    db.session.add(row)
            db.session.commit()
        except Exception as e:
            print(f"Error fetching sprint completion rate: {str(e)}")
    
    def _fetch_issue_cycle_time(self, team_id):
        """Calculate time from issue creation to Done status, now also per severity for Customer Support Issues"""
        try:
            jql = f'project = "{self.project_key}" AND status in ("Done", "Ready to Deploy")'
            result = self._search_issues(jql, fields=['created', 'resolutiondate', 'issuetype', 'labels', 'reporter', 'priority'])
            if not result or 'issues' not in result:
                print("No active cycle_times found")
                return
            completed_issues = result['issues']
            cycle_times = {
                'story': [],
                'bug': [],
                'Tech Debts': [],
                'Improvement': [],
                'Hotfix': [],
                'Customer Support Issues': []
            }
            # New: For Customer Support Issues, group by severity
            cs_cycle_times_by_severity = {}
            for issue in completed_issues:
                fields = issue.get('fields', {})
                created = fields.get('created')
                resolved = fields.get('resolutiondate')
                issue_type = fields.get('issuetype', {}).get('name', '').lower()
                labels = [label.lower() for label in fields.get('labels', [])]
                reporter = fields.get('reporter', {}).get('emailAddress', '').lower()
                severity = fields.get('priority', {}).get('name', 'Unknown')
                if created and resolved:
                    created_date = datetime.strptime(created, '%Y-%m-%dT%H:%M:%S.%f%z')
                    resolved_date = datetime.strptime(resolved, '%Y-%m-%dT%H:%M:%S.%f%z')
                    cycle_time = (resolved_date - created_date).days
                    if reporter == 'camdfp@us.ibm.com':
                        # Group by severity for Customer Support Issues
                        if severity not in cs_cycle_times_by_severity:
                            cs_cycle_times_by_severity[severity] = []
                        cs_cycle_times_by_severity[severity].append(cycle_time)
                    elif 'hotfix-prod' in labels:
                        cycle_times['Hotfix'].append(cycle_time)
                    elif 'tech-debt' in labels:
                        cycle_times['Tech Debts'].append(cycle_time)
                    elif issue_type in cycle_times:
                        cycle_times[issue_type].append(cycle_time)
                    elif issue_type == 'improvement':
                        cycle_times['Improvement'].append(cycle_time)
            # Save normalized rows: one per issue type (except Customer Support Issues)
            for type_, times in cycle_times.items():
                if type_ == 'Customer Support Issues':
                    continue  # Handled below
                avg_cycle_time = sum(times) / len(times) if times else 0
                existing = JiraIssueCycleTime.query.filter_by(team_id=team_id, issue_type=type_, severity=None).first()
                if existing:
                    existing.average_cycle_time = avg_cycle_time
                    existing.timestamp = datetime.utcnow()
                else:
                    row = JiraIssueCycleTime(
                        team_id=team_id,
                        issue_type=type_,
                        severity=None,
                        average_cycle_time=avg_cycle_time,
                        timestamp=datetime.utcnow()
                    )
                    db.session.add(row)
            # Save per-severity rows for Customer Support Issues
            for severity, times in cs_cycle_times_by_severity.items():
                avg_cycle_time = sum(times) / len(times) if times else 0
                existing = JiraIssueCycleTime.query.filter_by(team_id=team_id, issue_type='Customer Support Issues', severity=severity).first()
                if existing:
                    existing.average_cycle_time = avg_cycle_time
                    existing.timestamp = datetime.utcnow()
                else:
                    row = JiraIssueCycleTime(
                        team_id=team_id,
                        issue_type='Customer Support Issues',
                        severity=severity,
                        average_cycle_time=avg_cycle_time,
                        timestamp=datetime.utcnow()
                    )
                    db.session.add(row)
            db.session.commit()
        except Exception as e:
            print(f"Error fetching issue cycle time: {str(e)}")

    def _fetch_burndown_data(self, team_id):
        """Fetch daily burndown for the most recent active sprint only"""
        try:
            jql = f'project = "{self.project_key}" AND sprint in openSprints()'
            result = self._search_issues(jql, fields=['customfield_10104', 'status', 'customfield_10106', 'updated'])
            if not result or 'issues' not in result:
                print("No active sprint issues found")
                return
            active_sprint_issues = result['issues']
            # Find the most recent sprint by end date
            sprint_dates = {}
            for issue in active_sprint_issues:
                fields = issue.get('fields', {})
                sprint = fields.get('customfield_10104', {})
                if sprint:
                    temp = sprint[0].split(',')
                    sprint_name = None
                    for i in temp:
                        if 'name' in i:
                            sprint_name = i.split('=')[1]
                        if 'startDate' in i:
                            start_date = self._extract_start_date(sprint)
                        if 'endDate' in i:
                            end_date = self._extract_end_date(sprint)
                    if sprint_name:
                        sprint_dates[sprint_name] = {'start_date': start_date, 'end_date': end_date}
            if not sprint_dates:
                print("No sprint dates found")
                return
            # Get the most recent sprint by end_date
            most_recent_sprint = max(sprint_dates.items(), key=lambda x: x[1]['end_date'] if x[1]['end_date'] else x[1]['start_date'])
            sprint_name = most_recent_sprint[0]
            start_date = most_recent_sprint[1]['start_date']
            end_date = most_recent_sprint[1]['end_date']
            # Ensure both are date objects
            if hasattr(start_date, 'date'):
                start_date = start_date.date()
            if hasattr(end_date, 'date'):
                end_date = end_date.date()
            if not start_date or not end_date:
                print("Sprint start or end date missing")
                return
            # Filter issues for the most recent sprint
            sprint_issues = []
            for issue in active_sprint_issues:
                fields = issue.get('fields', {})
                sprint = fields.get('customfield_10104', {})
                if sprint and sprint_name in sprint[0]:
                    sprint_issues.append(issue)
            # Calculate total points for the sprint
            total_points = sum((issue.get('fields', {}).get('customfield_10106', 0) or 0) for issue in sprint_issues)
            # Build a map of day -> completed points (cumulative)
            num_days = (end_date - start_date).days + 1
            completed_points_by_day = [0] * num_days
            # For each issue, if it was moved to Done/Ready to Deploy, add its points to the correct day
            for issue in sprint_issues:
                fields = issue.get('fields', {})
                status = fields.get('status', {}).get('name', '').lower()
                story_points = fields.get('customfield_10106', 0) or 0
                updated = fields.get('updated')
                if status in ['done', 'ready to deploy', 'completed', 'closed'] and updated:
                    # Use the date part of 'updated' as the day it was completed
                    updated_date = None
                    try:
                        updated_date = date_parser.parse(updated).date()
                    except Exception:
                        continue
                    if start_date <= updated_date <= end_date:
                        day_num = (updated_date - start_date).days
                        completed_points_by_day[day_num] += story_points
            # Make completed points cumulative
            for i in range(1, num_days):
                completed_points_by_day[i] += completed_points_by_day[i-1]
            # Remove old burndown data for this team and sprint
            JiraBurndown.query.filter_by(team_id=team_id, sprint_name=sprint_name).delete()
            db.session.commit()
            # Save a row for each day
            for day in range(num_days):
                completed_points = completed_points_by_day[day]
                remaining_points = total_points - completed_points
                row = JiraBurndown(
                    team_id=team_id,
                    sprint_name=sprint_name,
                    total_points=total_points,
                    completed_points=completed_points,
                    remaining_points=remaining_points,
                    day=day+1,
                    start_date=start_date,
                    end_date=end_date,
                    timestamp=datetime.utcnow()
                )
                db.session.add(row)
            db.session.commit()
            print(f"Stored daily burndown data for sprint {sprint_name}")
        except Exception as e:
            print(f"Error fetching burndown data: {str(e)}")

    def _fetch_sprint_velocity(self, team_id):
        """Calculate completed story points in one sprint"""
        try:
            jql = f'project = "{self.project_key}" AND sprint not in (openSprints(), futureSprints()) AND status in ("Done", "Ready to Deploy")'
            result = self._search_issues(jql, fields=['customfield_10104', 'customfield_10106'])
            
            if not result or 'issues' not in result:
                print("No completed sprint issues found")
                return
            
            completed_sprint_issues = result['issues']
            sprint_velocity = {}
            sprint_end_dates = {}
            for issue in completed_sprint_issues:
                fields = issue.get('fields', {})
                sprint = fields.get('customfield_10104', {})
                story_points = fields.get('customfield_10106', 0)
                if sprint:
                    temp = sprint[0].split(',')
                    sprint_name = None
                    for i in temp:
                        if 'name' in i:
                            sprint_name = i.split('=')[1]
                            break
                    end_date = self._extract_end_date(sprint)
                    if sprint_name:
                        if sprint_name not in sprint_velocity:
                            sprint_velocity[sprint_name] = 0
                            sprint_end_dates[sprint_name] = end_date
                        sprint_velocity[sprint_name] += story_points or 0
            # Sort sprints by endDate descending, keep 3 most recent
            recent_sprints = sorted(
                sprint_end_dates.keys(),
                key=lambda k: sprint_end_dates[k] if sprint_end_dates[k] else datetime(1970,1,1),
                reverse=True
            )[:3]
            for sprint_name in recent_sprints:
                completed_story_points = sprint_velocity[sprint_name]
                existing = JiraVelocity.query.filter_by(team_id=team_id, sprint_name=sprint_name).first()
                if existing:
                    existing.completed_story_points = completed_story_points
                    existing.timestamp = datetime.utcnow()
                else:
                    row = JiraVelocity(
                        team_id=team_id,
                        sprint_name=sprint_name,
                        completed_story_points=completed_story_points,
                        timestamp=datetime.utcnow()
                    )
                    db.session.add(row)
            db.session.commit()
            
            print(f"Stored sprint velocity data: {{k: sprint_velocity[k] for k in recent_sprints}}")
            
        except Exception as e:
            print(f"Error fetching sprint velocity: {str(e)}")

    def _fetch_sprint_progress_comparison(self, team_id):
        """Fetch daily story points completion data for the last 30 days and store in JiraSprintProgress table"""
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=30)
            # Get all completed issues in the last 30 days
            if self.project_key:
                jql = f'project = "{self.project_key}" AND status in ("Done", "Ready to Deploy") AND resolutiondate >= "{start_date.strftime("%Y-%m-%d")}" AND resolutiondate <= "{end_date.strftime("%Y-%m-%d")}"'
            else:
                jql = f'status in ("Done", "Ready to Deploy") AND resolutiondate >= "{start_date.strftime("%Y-%m-%d")}" AND resolutiondate <= "{end_date.strftime("%Y-%m-%d")}"'
            result = self._search_issues(jql, fields=['resolutiondate', 'issuetype', 'customfield_10106', 'customfield_10104'])
            if not result or 'issues' not in result:
                print("No completed issues found in the last 30 days")
                return
            completed_issues = result['issues']
            # Build a dict: {(sprint_name, date): {story_points_completed, stories_completed, bugs_completed}}
            progress_by_sprint_date = {}
            for issue in completed_issues:
                fields = issue.get('fields', {})
                resolution_date = fields.get('resolutiondate')
                issue_type = fields.get('issuetype', {}).get('name', '').lower()
                story_points = fields.get('customfield_10106', 0)
                sprint = fields.get('customfield_10104', {})
                if resolution_date:
                    resolved_date = datetime.strptime(resolution_date.split('T')[0], '%Y-%m-%d').date()
                    sprint_name = None
                    if sprint:
                        temp = sprint[0].split(',')
                        for i in temp:
                            if 'name' in i:
                                sprint_name = i.split('=')[1]
                                break
                    if not sprint_name:
                        sprint_name = 'Unknown Sprint'
                    key = (sprint_name, resolved_date)
                    if key not in progress_by_sprint_date:
                        progress_by_sprint_date[key] = {'story_points_completed': 0, 'stories_completed': 0, 'bugs_completed': 0}
                    progress_by_sprint_date[key]['story_points_completed'] += story_points or 0
                    if issue_type == 'story':
                        progress_by_sprint_date[key]['stories_completed'] += 1
                    elif issue_type == 'bug':
                        progress_by_sprint_date[key]['bugs_completed'] += 1
            # Store normalized rows: one per sprint per date
            for (sprint_name, date), data in progress_by_sprint_date.items():
                existing = JiraSprintProgress.query.filter_by(team_id=team_id, sprint_name=sprint_name, date=date).first()
                if existing:
                    existing.story_points_completed = data['story_points_completed']
                    existing.stories_completed = data['stories_completed']
                    existing.bugs_completed = data['bugs_completed']
                    existing.timestamp = datetime.utcnow()
                else:
                    row = JiraSprintProgress(
                        team_id=team_id,
                        sprint_name=sprint_name,
                        date=date,
                        story_points_completed=data['story_points_completed'],
                        stories_completed=data['stories_completed'],
                        bugs_completed=data['bugs_completed'],
                        timestamp=datetime.utcnow()
                    )
                    db.session.add(row)
            db.session.commit()
            print(f"Stored sprint progress comparison data in normalized table: {len(progress_by_sprint_date)} rows")
        except Exception as e:
            print(f"Error fetching sprint progress comparison: {str(e)}")

    def _fetch_customer_support_issues(self, team_id):
        """Fetch all issues from open sprints with reporter 'camdfp@us.ibm.com', group by severity and status, and store in JiraCustomerSupportIssues."""
        try:
            print(f"Fetching Customer Support Issues for team {team_id}")
            jql = f'project = "{self.project_key}" and reporter = "camdfp@us.ibm.com"'
            result = self._search_issues(jql, fields=['key', 'status', 'priority', 'issuetype', 'customfield_10104'])
            issues = result['issues']
            # Structure: {(sprint_name, severity): {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0}}
            grouped = {}
            for issue in issues:
                fields = issue.get('fields', {})
                # Sprint name extraction
                sprint = fields.get('customfield_10104', {})
                sprint_name = None
                if sprint:
                    temp = sprint[0].split(',') if isinstance(sprint, list) and sprint else []
                    for i in temp:
                        if 'name' in i:
                            sprint_name = i.split('=')[1]
                            break
                if not sprint_name:
                    sprint_name = 'Unknown Sprint'
                # Severity extraction
                severity = fields.get('priority', {}).get('name', 'Unknown')
                # Status extraction
                status = fields.get('status', {}).get('name', '').lower()
                if status in ['done', 'ready to deploy', 'completed', 'closed']:
                    status_key = 'completed'
                elif status in ['open', 'to do', 'backlog']:
                    status_key = 'open'
                else:
                    status_key = 'in_progress'
                key = (sprint_name, severity)
                if key not in grouped:
                    grouped[key] = {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0}
                grouped[key][status_key] += 1
                grouped[key]['total'] += 1
            # Store in DB
            now = datetime.utcnow()
            for (sprint_name, severity), counts in grouped.items():
                existing = JiraCustomerSupportIssues.query.filter_by(team_id=team_id, sprint_name=sprint_name, severity=severity).first()
                if existing:
                    existing.completed = counts['completed']
                    existing.open = counts['open']
                    existing.in_progress = counts['in_progress']
                    existing.total = counts['total']
                    existing.timestamp = now
                else:
                    row = JiraCustomerSupportIssues(
                        team_id=team_id,
                        sprint_name=sprint_name,
                        severity=severity,
                        completed=counts['completed'],
                        open=counts['open'],
                        in_progress=counts['in_progress'],
                        total=counts['total'],
                        timestamp=now
                    )
                    db.session.add(row)
            db.session.commit()
            print(f"Stored customer support issues in normalized table: {grouped}")
        except Exception as e:
            print(f"Error in _fetch_customer_support_issues: {e}")
            raise

    def _fetch_release_details(self, team_id):
        """Fetch and store release details for each release (fixVersion)"""
        try:
            jql = f'project = "{self.project_key}" AND issuetype = "Story" AND fixVersion is not EMPTY'
            result = self._search_issues(jql, fields=['fixVersions', 'status', 'customfield_10106'])
            if not result or 'issues' not in result:
                print("No release (fixVersion) stories found")
                return
            issues = result['issues']
            # Group by release (fixVersion)
            release_data = {}
            for issue in issues:
                fields = issue.get('fields', {})
                fix_versions = fields.get('fixVersions', [])
                status = fields.get('status', {}).get('name', '').lower()
                story_points = fields.get('customfield_10106', 0) or 0
                if fix_versions:
                    for fv in fix_versions:
                        release_name = fv.get('name')
                        if not release_name:
                            continue
                        if release_name not in release_data:
                            release_data[release_name] = {
                                'stories_completed': 0,
                                'stories_open': 0,
                                'story_points_completed': 0,
                                'story_points_remaining': 0
                            }
                        if status in ['done', 'ready to deploy', 'completed', 'closed']:
                            release_data[release_name]['stories_completed'] += 1
                            release_data[release_name]['story_points_completed'] += story_points
                        else:
                            release_data[release_name]['stories_open'] += 1
                            release_data[release_name]['story_points_remaining'] += story_points
            # Remove old release details for this team
            db.session.query(JiraReleaseDetails).filter_by(team_id=team_id).delete()
            db.session.commit()
            # Store new release details
            for release_name, data in release_data.items():
                row = JiraReleaseDetails(
                    team_id=team_id,
                    release_name=release_name,
                    stories_completed=data['stories_completed'],
                    stories_open=data['stories_open'],
                    story_points_completed=data['story_points_completed'],
                    story_points_remaining=data['story_points_remaining'],
                    timestamp=datetime.utcnow()
                )
                db.session.add(row)
            db.session.commit()
            print(f"Stored release details for releases: {list(release_data.keys())}")
        except Exception as e:
            print(f"Error fetching release details: {str(e)}")

    def _extract_end_date(self, sprint_field):
        if isinstance(sprint_field, list) and sprint_field:
            sprint_str = sprint_field[0]
            match = re.search(r'endDate=([^,\]]+)', sprint_str)
            if match:
                try:
                    return date_parser.parse(match.group(1))
                except Exception:
                    return None
        return None

    def _extract_start_date(self, sprint_field):
        if isinstance(sprint_field, list) and sprint_field:
            sprint_str = sprint_field[0]
            match = re.search(r'startDate=([^,\]]+)', sprint_str)
            if match:
                try:
                    return date_parser.parse(match.group(1))
                except Exception:
                    return None
        return None
