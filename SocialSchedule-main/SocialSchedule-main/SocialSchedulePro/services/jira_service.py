import requests
import json
from datetime import datetime, timedelta
from database_new import db
from models_new import Metric

class JiraService:
    def __init__(self, jira_url, api_token):
        # Extract base URL and project key from the configured URL
        self.project_key = self._extract_project_key(jira_url)
        self.base_url = self._extract_base_url(jira_url)
        self.api_token = api_token
        
        # Set up authentication headers
        self.headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        
        # IBM Jira enterprise authentication - try multiple methods
        import base64
        
        # Method 1: Basic auth with token as username (most common for IBM)
        credentials = base64.b64encode(f'{api_token}:'.encode()).decode()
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
            
            print("=== JIRA SERVICE COMPLETED ===")
        
        except Exception as e:
            print(f"JIRA SERVICE ERROR: {str(e)}")
            raise Exception(f"Failed to fetch Jira metrics: {str(e)}")
    
    def _fetch_issues_by_type(self, team_id):
        """Fetch total issues by type (Story, Improvement, Bug)"""
        try:
            print(f"Fetching Jira issues by type for team {team_id}")
            # Search for issues by type
            issue_types = ['Story', 'Improvement', 'Bug']
            issues_data = {
                'total_issues': 0,
                'by_type': {}
            }
            
            for issue_type in issue_types:
                try:
                    if self.project_key:
                        jql = f'project = "{self.project_key}" AND issuetype = "{issue_type}"'
                    else:
                        jql = f'issuetype = "{issue_type}"'
                    print(f"Executing JQL: {jql}")
                    
                    result = self._search_issues(jql, fields=['key'])
                    count = result.get('total', 0) if result else 0
                    issues_data['by_type'][issue_type] = count
                    issues_data['total_issues'] += count
                    
                    print(f"Found {count} {issue_type} issues")
                except Exception as e:
                    print(f"Error fetching {issue_type} issues: {e}")
                    issues_data['by_type'][issue_type] = 0
            
            # Store the metric
            metric = Metric(
                team_id=team_id,
                source='jira',
                metric_type='issues_by_type',
                metric_name='total_issues_by_type',
                value=json.dumps(issues_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
            
            print(f"Stored issues by type data: {issues_data}")
        
        except Exception as e:
            print(f"Error in _fetch_issues_by_type: {e}")
            raise
            
            # Save metrics
            metric = Metric(
                team_id=team_id,
                source='jira',
                metric_type='issues_by_type',
                metric_name='issues_by_type',
                value=json.dumps(issues_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
        
        except Exception as e:
            print(f"Error fetching issues by type: {str(e)}")
    
    def _fetch_open_closed_trends(self, team_id):
        """Fetch open vs closed trends for last 6 months"""
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=180)  # 6 months
            
            # Get monthly data
            trends_data = {
                'months': [],
                'open_issues': [],
                'closed_issues': []
            }
            
            current_date = start_date
            while current_date <= end_date:
                month_str = current_date.strftime('%Y-%m')
                trends_data['months'].append(month_str)
                
                # Count open issues for this month
                open_jql = f'status in ("Open", "In Progress", "To Do") AND created <= "{current_date.strftime("%Y-%m-%d")}"'
                open_issues = self._search_issues(open_jql)
                trends_data['open_issues'].append(len(open_issues))
                
                # Count closed issues for this month
                closed_jql = f'status in ("Done", "Closed", "Resolved") AND resolved >= "{current_date.strftime("%Y-%m-%d")}" AND resolved < "{(current_date + timedelta(days=32)).strftime("%Y-%m-%d")}"'
                closed_issues = self._search_issues(closed_jql)
                trends_data['closed_issues'].append(len(closed_issues))
                
                # Move to next month
                if current_date.month == 12:
                    current_date = current_date.replace(year=current_date.year + 1, month=1)
                else:
                    current_date = current_date.replace(month=current_date.month + 1)
            
            # Save metrics
            metric = Metric(
                team_id=team_id,
                source='jira',
                metric_type='open_closed_trends',
                metric_name='open_closed_trends',
                value=json.dumps(trends_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
        
        except Exception as e:
            print(f"Error fetching open/closed trends: {str(e)}")
    
    def _fetch_bug_classification(self, team_id):
        """Fetch internal vs user reported bugs based on Hotfix label"""
        try:
            # Internal bugs (with Hotfix label)
            if self.project_key:
                internal_jql = f'project = "{self.project_key}" AND (issuetype = Bug AND labels in (Hotfix))'
                user_jql = f'project = "{self.project_key}" AND (issuetype = Bug AND labels not in (Hotfix))'
            else:
                internal_jql = 'issuetype = Bug AND labels in (Hotfix)'
                user_jql = 'issuetype = Bug AND labels not in (Hotfix)'
            
            internal_bugs = self._search_issues(internal_jql)
            user_bugs = self._search_issues(user_jql)
            
            bug_data = {
                'internal_bugs': len(internal_bugs),
                'user_reported_bugs': len(user_bugs),
                'total_bugs': len(internal_bugs) + len(user_bugs)
            }
            
            # Save metrics
            metric = Metric(
                team_id=team_id,
                source='jira',
                metric_type='bug_classification',
                metric_name='bug_classification',
                value=json.dumps(bug_data),
                timestamp=datetime.utcnow()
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
                jql = f'project = "{self.project_key}" AND (status = Done AND "Story Points" is not EMPTY)'
            else:
                jql = 'status = Done AND "Story Points" is not EMPTY'
            completed_stories = self._search_issues(jql, fields=['assignee', 'customfield_10002', 'fixVersions'])
            
            developer_points = {}
            
            for issue in completed_stories:
                assignee = issue.get('fields', {}).get('assignee')
                story_points = issue.get('fields', {}).get('customfield_10002')  # Common story points field
                fix_versions = issue.get('fields', {}).get('fixVersions', [])
                
                if assignee and story_points:
                    developer_name = assignee.get('displayName', 'Unknown')
                    
                    if developer_name not in developer_points:
                        developer_points[developer_name] = {
                            'total_points': 0,
                            'by_release': {}
                        }
                    
                    developer_points[developer_name]['total_points'] += story_points
                    
                    # Group by release
                    for version in fix_versions:
                        version_name = version.get('name', 'No Release')
                        if version_name not in developer_points[developer_name]['by_release']:
                            developer_points[developer_name]['by_release'][version_name] = 0
                        developer_points[developer_name]['by_release'][version_name] += story_points
            
            # Save metrics
            metric = Metric(
                team_id=team_id,
                source='jira',
                metric_type='story_points_completed',
                metric_name='story_points_per_developer',
                value=json.dumps(developer_points),
                timestamp=datetime.utcnow()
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
                jql = f'project = "{self.project_key}" AND (status != Done AND "Story Points" is not EMPTY)'
            else:
                jql = 'status != Done AND "Story Points" is not EMPTY'
            in_progress_stories = self._search_issues(jql, fields=['assignee', 'customfield_10002', 'sprint'])
            
            sprint_assignments = {}
            
            for issue in in_progress_stories:
                assignee = issue.get('fields', {}).get('assignee')
                story_points = issue.get('fields', {}).get('customfield_10002')
                sprint_field = issue.get('fields', {}).get('sprint')  # This might vary based on Jira configuration
                
                if assignee and story_points:
                    developer_name = assignee.get('displayName', 'Unknown')
                    sprint_name = 'Current Sprint'  # Default if sprint info not available
                    
                    if sprint_field:
                        # Extract sprint name from sprint field (format varies)
                        if isinstance(sprint_field, list) and sprint_field:
                            sprint_name = sprint_field[0].get('name', 'Current Sprint')
                        elif isinstance(sprint_field, dict):
                            sprint_name = sprint_field.get('name', 'Current Sprint')
                    
                    if sprint_name not in sprint_assignments:
                        sprint_assignments[sprint_name] = {}
                    
                    if developer_name not in sprint_assignments[sprint_name]:
                        sprint_assignments[sprint_name][developer_name] = 0
                    
                    sprint_assignments[sprint_name][developer_name] += story_points
            
            # Save metrics
            metric = Metric(
                team_id=team_id,
                source='jira',
                metric_type='story_points_assigned',
                metric_name='story_points_per_sprint',
                value=json.dumps(sprint_assignments),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
        
        except Exception as e:
            print(f"Error fetching sprint assignments: {str(e)}")
    
    def _search_issues(self, jql, fields=None):
        """Search for issues using JQL with multiple authentication attempts"""
        api_url = f"{self.base_url}/rest/api/2/search"
        payload = {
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
            response = requests.post(api_url, headers=headers, json=payload, timeout=30)
            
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
