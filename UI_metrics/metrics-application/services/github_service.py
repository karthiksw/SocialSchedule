import json
import requests
from datetime import datetime, timedelta
from urllib.parse import urlparse
from database_new import db
from flask import current_app
from models_new import Metric, Repository
from services.postgresql_metrics_service import postgresql_metrics_service

class GitHubService:
    def __init__(self, base_url, api_token):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.headers = {
            'Authorization': f'Bearer {api_token}',
            'Accept': 'application/vnd.github.v3+json'
        }
    
    def get_repositories(self):
        """Fetch repositories from GitHub API"""
        try:
            # Extract organization/user from URL
            url_parts = self.base_url.split('/')
            print(f"🔍 Parsing GitHub URL: {self.base_url}")
            print(f"🔍 URL parts: {url_parts}")
            
            if 'github.com' in self.base_url and 'github.ibm.com' not in self.base_url and len(url_parts) >= 4:
                # Public GitHub: https://github.com/username or https://github.com/org
                org_or_user = url_parts[-1]  # Get the username/org name
                if not org_or_user:
                    raise Exception("Invalid GitHub URL. Please provide complete URL like: https://github.com/YOUR_ORGANIZATION")
                
                print(f"🔍 Detected public GitHub for: {org_or_user}")
                
                # Try organization repos first, then fallback to user repos
                try:
                    url = f'https://api.github.com/orgs/{org_or_user}/repos'
                    print(f"🔍 Trying organization API: {url}")
                except:
                    url = f'https://api.github.com/users/{org_or_user}/repos'
                    print(f"🔍 Using user API: {url}")
                    
            elif 'github.ibm.com' in self.base_url or 'github.enterprise' in self.base_url:
                # Enterprise GitHub: MUST include organization
                print(f"🔍 Detected enterprise GitHub")
                
                if len(url_parts) >= 4 and url_parts[-1]:
                    # URL includes organization: https://github.ibm.com/PML-Development
                    org = url_parts[-1]
                    base_domain = '/'.join(url_parts[:-1])
                    url = f'{base_domain}/api/v3/orgs/{org}/repos'
                    print(f"🔍 Enterprise with org: {url}")
                else:
                    # URL is incomplete - require organization
                    base_domain = self.base_url.rstrip('/')
                    raise Exception(f"Invalid enterprise GitHub URL. Please provide complete URL with organization like: {base_domain}/YOUR_ORGANIZATION")
                    
            elif len(url_parts) >= 4:
                # Other enterprise GitHub
                org = url_parts[-1]
                if not org:
                    raise Exception("Invalid GitHub URL. Please provide complete URL with organization.")
                base_domain = '/'.join(url_parts[:-1])
                url = f'{base_domain}/api/v3/orgs/{org}/repos'
                print(f"🔍 Other enterprise GitHub: {url}")
            else:
                # Invalid URL format
                raise Exception("Invalid GitHub URL format. Please provide complete URL like: https://github.com/YOUR_ORGANIZATION or https://your-enterprise.github.com/YOUR_ORGANIZATION")
            
            # Fetch all repositories with pagination
            repos = []
            page = 1
            per_page = 30  # Reduced to avoid rate limits
            
            print(f"🔍 Making API request to: {url}")
            print(f"🔍 Using headers: Authorization: Bearer {self.api_token[:10]}...")
            
            while True:
                paginated_url = f"{url}?per_page={per_page}&page={page}"
                response = requests.get(paginated_url, headers=self.headers, timeout=15, verify=False)
                
                print(f"🔍 API Response Status: {response.status_code}")
                if response.status_code != 200:
                    print(f"🔍 API Response Text: {response.text[:500]}")
                    
                    # For enterprise GitHub, provide specific error message
                    if response.status_code == 404 and ('github.ibm.com' in self.base_url or 'github.enterprise' in self.base_url):
                        raise Exception(f"Organization not found or no access. Please verify:\n1. Organization name is correct\n2. Your token has access to the organization\n3. URL format: {self.base_url.split('/')[0]}//{self.base_url.split('/')[2]}/YOUR_ORGANIZATION")
                
                response.raise_for_status()
                
                page_repos = response.json()
                print(f"🔍 Found {len(page_repos)} repositories on page {page}")
                
                # If no more repos, break the loop
                if not page_repos:
                    break
                    
                repos.extend(page_repos)
                
                # If we got less than per_page repos, we've reached the end
                if len(page_repos) < per_page:
                    break
                    
                page += 1
                
                # Safety break to avoid infinite loops
                if page > 10:
                    print("🔍 Reached maximum page limit")
                    break
                    
            print(f"🔍 Total repositories found: {len(repos)}")
            repo_list = [{'name': repo['name'], 'url': repo['html_url']} for repo in repos]
            for repo in repo_list[:5]:  # Show first 5
                print(f"  📁 {repo['name']}: {repo['url']}")
            
            return repo_list
        
        except requests.exceptions.RequestException as e:
            print(f"❌ HTTP Error fetching repositories: {str(e)}")
            raise Exception(f"Failed to fetch repositories: {str(e)}")
        except Exception as e:
            print(f"❌ General error fetching repositories: {str(e)}")
            raise Exception(f"Failed to fetch repositories: {str(e)}")
    
    def fetch_metrics(self, team_id):
        """Fetch GitHub metrics for a team"""
        try:
            # Get selected repositories for the team
            repositories = Repository.query.filter_by(team_id=team_id, selected=True).all()
            print(f"🔍 DEBUG: Found {len(repositories)} selected repositories for team {team_id}")
            
            # Also check all repositories for this team (selected or not)
            all_repos = Repository.query.filter_by(team_id=team_id).all()
            print(f"🔍 DEBUG: Total repositories for team {team_id}: {len(all_repos)}")
            for repo in all_repos:
                print(f"  - Repository: {repo.name}, Selected: {repo.selected}, URL: {repo.url}")
            
            if not repositories:
                print(f"⚠️  No selected repositories found for team {team_id}.")
                print("🔄 Auto-scanning repositories from GitHub...")
                
                # Auto-scan repositories
                try:
                    github_repos = self.get_repositories()
                    print(f"📡 Found {len(github_repos)} repositories from GitHub API")
                    
                    # Add repositories to database and auto-select them
                    for repo_data in github_repos[:5]:  # Limit to first 5 to avoid overwhelming
                        existing_repo = Repository.query.filter_by(
                            team_id=team_id, 
                            name=repo_data['name']
                        ).first()
                        
                        if not existing_repo:
                            new_repo = Repository(
                                team_id=team_id,
                                name=repo_data['name'],
                                url=repo_data['url'],
                                selected=True  # Auto-select for convenience
                            )
                            db.session.add(new_repo)
                            print(f"➕ Added repository: {repo_data['name']}")
                    
                    db.session.commit()
                    
                    # Re-fetch selected repositories
                    repositories = Repository.query.filter_by(team_id=team_id, selected=True).all()
                    print(f"✅ Now have {len(repositories)} selected repositories")
                    
                except Exception as scan_error:
                    print(f"❌ Error auto-scanning repositories: {scan_error}")
                    print("   Please manually scan repositories in the UI")
                    return
            
            if not repositories:
                print(f"⚠️  Still no repositories found. Please scan repositories manually.")
                return
            
            for repo in repositories:
                print(f"📊 Processing repository: {repo.name}")
                self._fetch_repository_metrics(team_id, repo)
        
        except Exception as e:
            print(f"❌ Error in fetch_metrics: {str(e)}")
            raise Exception(f"Failed to fetch GitHub metrics: {str(e)}")
    
    def _fetch_repository_metrics(self, team_id, repo):
        """Fetch metrics for a specific repository"""
        try:
            # Parse repository URL to extract organization and repo name
            repo_url_parts = repo.url.split('/')
            if len(repo_url_parts) >= 2:
                owner = repo_url_parts[-2]  # Organization (e.g., PML-Development)
                repo_name = repo_url_parts[-1]  # Repository name
            else:
                owner = repo.name
                repo_name = repo.name
            
            # Determine correct API base URL
            if 'github.com' in self.base_url and 'github.ibm.com' not in self.base_url:
                # Public GitHub
                base_api_url = 'https://api.github.com'
                print(f"🔍 Using public GitHub API: {base_api_url}")
            else:
                # Enterprise GitHub (github.ibm.com, github.enterprise.com, etc.)
                # Extract base domain (https://github.ibm.com)
                url_parts = self.base_url.split('/')
                base_domain = f"{url_parts[0]}//{url_parts[2]}"  # https://github.ibm.com
                base_api_url = f'{base_domain}/api/v3'
                print(f"🔍 Using enterprise GitHub API: {base_api_url}")
                print(f"🔍 Base domain extracted: {base_domain}")
            
            print(f"🔍 Repository details: Owner={owner}, Repo={repo_name}")
            print(f"🔍 API base URL: {base_api_url}")
            
            # Fetch essential metrics for dashboard
            print(f"Processing repository: {repo_name}")
            
            # Fetch pull requests (needed for dashboard)
            self._fetch_pull_requests(team_id, base_api_url, owner, repo_name)
            
            # Fetch commits (needed for dashboard)
            self._fetch_commits(team_id, base_api_url, owner, repo_name)
            
            # Fetch contributors (needed for active contributors count)
            self._fetch_contributors(team_id, base_api_url, owner, repo_name)
            
            # Fetch languages (needed for dashboard)
            self._fetch_languages(team_id, base_api_url, owner, repo_name)
            
            print(f"Completed processing: {repo_name}")
        
        except Exception as e:
            # Log error but continue with other repositories
            print(f"Error fetching metrics for {repo.name}: {str(e)}")
    
    def _fetch_pull_requests(self, team_id, base_url, owner, repo):
        """Fetch pull request metrics with actual PR dates"""
        try:
            print(f"🔍 Fetching pull requests for {owner}/{repo}")
            # First get the list of PRs
            url = f'{base_url}/repos/{owner}/{repo}/pulls'
            params = {
                'state': 'all',
                'per_page': 100,
                'sort': 'created',
                'direction': 'desc'
            }
            print(f"🔍 Fetching PRs from: {url}")
            
            all_prs = []
            page = 1
            
            while True:
                params['page'] = page
                print(f"  📄 Fetching page {page} from {url}")
                response = requests.get(url, headers=self.headers, params=params, timeout=15, verify=False)
                
                if response.status_code != 200:
                    print(f"  ⚠️ API Response Status: {response.status_code}")
                    print(f"  ⚠️ Response Headers: {dict(response.headers)}")
                    print(f"  ⚠️ Response Text: {response.text[:500]}")
                    response.raise_for_status()
                
                prs_page = response.json()
                if not prs_page:
                    break
                    
                # Debug: Print first PR data to see available fields
                if page == 1 and prs_page:
                    print(f"  🔍 Sample PR data fields: {sorted(prs_page[0].keys())}")
                    print(f"  🔍 First PR raw data: {json.dumps(prs_page[0], indent=2)[:500]}")
                    if 'comments' not in prs_page[0]:
                        print("  ⚠️ Warning: 'comments' field not found in PR data")
                
                # Print first PR data to debug available fields
                if page == 1 and prs_page:
                    print(f"  🔍 Sample PR data fields: {sorted(prs_page[0].keys())}")
                    print(f"  🔍 First PR raw data: {json.dumps(prs_page[0], indent=2)[:500]}")
                
                print(f"  ✅ Found {len(prs_page)} PRs on page {page}")
                all_prs.extend(prs_page)
                page += 1
                
                if len(prs_page) < 100:
                    break
            
            print(f"📊 Processing {len(all_prs)} total pull requests")
            
            pr_data = {
                'total_prs': len(all_prs),
                'open_prs': 0,
                'closed_prs': 0,
                'merged_prs': 0,
                'developer_prs': {},
                'prs_by_date': {},
                'pr_details': []
            }
            
            for pr in all_prs:
                try:
                    # Print raw PR data if it's missing required fields
                    if 'user' not in pr or 'login' not in pr['user']:
                        print(f"  ⚠️ PR missing user/login fields: {json.dumps(pr, indent=2)[:500]}")
                        continue
                        
                    # Required fields - if these are missing, skip the PR
                    author = pr['user']['login']
                    created_date = pr['created_at']
                    state = pr['state']
                    merged = pr['merged_at'] is not None
                    
                    # Optional fields - use get() with defaults
                    number = pr.get('number')
                    title = pr.get('title', '')
                    updated_at = pr.get('updated_at')
                    closed_at = pr.get('closed_at')
                    
                    # Get comments count safely
                    try:
                        comments = int(pr.get('comments', 0))
                    except (TypeError, ValueError):
                        print(f"  ⚠️ Invalid comments value: {pr.get('comments')}")
                        comments = 0
                        
                    try:
                        review_comments = int(pr.get('review_comments', 0))
                    except (TypeError, ValueError):
                        print(f"  ⚠️ Invalid review_comments value: {pr.get('review_comments')}")
                        review_comments = 0
                    
                    # Update PR counts
                    if state == 'open':
                        pr_data['open_prs'] += 1
                    else:
                        pr_data['closed_prs'] += 1
                        if merged:
                            pr_data['merged_prs'] += 1
                    
                    # Update developer PR counts
                    if author not in pr_data['developer_prs']:
                        pr_data['developer_prs'][author] = {
                            'total': 0,
                            'open': 0,
                            'merged': 0,
                            'closed': 0
                        }
                    pr_data['developer_prs'][author]['total'] += 1
                    
                    if state == 'open':
                        pr_data['developer_prs'][author]['open'] += 1
                    elif merged:
                        pr_data['developer_prs'][author]['merged'] += 1
                    else:
                        pr_data['developer_prs'][author]['closed'] += 1
                    
                    # Group PRs by date
                    date_key = created_date[:10]  # Extract YYYY-MM-DD
                    if date_key not in pr_data['prs_by_date']:
                        pr_data['prs_by_date'][date_key] = {
                            'total': 0,
                            'open': 0,
                            'merged': 0,
                            'closed': 0,
                            'by_developer': {}
                        }
                    
                    pr_data['prs_by_date'][date_key]['total'] += 1
                    if state == 'open':
                        pr_data['prs_by_date'][date_key]['open'] += 1
                    elif merged:
                        pr_data['prs_by_date'][date_key]['merged'] += 1
                    else:
                        pr_data['prs_by_date'][date_key]['closed'] += 1
                    
                    if author not in pr_data['prs_by_date'][date_key]['by_developer']:
                        pr_data['prs_by_date'][date_key]['by_developer'][author] = 0
                    pr_data['prs_by_date'][date_key]['by_developer'][author] += 1
                    
                    # Store PR details with defensive handling of comments
                    pr_details = {
                        'number': number,
                        'title': title,
                        'author': author,
                        'created_at': created_date,
                        'updated_at': updated_at,
                        'closed_at': closed_at,
                        'merged_at': pr.get('merged_at'),
                        'state': state,
                        'is_merged': merged,
                        'comments': 0,  # Default to 0 for comments
                        'review_comments': 0,  # Default to 0 for review comments
                        'additions': pr.get('additions', 0),
                        'deletions': pr.get('deletions', 0),
                        'changed_files': pr.get('changed_files', 0)
                    }
                    pr_data['pr_details'].append(pr_details)
                    
                except KeyError as e:
                    print(f"⚠️ Warning: Missing required field in PR data: {e}")
                    print(f"⚠️ PR data available fields: {sorted(pr.keys())}")
                    print(f"⚠️ PR raw data: {json.dumps(pr, indent=2)[:500]}")
                    continue
            
            print(f"✅ Successfully processed {len(pr_data['pr_details'])} pull requests")
            
            # Save metrics
            metric = Metric(
                team_id=team_id,
                source='github',
                metric_type='pull_requests',
                metric_name=f'{repo}_pull_requests',
                value=json.dumps(pr_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
            print(f"✅ Saved pull request metrics to database")
            
        except Exception as e:
            print(f"❌ Error fetching pull requests: {str(e)}")
            print(f"❌ Error type: {type(e).__name__}")
            import traceback
            print(f"❌ Traceback: {traceback.format_exc()}")
            raise
    
    def _get_pr_details(self, base_url, owner, repo, pr_number):
        """Get detailed PR information including changes and reviewers"""
        try:
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            
            session = requests.Session()
            session.verify = False
            
            # Configure session for better connection handling
            from requests.adapters import HTTPAdapter
            from urllib3.util.retry import Retry
            
            adapter = HTTPAdapter(
                max_retries=Retry(
                    total=2,
                    backoff_factor=0.3,
                    status_forcelist=[500, 502, 503, 504]
                )
            )
            session.mount('http://', adapter)
            session.mount('https://', adapter)
            
            url = f'{base_url}/repos/{owner}/{repo}/pulls/{pr_number}'
            response = session.get(url, headers=self.headers, timeout=5)
            response.raise_for_status()
            
            pr_detail = response.json()
            
            # Get reviews with better error handling - skip if connection issues
            reviewer = None
            try:
                reviews_url = f'{base_url}/repos/{owner}/{repo}/pulls/{pr_number}/reviews'
                reviews_response = session.get(reviews_url, headers=self.headers, timeout=3)
                
                if reviews_response.status_code == 200:
                    reviews = reviews_response.json()
                    if reviews and len(reviews) > 0:
                        reviewer = reviews[0]['user']['login']
            except (requests.exceptions.RequestException, 
                    requests.exceptions.Timeout, 
                    requests.exceptions.ConnectionError,
                    requests.exceptions.SSLError) as e:
                print(f"Skipping reviews for PR {pr_number} due to connection issue: {type(e).__name__}")
                reviewer = None
            except Exception as e:
                print(f"Unexpected error fetching reviews for PR {pr_number}: {str(e)}")
                reviewer = None
            
            session.close()
            
            return {
                'changes': pr_detail.get('additions', 0) + pr_detail.get('deletions', 0),
                'reviewer': reviewer
            }
        
        except (requests.exceptions.RequestException, 
                requests.exceptions.Timeout, 
                requests.exceptions.ConnectionError,
                requests.exceptions.SSLError) as e:
            print(f"Connection error getting PR details for {pr_number}: {type(e).__name__}")
            return None
        except Exception as e:
            print(f"Unexpected error getting PR details for {pr_number}: {str(e)}")
            return None
        finally:
            try:
                if 'session' in locals():
                    session.close()
            except:
                pass
    
    def _fetch_commits(self, team_id, base_url, owner, repo):
        """Fetch commit metrics using repository stats API for better performance"""
        try:
            # Use the repository stats API to get comprehensive commit data
            stats_url = f'{base_url}/repos/{owner}/{repo}/stats/contributors'
            print(f"Attempting stats API call to: {stats_url}")
            response = requests.get(stats_url, headers=self.headers, timeout=30, verify=False)
            
            print(f"Stats API response status: {response.status_code}")
            if False:  # Temporarily disable stats API to test pagination
                contributors = response.json()
                print(f"Stats API returned {len(contributors) if contributors else 0} contributors")
                
                commit_data = {
                    'total_commits': 0,
                    'developer_commits': {}
                }
                
                for contributor in contributors:
                    if contributor.get('author') and contributor.get('total'):
                        developer = contributor['author']['login']
                        commits = contributor['total']
                        commit_data['developer_commits'][developer] = commits
                        commit_data['total_commits'] += commits
                        print(f"Contributor {developer}: {commits} commits")
                
                print(f"SUCCESS: Fetched {commit_data['total_commits']} total commits from {repo} via stats API")
            elif response.status_code == 202:
                print("Stats API is computing data, falling back to commits API")
                # Stats API is computing, fall back to commits API
                
            else:
                # Fallback: Use paginated commits API for exact count
                print(f"Stats API failed (status {response.status_code}), using paginated commits API")
                all_commits = []
                page = 1
                per_page = 100
                
                while True:
                    url = f'{base_url}/repos/{owner}/{repo}/commits'
                    params = {'per_page': per_page, 'page': page}
                    
                    print(f"Fetching commits page {page}")
                    response = requests.get(url, headers=self.headers, params=params, timeout=30, verify=False)
                    response.raise_for_status()
                    
                    commits = response.json()
                    
                    if not commits or len(commits) == 0:
                        break
                        
                    all_commits.extend(commits)
                    print(f"Page {page}: got {len(commits)} commits, total so far: {len(all_commits)}")
                    
                    # If we got less than per_page, we've reached the end
                    if len(commits) < per_page:
                        break
                        
                    page += 1
                    
                    # Safety limit to prevent infinite loops
                    if page > 100:  # Max 10,000 commits
                        print("Reached safety limit of 100 pages")
                        break
                
                commit_data = {
                    'total_commits': len(all_commits),
                    'developer_commits': {},
                    'commit_details': []  # Store individual commit details with dates
                }
                
                latest_commit_date = None
                
                for commit in all_commits:
                    if commit.get('author'):
                        developer = commit['author']['login']
                        commit_date = commit['commit']['author']['date']
                        
                        # Update latest commit date
                        if not latest_commit_date or commit_date > latest_commit_date:
                            latest_commit_date = commit_date
                        
                        if developer not in commit_data['developer_commits']:
                            commit_data['developer_commits'][developer] = 0
                        commit_data['developer_commits'][developer] += 1
                        
                        # Store individual commit details for date-based filtering
                        commit_detail = {
                            'sha': commit['sha'][:8],  # Shortened SHA
                            'author': developer,
                            'message': commit['commit']['message'][:100],  # Truncated message
                            'date': commit_date,  # Commit date
                            'author_date': commit['commit']['author']['date'],  # Author date
                            'committer_date': commit['commit']['committer']['date']  # Committer date
                        }
                        commit_data['commit_details'].append(commit_detail)
                
                print(f"PAGINATED: Fetched {len(all_commits)} total commits from {repo} via commits API")
            
            # Save metrics with event dates in metadata
            self._store_metric(
                team_id=team_id,
                metric_type='commits',
                metric_name=f'{repo}_commits',
                value=commit_data,
                metadata={
                    'repository': f'{owner}/{repo}',
                    'event_date': latest_commit_date,  # Use latest commit date for filtering
                    'has_event_dates': True  # Flag to indicate this metric has event dates
                }
            )
        
        except Exception as e:
            print(f"Error fetching commits: {str(e)}")
    
    def _fetch_contributors(self, team_id, base_url, owner, repo):
        """Fetch contributor metrics"""
        try:
            url = f'{base_url}/repos/{owner}/{repo}/contributors'
            
            response = requests.get(url, headers=self.headers, timeout=15, verify=False)
            response.raise_for_status()
            
            contributors = response.json()
            
            contributor_data = {
                'total_contributors': len(contributors),
                'contributors': [contrib['login'] for contrib in contributors]
            }
            
            # Save metrics
            metric = Metric(
                team_id=team_id,
                source='github',
                metric_type='contributors',
                metric_name=f'{repo}_contributors',
                value=json.dumps(contributor_data),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
        
        except Exception as e:
            print(f"Error fetching contributors: {str(e)}")
    
    def _fetch_languages(self, team_id, base_url, owner, repo):
        """Fetch language/technology metrics"""
        try:
            url = f'{base_url}/repos/{owner}/{repo}/languages'
            
            response = requests.get(url, headers=self.headers, timeout=15, verify=False)
            response.raise_for_status()
            
            languages = response.json()
            
            # Save metrics
            metric = Metric(
                team_id=team_id,
                source='github',
                metric_type='languages',
                metric_name=f'{repo}_languages',
                value=json.dumps(languages),
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
        
        except Exception as e:
            print(f"Error fetching languages: {str(e)}")

    def _fetch_code_statistics(self, team_id, base_url, owner, repo):
        """Fetch comprehensive code statistics including total lines of code"""
        try:
            # Get repository statistics
            stats_url = f'{base_url}/repos/{owner}/{repo}/stats/code_frequency'
            response = requests.get(stats_url, headers=self.headers)
            
            if response.status_code == 200:
                code_frequency = response.json()
                
                # Calculate total lines added and deleted
                total_additions = sum(week[1] for week in code_frequency if len(week) >= 2)
                total_deletions = abs(sum(week[2] for week in code_frequency if len(week) >= 3))
                net_lines = total_additions - total_deletions
                
                # Get repository size and details
                repo_url = f'{base_url}/repos/{owner}/{repo}'
                repo_response = requests.get(repo_url, headers=self.headers)
                repo_data = repo_response.json() if repo_response.status_code == 200 else {}
                
                code_stats = {
                    'repository': f'{owner}/{repo}',
                    'total_lines_added': total_additions,
                    'total_lines_deleted': total_deletions,
                    'net_lines_of_code': net_lines,
                    'repository_size_kb': repo_data.get('size', 0),
                    'default_branch': repo_data.get('default_branch', 'main'),
                    'created_at': repo_data.get('created_at'),
                    'updated_at': repo_data.get('updated_at')
                }
                
                # Save to database
                metric = Metric(
                    team_id=team_id,
                    source='github',
                    metric_type='code_statistics',
                    metric_name=f'{owner}/{repo}',
                    value=json.dumps(code_stats)
                )
                db.session.add(metric)
                
        except Exception as e:
            print(f"Error fetching code statistics: {e}")

    def _fetch_repository_details(self, team_id, base_url, owner, repo):
        """Fetch detailed repository information"""
        try:
            repo_url = f'{base_url}/repos/{owner}/{repo}'
            response = requests.get(repo_url, headers=self.headers)
            
            if response.status_code == 200:
                repo_data = response.json()
                
                # Get branch information
                branches_url = f'{base_url}/repos/{owner}/{repo}/branches'
                branches_response = requests.get(branches_url, headers=self.headers)
                branches = branches_response.json() if branches_response.status_code == 200 else []
                
                # Get tags/releases
                tags_url = f'{base_url}/repos/{owner}/{repo}/tags'
                tags_response = requests.get(tags_url, headers=self.headers)
                tags = tags_response.json() if tags_response.status_code == 200 else []
                
                repo_details = {
                    'name': repo_data.get('name'),
                    'full_name': repo_data.get('full_name'),
                    'description': repo_data.get('description', ''),
                    'private': repo_data.get('private', False),
                    'created_at': repo_data.get('created_at'),
                    'updated_at': repo_data.get('updated_at'),
                    'pushed_at': repo_data.get('pushed_at'),
                    'size': repo_data.get('size', 0),
                    'stargazers_count': repo_data.get('stargazers_count', 0),
                    'forks_count': repo_data.get('forks_count', 0),
                    'open_issues_count': repo_data.get('open_issues_count', 0),
                    'default_branch': repo_data.get('default_branch', 'main'),
                    'total_branches': len(branches),
                    'total_tags': len(tags),
                    'latest_tag': tags[0].get('name') if tags else None,
                    'language': repo_data.get('language'),
                    'topics': repo_data.get('topics', [])
                }
                
                # Save to database
                metric = Metric(
                    team_id=team_id,
                    source='github',
                    metric_type='repository_details',
                    metric_name=f'{owner}/{repo}',
                    value=json.dumps(repo_details)
                )
                db.session.add(metric)
                
        except Exception as e:
            print(f"Error fetching repository details: {e}")
    
    def _estimate_lines_changed(self, pr):
        """Estimate lines changed based on PR characteristics"""
        title = pr.get('title', '').lower()
        
        # Base estimate
        base_lines = 50
        
        # Adjust based on keywords in title
        if any(keyword in title for keyword in ['fix', 'bug', 'patch', 'hotfix']):
            return base_lines // 2  # Bug fixes tend to be smaller
        elif any(keyword in title for keyword in ['feature', 'add', 'implement', 'create']):
            return base_lines * 3  # Features tend to be larger
        elif any(keyword in title for keyword in ['refactor', 'restructure', 'reorganize']):
            return base_lines * 2  # Refactoring can be significant
        elif any(keyword in title for keyword in ['update', 'modify', 'change']):
            return base_lines  # Updates are medium size
        elif any(keyword in title for keyword in ['test', 'spec']):
            return base_lines // 3  # Test changes tend to be smaller
        elif any(keyword in title for keyword in ['doc', 'readme', 'comment']):
            return base_lines // 4  # Documentation changes are small
        else:
            return base_lines  # Default estimate

    def _store_metric(self, team_id, metric_type, metric_name, value, metadata=None):
        """Store metric directly in the metrics table"""
        try:
            # Create new metric record
            metric = Metric(
                team_id=team_id,
                source='github',
                metric_type=metric_type,
                metric_name=metric_name,
                value=json.dumps(value),
                metadata=metadata
            )
            
            # Add and commit to database
            db.session.add(metric)
            db.session.commit()
            
            return metric.id
        except Exception as e:
            print(f"❌ Error storing GitHub metric: {e}")
            db.session.rollback()
            return None
