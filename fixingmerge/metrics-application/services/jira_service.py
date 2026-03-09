import requests
import json
from datetime import datetime, timedelta
from database_new import db
from models_new import JiraBugClassification, JiraIssuesByType, JiraOpenClosedTrend, JiraStoryPointsCompleted, JiraSprintCompletionRate, JiraIssueCycleTime, JiraBurndown, JiraVelocity, JiraSprintProgress, JiraSprintAssignment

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
            base_issue_types = ['Story', 'Improvement', 'Bug']
            issues_data = {
                'total_issues': 0,
                'by_type': {
                    'Story': {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0},
                    'Improvement': {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0},
                    'Bug': {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0},
                    'Tech Debts': {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0},
                    'Pre-existing Bugs': {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0},
                }
            }

            # Iterate through each issue type
            for issue_type in base_issue_types:
                try:
                    # Query for all issues of this type
                    jql = f'issuetype = "{issue_type}" and sprint in openSprints()'
                    if self.project_key:
                        jql = f'project = "{self.project_key}" AND {jql}'

                    print(f"Executing JQL: {jql}")
                    result = self._search_issues(jql, fields=['key', 'labels', 'issuetype', 'status'])

                    issues = result.get('issues', []) if result else []
                    for issue in issues:
                        fields = issue.get('fields', {})
                        labels = [label.lower() for label in fields.get('labels', [])]
                        status = fields.get('status', {}).get('name', '').lower()
                        
                        # Determine status category
                        if status in ['done', 'ready to deploy', 'completed', 'closed']:
                            status_key = 'completed'
                        elif status in ['open', 'to do', 'backlog']:
                            status_key = 'open'
                        else:
                            status_key = 'in_progress'

                        # Check if it's a Tech Debt
                        if 'tech-debt' in labels and issue_type == 'Story':
                            issues_data['by_type']['Tech Debts'][status_key] += 1
                            issues_data['by_type']['Tech Debts']['total'] += 1
                        # Check if it's a Pre-existing Bug
                        elif issue_type == 'Bug' and 'pre-existing-bug' in labels:
                            issues_data['by_type']['Pre-existing Bugs'][status_key] += 1
                            issues_data['by_type']['Pre-existing Bugs']['total'] += 1
                        else:
                            issues_data['by_type'][issue_type][status_key] += 1
                            issues_data['by_type'][issue_type]['total'] += 1

                        issues_data['total_issues'] += 1
                    
                    print(f"Processed {len(issues)} issues of type {issue_type}")
                except Exception as e:
                    print(f"Error fetching {issue_type} issues: {e}")
                    issues_data['by_type'][issue_type] = {'completed': 0, 'open': 0, 'in_progress': 0, 'total': 0}
            
            # Save normalized rows for each type
            now = datetime.utcnow()
            for type_name, counts in issues_data['by_type'].items():
                existing = JiraIssuesByType.query.filter_by(team_id=team_id, issue_type=type_name).first()
                if existing:
                    existing.completed = counts['completed']
                    existing.open = counts['open']
                    existing.in_progress = counts['in_progress']
                    existing.total = counts['total']
                    existing.timestamp = now
                else:
                    row = JiraIssuesByType(
                        team_id=team_id,
                        issue_type=type_name,
                        completed=counts['completed'],
                        open=counts['open'],
                        in_progress=counts['in_progress'],
                        total=counts['total'],
                        timestamp=now
                    )
                    db.session.add(row)
            db.session.commit()
            print(f"Stored issues by type data in normalized table: {issues_data}")
        
        except Exception as e:
            print(f"Error in _fetch_issues_by_type: {e}")
            raise
    
    def _fetch_open_closed_trends(self, team_id):
        """Fetch open vs closed trends for last 6 months"""
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=180)  # 6 months
            trends_data = {
                'months': [],
                'open_issues': [],
                'closed_issues': []
            }
            current_date = start_date
            rows = []
            while current_date <= end_date:
                month_str = current_date.strftime('%Y-%m')
                trends_data['months'].append(month_str)
                # Count open issues for this month
                open_jql = f'project = "{self.project_key}" AND status in ("Open", "In Progress", "To Do") AND created <= "{current_date.strftime("%Y-%m-%d")}"'
                open_issues = self._search_issues(open_jql)['issues']
                trends_data['open_issues'].append(len(open_issues))
                # Count closed issues for this month
                closed_jql = f'project = "{self.project_key}" AND status in ("Done", "Ready to Deploy", "Closed", "Resolved") AND resolved >= "{current_date.strftime("%Y-%m-%d")}" AND resolved < "{(current_date + timedelta(days=32)).strftime("%Y-%m-%d")}"'
                closed_issues = self._search_issues(closed_jql)['issues']
                trends_data['closed_issues'].append(len(closed_issues))
                # Save normalized row for this month
                existing = JiraOpenClosedTrend.query.filter_by(team_id=team_id, month=month_str).first()
                if existing:
                    existing.open_issues = len(open_issues)
                    existing.closed_issues = len(closed_issues)
                    existing.timestamp = datetime.utcnow()
                else:
                    row = JiraOpenClosedTrend(
                        team_id=team_id,
                        month=month_str,
                        open_issues=len(open_issues),
                        closed_issues=len(closed_issues),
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
        """Fetch story points per developer per release completed"""
        try:
            # Get completed stories
            if self.project_key:
                jql = f'project = "{self.project_key}" AND (status in ("Done", "Ready to Deploy") AND "Story Points" is not EMPTY)'
            else:
                jql = 'status in ("Done", "Ready to Deploy") AND "Story Points" is not EMPTY'
            result = self._search_issues(jql, fields=['assignee', 'customfield_10106', 'fixVersions'])
            completed_stories = result['issues']

            # Save normalized rows: one per developer per release
            for issue in completed_stories:
                assignee = issue.get('fields', {}).get('assignee')
                story_points = issue.get('fields', {}).get('customfield_10106')
                fix_versions = issue.get('fields', {}).get('fixVersions', [])
                if assignee and story_points:
                    developer_name = assignee.get('displayName', 'Unknown')
                    if fix_versions:
                        for version in fix_versions:
                            sprint_name = version.get('name', 'No Release')
                            existing = JiraStoryPointsCompleted.query.filter_by(team_id=team_id, developer_name=developer_name, sprint_name=sprint_name).first()
                            if existing:
                                existing.points = story_points
                                existing.timestamp = datetime.utcnow()
                            else:
                                row = JiraStoryPointsCompleted(
                                    team_id=team_id,
                                    developer_name=developer_name,
                                    sprint_name=sprint_name,
                                    points=story_points,
                                    timestamp=datetime.utcnow()
                                )
                                db.session.add(row)
                    else:
                        existing = JiraStoryPointsCompleted.query.filter_by(team_id=team_id, developer_name=developer_name, sprint_name='No Release').first()
                        if existing:
                            existing.points = story_points
                            existing.timestamp = datetime.utcnow()
                        else:
                            row = JiraStoryPointsCompleted(
                                team_id=team_id,
                                developer_name=developer_name,
                                sprint_name='No Release',
                                points=story_points,
                                timestamp=datetime.utcnow()
                            )
                            db.session.add(row)
            db.session.commit()
        except Exception as e:
            print(f"Error fetching story points per developer: {str(e)}")
    
    def _fetch_sprint_assignments(self, team_id):
        """Fetch story points assigned per sprint per developer"""
        try:
            # Get in-progress stories
            if self.project_key:
                jql = f'project = "{self.project_key}" AND (status != Done AND "Story Points" is not EMPTY)'
            else:
                jql = 'status != Done AND "Story Points" is not EMPTY'
            result = self._search_issues(jql, fields=['assignee', 'customfield_10106', 'customfield_10104'])
            in_progress_stories = result['issues']
            
            sprint_assignments = {}
            
            for issue in in_progress_stories:
                assignee = issue.get('fields', {}).get('assignee')
                story_points = issue.get('fields', {}).get('customfield_10106')
                sprint_field = issue.get('fields', {}).get('customfield_10104', {})  # This might vary based on Jira configuration

                if assignee and story_points:
                    developer_name = assignee.get('displayName', 'Unknown')
                    sprint_name = 'Current Sprint'  # Default if sprint info not available
                    
                    if sprint_field:
                        # Extract sprint name from sprint field (format varies)
                        if isinstance(sprint_field, list) and sprint_field:
                            temp=sprint_field[0].split(',')
                            for i in temp:
                                if 'name' in i:
                                    sprint_name = i.split('=')[1]
                                    break
                        elif isinstance(sprint_field, dict):
                            sprint_name = sprint_field.get('name', 'Current Sprint')
                    
                    if sprint_name not in sprint_assignments:
                        sprint_assignments[sprint_name] = {}
                    
                    if developer_name not in sprint_assignments[sprint_name]:
                        sprint_assignments[sprint_name][developer_name] = 0
                    
                    sprint_assignments[sprint_name][developer_name] += story_points
            
            # Save metrics in normalized table
            now = datetime.utcnow()
            for sprint_name, assignments in sprint_assignments.items():
                for developer_name, story_points in assignments.items():
                    existing = JiraSprintAssignment.query.filter_by(
                        team_id=team_id,
                        sprint_name=sprint_name,
                        developer_name=developer_name
                    ).first()

                    if existing:
                        existing.story_points = story_points
                        existing.timestamp = now
                    else:
                        assignment = JiraSprintAssignment(
                            team_id=team_id,
                            sprint_name=sprint_name,
                            developer_name=developer_name,
                            story_points=story_points,
                            timestamp=now
                        )
                        db.session.add(assignment)
            db.session.commit()
        
        except Exception as e:
            print(f"Error fetching sprint assignments: {str(e)}")
    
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
        """Calculate % of issues completed vs. committed at sprint start"""
        try:
            # Get completed sprints
            jql = f'project = "{self.project_key}" and sprint in openSprints()'
            result = self._search_issues(jql, fields=['customfield_10104', 'status'])
            if not result or 'issues' not in result:
                print("No sprints found")
                return
            sprints_data = result['issues']
            sprint_stats = {}
            for issue in sprints_data:
                sprint = issue.get('fields', {}).get('customfield_10104', {})
                status = issue.get('fields', {}).get('status', {}).get('name')
                if sprint:
                    temp=sprint[0].split(',')
                    for i in temp:
                        if 'name' in i:
                            sprint_name = i.split('=')[1]
                            break
                    if sprint_name not in sprint_stats:
                        sprint_stats[sprint_name] = {'total': 0, 'completed': 0}
                    sprint_stats[sprint_name]['total'] += 1
                    if status and status.lower() in ['done', 'ready to deploy', 'completed', 'closed']:
                        sprint_stats[sprint_name]['completed'] += 1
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
                    existing.timestamp = datetime.utcnow()
                else:
                    row = JiraSprintCompletionRate(
                        team_id=team_id,
                        sprint_name=sprint_name,
                        total_issues=total,
                        completed_issues=completed,
                        completion_rate=completion_rate,
                        timestamp=datetime.utcnow()
                    )
                    db.session.add(row)
            db.session.commit()
        except Exception as e:
            print(f"Error fetching sprint completion rate: {str(e)}")

    def _fetch_issue_cycle_time(self, team_id):
        """Calculate time from issue creation to Done status"""
        try:
            jql = f'project = "{self.project_key}" AND status in ("Done", "Ready to Deploy")'
            result = self._search_issues(jql, fields=['created', 'resolutiondate', 'issuetype', 'labels'])
            if not result or 'issues' not in result:
                print("No active cycle_times found")
                return
            completed_issues = result['issues']
            cycle_times = {
                'story': [],
                'bug': [],
                'Tech Debts': [],
                'Pre-existing Bugs': [],
                'Improvement': []
            }
            for issue in completed_issues:
                fields = issue.get('fields', {})
                created = fields.get('created')
                resolved = fields.get('resolutiondate')
                issue_type = fields.get('issuetype', {}).get('name', '').lower()
                labels = [label.lower() for label in issue.get('fields', {}).get('labels', [])]
                if created and resolved:
                    created_date = datetime.strptime(created, '%Y-%m-%dT%H:%M:%S.%f%z')
                    resolved_date = datetime.strptime(resolved, '%Y-%m-%dT%H:%M:%S.%f%z')
                    cycle_time = (resolved_date - created_date).days
                    if 'tech-debt' in labels:
                        cycle_times['Tech Debts'].append(cycle_time)
                    elif issue_type == 'bug' and 'pre-existing bug' in labels:
                        cycle_times['Pre-existing Bugs'].append(cycle_time)
                    elif issue_type in cycle_times:
                        cycle_times[issue_type].append(cycle_time)
            # Save normalized rows: one per issue type
            for type_, times in cycle_times.items():
                avg_cycle_time = sum(times) / len(times) if times else 0
                existing = JiraIssueCycleTime.query.filter_by(team_id=team_id, issue_type=type_).first()
                if existing:
                    existing.average_cycle_time = avg_cycle_time
                    existing.timestamp = datetime.utcnow()
                else:
                    row = JiraIssueCycleTime(
                        team_id=team_id,
                        issue_type=type_,
                        average_cycle_time=avg_cycle_time,
                        timestamp=datetime.utcnow()
                    )
                    db.session.add(row)
            db.session.commit()
        except Exception as e:
            print(f"Error fetching issue cycle time: {str(e)}")

    def _fetch_burndown_data(self, team_id):
        """Fetch remaining effort vs. timeline for active sprints"""
        try:
            jql = f'project = "{self.project_key}" AND sprint in openSprints()'
            result = self._search_issues(jql, fields=['customfield_10104', 'status', 'customfield_10106'])
            if not result or 'issues' not in result:
                print("No active sprint issues found")
                return
            active_sprint_issues = result['issues']
            sprint_data = {}
            for issue in active_sprint_issues:
                fields = issue.get('fields', {})
                sprint = fields.get('customfield_10104', {})
                status = fields.get('status', {}).get('name', '')
                story_points = fields.get('customfield_10106', 0)
                if sprint:
                    temp=sprint[0].split(',')
                    for i in temp:
                        if 'name' in i:
                            sprint_name = i.split('=')[1]
                            break
                    if sprint_name not in sprint_data:
                        sprint_data[sprint_name] = {
                            'total_points': 0,
                            'remaining_points': 0,
                            'completed_points': 0
                        }
                    sprint_data[sprint_name]['total_points'] += story_points or 0
                    if status.lower() not in ['done', 'ready to deploy', 'completed', 'closed']:
                        sprint_data[sprint_name]['remaining_points'] += story_points or 0
                    else:
                        sprint_data[sprint_name]['completed_points'] += story_points or 0
            # Save normalized rows: one per sprint
            for sprint_name, data in sprint_data.items():
                existing = JiraBurndown.query.filter_by(team_id=team_id, sprint_name=sprint_name).first()
                if existing:
                    existing.total_points = data['total_points']
                    existing.completed_points = data['completed_points']
                    existing.remaining_points = data['remaining_points']
                    existing.timestamp = datetime.utcnow()
                else:
                    row = JiraBurndown(
                        team_id=team_id,
                        sprint_name=sprint_name,
                        total_points=data['total_points'],
                        completed_points=data['completed_points'],
                        remaining_points=data['remaining_points'],
                        timestamp=datetime.utcnow()
                    )
                    db.session.add(row)
            db.session.commit()
            print(f"Stored sprint burndown data: {sprint_data}")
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
            
            for issue in completed_sprint_issues:
                fields = issue.get('fields', {})
                sprint = fields.get('customfield_10104', {})
                story_points = fields.get('customfield_10106', 0)
                
                if sprint:
                    temp=sprint[0].split(',')
                    for i in temp:
                        if 'name' in i:
                            sprint_name = i.split('=')[1]
                            break
                    if sprint_name not in sprint_velocity:
                        sprint_velocity[sprint_name] = 0
                    sprint_velocity[sprint_name] += story_points or 0
            
            # Store normalized rows: one per sprint
            for sprint_name, completed_story_points in sprint_velocity.items():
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
            
            print(f"Stored sprint velocity data: {sprint_velocity}")
            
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
