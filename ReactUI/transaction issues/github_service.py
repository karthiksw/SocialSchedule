import json
import requests
from datetime import datetime, timedelta
from urllib.parse import urlparse
from database_new import db
from flask import current_app
from github_model import (
    Repository,
    GitHubCommit,
    GitHubPullRequest,
    GitHubPullRequestReview,
    GitHubLanguage,
    GitHubTeamMemberActivity,
    db,
    GitHubContributor,
)
from services.postgresql_metrics_service import postgresql_metrics_service
import uuid
from time import sleep
import logging


class GitHubService:
    logger = logging.getLogger("GithubService")

    def __init__(self, base_url, api_token):
        """Initialize GitHub service with proper URL handling for enterprise instances"""
        # Only normalize base_url, do not rewrite for enterprise
        self.base_url = base_url.strip().rstrip("/")
        self.api_token = api_token
        self.headers = {
            "Authorization": f"token {api_token}",
            "Accept": "application/vnd.github.v3+json,application/vnd.github.machine-man-preview+json",
            "X-GitHub-Api-Version": "2022-11-28"  # Explicitly set API version
        }
        self.timeout = 60  # 60 seconds timeout

    def _make_request(self, url, params=None, max_retries=3, retry_delay=1):
        """Make a request to the GitHub API with proper error handling and retry logic"""
        last_error = None
        for attempt in range(max_retries):
            try:
                self.logger.info(f"API Request (attempt {attempt + 1}/{max_retries}): {url}")
                self.logger.info(f"   Parameters: {params}")
                
                # Add accept header specifically for enterprise GitHub preview features
                headers = self.headers.copy()
                headers['Accept'] = 'application/vnd.github.v3+json,application/vnd.github.machine-man-preview+json'
                
                response = requests.get(
                    url, 
                    headers=headers, 
                    params=params, 
                    timeout=self.timeout,
                    verify=False,
                    allow_redirects=True  # Follow redirects for enterprise setup
                )
                
                # Log response details for debugging
                self.logger.info(f"Response Status: {response.status_code}")
                self.logger.info(f"Response Headers: {dict(response.headers)}")
                
                # Check for rate limit issues
                remaining = response.headers.get('X-RateLimit-Remaining')
                if remaining is not None:
                    remaining = int(remaining)
                    reset_time = datetime.fromtimestamp(int(response.headers.get('X-RateLimit-Reset', 0)))
                    self.logger.info(f"GitHub API rate limit: {remaining} requests remaining, resets at {reset_time}")
                    
                    if remaining < 10:
                        self.logger.warning(f"Rate limit low: {remaining} requests remaining")
                        if remaining == 0:
                            wait_time = (reset_time - datetime.now()).total_seconds()
                            if wait_time > 0:
                                self.logger.info(f"Rate limit exceeded. Waiting {int(wait_time)} seconds...")
                                sleep(min(wait_time, 300))  # Wait up to 5 minutes
                                continue
                
                # Handle different status codes
                if response.status_code == 200:
                    try:
                        data = response.json()
                        if data is None:
                            self.logger.warning(f"Received None response from {url}")
                            self.logger.info(f"Response Content: {response.text[:1000]}")  # Log first 1000 chars of response
                            last_error = "Received None response from API"
                            if attempt < max_retries - 1:
                                sleep_time = retry_delay * (2 ** attempt)
                                self.logger.info(f"Retrying in {sleep_time} seconds...")
                                sleep(sleep_time)
                                continue
                            
                        if isinstance(data, (list, dict)) and not data:
                            self.logger.info(f"Received empty {type(data).__name__} from {url}")
                            return data  # Return empty list/dict as it's a valid response
                            
                        return data
                        
                    except json.JSONDecodeError as e:
                        self.logger.error(f"Invalid JSON response from {url}: {str(e)}")
                        self.logger.info(f"Response Content: {response.text[:1000]}")
                        last_error = f"Invalid JSON response: {str(e)}"
                        if attempt < max_retries - 1:
                            sleep_time = retry_delay * (2 ** attempt)
                            self.logger.info(f"Retrying in {sleep_time} seconds...")
                            sleep(sleep_time)
                            continue
                        return None
                        
                elif response.status_code == 404:
                    self.logger.warning(f"Resource not found: {url}")
                    self.logger.info(f"Response Content: {response.text[:1000]}")
                    return None
                    
                elif response.status_code in [403, 429]:
                    self.logger.warning(f"Rate limit or access denied: {response.status_code}")
                    self.logger.info(f"Response Content: {response.text[:1000]}")
                    last_error = f"Rate limit or access denied (status {response.status_code})"
                    if attempt < max_retries - 1:
                        sleep_time = retry_delay * (2 ** attempt)  # Exponential backoff
                        self.logger.info(f"Retrying in {sleep_time} seconds...")
                        sleep(sleep_time)
                        continue
                    return None
                    
                elif response.status_code in [301, 302, 307, 308]:  # Handle redirects explicitly
                    new_url = response.headers.get('Location')
                    if new_url:
                        self.logger.info(f"Following redirect to: {new_url}")
                        url = new_url
                        continue
                    else:
                        self.logger.warning("Redirect without Location header")
                        last_error = "Redirect without Location header"
                        return None
                        
                else:
                    self.logger.warning(f"Unexpected status code {response.status_code} from {url}")
                    self.logger.info(f"Response Content: {response.text[:1000]}")
                    last_error = f"Unexpected status code: {response.status_code}"
                    if attempt < max_retries - 1:
                        sleep_time = retry_delay * (2 ** attempt)
                        self.logger.info(f"Retrying in {sleep_time} seconds...")
                        sleep(sleep_time)
                        continue
                    return None
                    
            except requests.exceptions.Timeout:
                self.logger.warning(f"Timeout error accessing {url}")
                last_error = "Request timeout"
                if attempt < max_retries - 1:
                    sleep_time = retry_delay * (2 ** attempt)
                    self.logger.info(f"Retrying in {sleep_time} seconds...")
                    sleep(sleep_time)
                    continue
                return None
                
            except requests.exceptions.SSLError as e:
                self.logger.warning(f"SSL verification error accessing {url}: {str(e)}")
                last_error = f"SSL verification error: {str(e)}"
                if attempt < max_retries - 1:
                    sleep_time = retry_delay * (2 ** attempt)
                    self.logger.info(f"Retrying in {sleep_time} seconds...")
                    sleep(sleep_time)
                    continue
                return None
                
            except requests.exceptions.ConnectionError as e:
                self.logger.warning(f"Connection error accessing {url}: {str(e)}")
                last_error = f"Connection error: {str(e)}"
                if attempt < max_retries - 1:
                    sleep_time = retry_delay * (2 ** attempt)
                    self.logger.info(f"Retrying in {sleep_time} seconds...")
                    sleep(sleep_time)
                    continue
                return None
                
            except requests.exceptions.RequestException as e:
                self.logger.warning(f"Error making request to {url}: {str(e)}")
                last_error = f"Request error: {str(e)}"
                if attempt < max_retries - 1:
                    sleep_time = retry_delay * (2 ** attempt)
                    self.logger.info(f"Retrying in {sleep_time} seconds...")
                    sleep(sleep_time)
                    continue
                return None
                
            except Exception as e:
                self.logger.error(f"Unexpected error accessing {url}: {str(e)}")
                last_error = f"Unexpected error: {str(e)}"
                if attempt < max_retries - 1:
                    sleep_time = retry_delay * (2 ** attempt)
                    self.logger.info(f"Retrying in {sleep_time} seconds...")
                    sleep(sleep_time)
                return None
        
        self.logger.error(f"All retry attempts failed for {url}")
        if last_error:
            self.logger.error(f"Last error: {last_error}")
            return None

    def _get_api_url(self):
        """Get the correct API base URL based on the instance type (public or private)"""
        parsed = urlparse(self.base_url)
        netloc = parsed.netloc.lower()
        if netloc == 'github.ibm.com':
            # For enterprise GitHub, ensure we're using the API endpoint
            if '/api/v3' not in self.base_url:
                domain = "/".join(self.base_url.split("/")[:3])
                return f"{domain}/api/v3"
            return self.base_url
        elif netloc == 'github.com':
            return "https://api.github.com"
        else:
            # For other enterprise hosts, try to use /api/v3
            if '/api/v3' not in self.base_url:
                domain = "/".join(self.base_url.split("/")[:3])
                return f"{domain}/api/v3"
            return self.base_url

    def _add_team_member_activity_if_not_exists(self, team_id, member_name, activity_type, activity_date, repo_id, batch_id):
        """Add team member activity only if it doesn't already exist"""
        try:
            # Check if this activity already exists
            existing = GitHubTeamMemberActivity.query.filter_by(
                team_id=team_id,
                member_name=member_name,
                activity_type=activity_type,
                activity_date=activity_date,
                repo_id=repo_id,
                batch_id=batch_id
            ).first()
            
            if not existing:
                activity = GitHubTeamMemberActivity(
                    team_id=team_id,
                    member_name=member_name,
                    activity_type=activity_type,
                    activity_date=activity_date,
                    repo_id=repo_id,
                    batch_id=batch_id,
                )
                db.session.add(activity)
                return True
            return False
        except Exception as e:
            self.logger.error(f"Error checking/adding team member activity: {str(e)}")
            return False

    def get_repositories(self):
        """Fetch repositories from GitHub API (public or private)"""
        try:
            self.base_url = self.base_url.strip().rstrip('/')
            parsed = urlparse(self.base_url)
            if parsed.scheme not in ('http', 'https'):
                raise Exception("Invalid URL scheme. Use http or https.")
            netloc = parsed.netloc.lower()
            path_parts = [p for p in parsed.path.split('/') if p]
            if netloc == 'github.ibm.com':
                if len(path_parts) != 1:
                    raise Exception("Invalid GitHub organization URL. Please use the format: https://github.ibm.com/{org}")
                org = path_parts[0]
                base_domain = f"{parsed.scheme}://{parsed.netloc}"
                url = f"{base_domain}/api/v3/orgs/{org}/repos"
                self.logger.info(f"Enterprise with org: {url}")
            elif netloc == 'github.com':
                if len(path_parts) != 1:
                    raise Exception("Invalid GitHub organization URL. Please use the format: https://github.com/{org}")
                org = path_parts[0]
                url = f"https://api.github.com/orgs/{org}/repos"
                self.logger.info(f"Public GitHub with org: {url}")
            else:
                # Other enterprise hosts
                if len(path_parts) != 1:
                    raise Exception(f"Invalid GitHub organization URL. Please use the format: https://{netloc}/{{org}}")
                org = path_parts[0]
                base_domain = f"{parsed.scheme}://{parsed.netloc}"
                url = f"{base_domain}/api/v3/orgs/{org}/repos"
                self.logger.info(f"Enterprise (custom) with org: {url}")
            # Fetch all repositories with pagination
            repos = []
            page = 1
            per_page = 30
            self.logger.info(f"Making API request to: {url}")
            self.logger.info(f"Using headers: Authorization: Bearer {self.api_token[:10]}...")
            while True:
                paginated_url = f"{url}?per_page={per_page}&page={page}"
                response = requests.get(paginated_url, headers=self.headers, timeout=15, verify=False)
                self.logger.info(f"API Response Status: {response.status_code}")
                if response.status_code != 200:
                    self.logger.info(f"API Response Text: {response.text[:500]}")
                    if response.status_code == 404:
                        raise Exception(f"Organization not found or no access. Please verify:\n1. Organization name is correct\n2. Your token has access to the organization\n3. URL format: https://{netloc}/{{org}}")
                response.raise_for_status()
                page_repos = response.json()
                self.logger.info(f"Found {len(page_repos)} repositories on page {page}")
                if not page_repos:
                    break
                repos.extend(page_repos)
                if len(page_repos) < per_page:
                    break
                page += 1
                if page > 10:
                    self.logger.info("Reached maximum page limit")
                    break
            self.logger.info(f"Total repositories found: {len(repos)}")
            repo_list = [{'name': repo['name'], 'url': repo['html_url']} for repo in repos]
            for repo in repo_list[:5]:
                self.logger.info(f"  {repo['name']}: {repo['url']}")
            return repo_list
        except requests.exceptions.RequestException as e:
            self.logger.error(f"HTTP Error fetching repositories: {str(e)}")
            raise Exception(f"Failed to fetch repositories: {str(e)}")
        except Exception as e:
            self.logger.error(f"General error fetching repositories: {str(e)}")
            raise Exception(f"Failed to fetch repositories: {str(e)}")

    def fetch_metrics(self, team_id):
        """Fetch all GitHub metrics for a team sequentially"""
        try:
            self.logger.info(f"Starting GitHub metrics collection for team {team_id}")

            # First scan for repositories
            self._scan_repositories(team_id)
            self.logger.info(f"Repository scan completed")
            
            # Then fetch metrics for ALL repositories regardless of selection status
            repositories = Repository.query.filter_by(team_id=team_id).all()
            self.logger.info(f"Processing metrics for {len(repositories)} repositories")
            
            # Process repositories sequentially
            for repo in repositories:
                try:
                    self.logger.info(f"Processing repository: {repo.name}")
                    
                    # Ensure any existing transaction is rolled back
                    if db.session.is_active:
                        self.logger.info(f"Rolling back existing transaction before processing {repo.name}")
                        db.session.rollback()
                    
                    # Parse repository URL to extract organization and repo name
                    repo_url_parts = repo.url.split("/")
                    if len(repo_url_parts) >= 2:
                        owner = repo_url_parts[-2]
                        repo_name = repo_url_parts[-1]
                    else:
                        owner = repo.name
                        repo_name = repo.name

                    # Determine correct API base URL
                    base_url = self._get_api_url()
                    
                    # Fetch pull requests
                    self._fetch_pull_requests(team_id, base_url, owner, repo_name)
                    
                    # Fetch commits
                    self._fetch_commits(team_id, base_url, owner, repo_name)
                    
                    # Fetch contributors
                    self._fetch_contributors(team_id, base_url, owner, repo_name)
                    
                    # Fetch languages
                    self._fetch_languages(team_id, base_url, owner, repo_name)
                    
                    # Fetch repository details
                    self._fetch_repository_details(team_id, base_url, owner, repo_name)
                    
                    # Commit the transaction
                    db.session.commit()
                    
                    self.logger.info(f"Successfully processed repository: {repo.name}")
                    
                except Exception as e:
                    # Rollback on error
                    if db.session.is_active:
                        db.session.rollback()
                    self.logger.error(f"Error processing repository {repo.name}: {str(e)}")
                    # Continue with next repository instead of failing completely
                    continue
                    
            self.logger.info(f"GitHub metrics collection completed for team {team_id}")
                
        except Exception as e:
            # Final rollback if needed
            if db.session.is_active:
                db.session.rollback()
            self.logger.error(f"Error in GitHub metrics collection: {str(e)}")
            raise

    def _scan_repositories(self, team_id):
        """Scan and update repository list without modifying selection status"""
        try:
            # Get repositories from GitHub
            github_repos = self.get_repositories()
            if not github_repos:
                self.logger.warning(f"No repositories found in GitHub")
                return
                
            self.logger.info(f"Found {len(github_repos)} repositories in GitHub")
            
            # Ensure any existing transaction is rolled back
            if db.session.is_active:
                self.logger.info("Rolling back existing transaction before starting repository scan")
                db.session.rollback()
            
            # Get existing repositories
            existing_repos = Repository.query.filter_by(team_id=team_id).all()
            existing_repo_map = {repo.name: repo for repo in existing_repos}
            
            # Track changes
            added_count = 0
            updated_count = 0
            
            # Update repository list
            for repo in github_repos:
                repo_name = repo["name"]
                if repo_name in existing_repo_map:
                    # Update URL only, preserve selection status
                    existing_repo = existing_repo_map[repo_name]
                    if existing_repo.url != repo["url"]:
                        existing_repo.url = repo["url"]
                        updated_count += 1
                else:
                    # Add new repository as unselected
                    new_repo = Repository(
                        team_id=team_id,
                        name=repo_name,
                        url=repo["url"],
                        selected=False  # New repos are unselected by default
                    )
                    db.session.add(new_repo)
                    added_count += 1
            
            # Commit the transaction
            db.session.commit()
            self.logger.info(f"Repository scan completed: {added_count} added, {updated_count} updated")
            
        except Exception as e:
            # Rollback on error
            if db.session.is_active:
                db.session.rollback()
            self.logger.error(f"Error scanning repositories: {str(e)}")
            raise

    def _fetch_repository_metrics(self, team_id, repo):
        """Fetch metrics for a specific repository"""
        try:
            # Parse repository URL to extract organization and repo name
            repo_url_parts = repo.url.split("/")
            if len(repo_url_parts) >= 2:
                owner = repo_url_parts[-2]  # Organization (e.g., PML-Development)
                repo_name = repo_url_parts[-1]  # Repository name
            else:
                owner = repo.name
                repo_name = repo.name

            # Determine correct API base URL
            base_url = self._get_api_url()
            
            # Fetch pull requests
            self._fetch_pull_requests(team_id, base_url, owner, repo_name)
            
            # Fetch commits
            self._fetch_commits(team_id, base_url, owner, repo_name)
            
            # Fetch contributors
            self._fetch_contributors(team_id, base_url, owner, repo_name)
            
            # Fetch languages
            self._fetch_languages(team_id, base_url, owner, repo_name)
            
            # Fetch repository details
            self._fetch_repository_details(team_id, base_url, owner, repo_name)
            
        except Exception as e:
            # Log error but continue with other repositories
            self.logger.error(f"Error fetching metrics for {repo.name}: {str(e)}")
            raise

    def _get_last_successful_timestamp(self, repo_id, feature_type):
        """Get the timestamp of the last successful record for a feature type.
        
        Args:
            repo_id: The ID of the repository
            feature_type: The type of feature ('commit', 'pull_request', 'review', etc.)
            
        Returns:
            datetime: The timestamp of the last successful record, or None if no records exist
        """
        try:

            if feature_type == 'commit':
                last_record = GitHubCommit.query.filter_by(repo_id=repo_id).order_by(GitHubCommit.commit_date.desc()).first()
                if last_record and last_record.commit_date:
                    self.logger.info(f"Found last commit timestamp for repo {repo_id}: {last_record.commit_date}")
                    return last_record.commit_date.isoformat()
                return None
                
            elif feature_type == 'pull_request':
                last_record = GitHubPullRequest.query.filter_by(repo_id=repo_id).order_by(GitHubPullRequest.created_at.desc()).first()
                if last_record and last_record.created_at:
                    self.logger.info(f"Found last PR timestamp for repo {repo_id}: {last_record.created_at}")
                    return last_record.created_at.isoformat()
                return None
                
            elif feature_type == 'review':
                last_record = GitHubPullRequestReview.query.filter_by(repo_id=repo_id).order_by(GitHubPullRequestReview.submitted_at.desc()).first()
                if last_record and last_record.submitted_at:
                    self.logger.info(f"Found last review timestamp for repo {repo_id}: {last_record.submitted_at}")
                    return last_record.submitted_at.isoformat()
                return None
                
            else:
                self.logger.warning(f"Unknown feature type: {feature_type}")
                return None
        except Exception as e:
            self.logger.error(f"Error getting last successful timestamp for {feature_type}: {str(e)}")
            return None

    def _fetch_pull_requests(self, team_id, base_url, owner, repo_name):
        """Fetch pull request metrics for a repository with delta logic"""
        from database_new import db
        try:
            # Get repository from our database
            repo = Repository.query.filter_by(
                team_id=team_id,
                name=repo_name
            ).first()
            if not repo:
                self.logger.error(f"Repository {repo_name} not found in database")
                return

            params = {
                'state': 'all',
                'per_page': 100,
                'page': 1
            }

            # Delta logic: use latest PR created_at as since, else 365-day cutoff
            last_pr = GitHubPullRequest.query.filter_by(repo_id=repo.id).order_by(GitHubPullRequest.created_at.desc()).first()
            if last_pr and last_pr.created_at:
                params['since'] = last_pr.created_at.isoformat()
                self.logger.info(f"Delta PR fetch: using since={params['since']}")
            else:
                cutoff_date = datetime.utcnow() - timedelta(days=365)
                params['since'] = cutoff_date.isoformat() + 'Z'
                self.logger.info(f"Initial PR fetch: using since={params['since']}")

            total_prs = 0
            page = 1

            while True:
                params['page'] = page
                self.logger.info(f"Fetching PRs page {page} for {repo_name}")
                response = self._make_request(f"{base_url}/repos/{owner}/{repo_name}/pulls", params)
                if response is None:
                    self.logger.error(f"Failed to get response from API for {repo_name} PRs page {page}")
                    break
                prs = response
                if not isinstance(prs, list):
                    self.logger.warning(f"Expected list response but got {type(prs)} for {repo_name} PRs")
                    break
                if not prs:
                    self.logger.info(f"No more PRs to fetch for {repo_name}")
                    break
                self.logger.info(f"Processing {len(prs)} PRs from page {page}")
                total_prs += len(prs)
                for pr in prs:
                    try:
                        if not isinstance(pr, dict):
                            self.logger.warning(f"Invalid PR data format: {pr}")
                            continue
                        pr_number = pr.get('number')
                        if not pr_number:
                            self.logger.warning(f"PR missing number: {pr}")
                            continue
                        existing_pr = GitHubPullRequest.query.filter_by(
                            repo_id=repo.id,
                            pr_number=pr_number
                        ).first()
                        pr_data = {
                            'team_id': team_id,
                            'repo_id': repo.id,
                            'repository': f"{owner}/{repo_name}",
                            'pr_number': pr_number,
                            'title': pr.get('title', ''),
                            'state': pr.get('state', ''),
                            'created_at': datetime.strptime(pr['created_at'], '%Y-%m-%dT%H:%M:%SZ') if pr.get('created_at') else None,
                            'updated_at': datetime.strptime(pr['updated_at'], '%Y-%m-%dT%H:%M:%SZ') if pr.get('updated_at') else None,
                            'closed_at': datetime.strptime(pr['closed_at'], '%Y-%m-%dT%H:%M:%SZ') if pr.get('closed_at') else None,
                            'merged_at': datetime.strptime(pr['merged_at'], '%Y-%m-%dT%H:%M:%SZ') if pr.get('merged_at') else None,
                            'author_name': pr.get('user', {}).get('login', ''),
                            'author_email': pr.get('user', {}).get('email', ''),
                            'batch_id': str(uuid.uuid4())
                        }
                        if existing_pr:
                            # Update state and other fields if changed
                            updated = False
                            for key, value in pr_data.items():
                                if getattr(existing_pr, key, None) != value:
                                    setattr(existing_pr, key, value)
                                    updated = True
                            if updated:
                                db.session.commit()
                        else:
                            new_pr = GitHubPullRequest(**pr_data)
                            db.session.add(new_pr)
                            db.session.commit()
                    except Exception as e:
                        self.logger.error(f"Error processing PR {pr.get('number', 'unknown')}: {str(e)}")
                        db.session.rollback()
                        continue
                page += 1
            try:
                db.session.commit()
                self.logger.info(f"Successfully processed {total_prs} PRs for {repo_name}")
            except Exception as e:
                db.session.rollback()
                self.logger.error(f"Error in final commit: {str(e)}")
        except Exception as e:
            db.session.rollback()
            self.logger.error(f"Error fetching pull requests for {repo_name}: {str(e)}")
            raise

    def _fetch_commits(self, team_id, base_url, owner, repo_name):
        """Fetch commit metrics for a repository"""
        from database_new import db
        
        try:
            # Get repository from our database
            repo = Repository.query.filter_by(
                team_id=team_id,
                name=repo_name
            ).first()
            
            if not repo:
                self.logger.error(f"Repository {repo_name} not found in database")
                return

            # Get the last successful commit timestamp for this repo
            last_commit = GitHubCommit.query.filter_by(
                team_id=team_id,
                repository_name=f"{owner}/{repo_name}"
            ).order_by(GitHubCommit.commit_date.desc()).first()

            params = {
                'per_page': 100,
                'page': 1
            }

            # Limit to last 365 days if no previous commit
            if last_commit:
                self.logger.info(f"Found last commit timestamp for {repo_name}: {last_commit.commit_date}")
                params['since'] = last_commit.commit_date.isoformat()
            else:
                cutoff_date = datetime.utcnow() - timedelta(days=365)
                print(f"DEBUG:_fetch_commits Cutoff date: {cutoff_date}")
                params['since'] = cutoff_date.isoformat() + 'Z'

            total_commits = 0
            page = 1
            batch_id = str(uuid.uuid4())

            while True:
                params['page'] = page
                self.logger.info(f"Fetching commits page {page} for {repo_name}")
                
                response = self._make_request(f"{base_url}/repos/{owner}/{repo_name}/commits", params)
                if response is None:  # Check explicitly for None
                    self.logger.error(f"Failed to get response from API for {repo_name} commits page {page}")
                    break

                commits = response
                if not isinstance(commits, list):
                    self.logger.warning(f"Expected list response but got {type(commits)} for {repo_name} commits")
                    break

                if not commits:  # Empty list means no more commits
                    self.logger.info(f"No more commits to fetch for {repo_name}")
                    break

                self.logger.info(f"Processing {len(commits)} commits from page {page}")
                total_commits += len(commits)

                # Process each commit
                self.logger.info(f"Committed batch of commits for {repo_name}")
                for commit in commits:
                    try:
                        if not isinstance(commit, dict):
                            self.logger.warning(f"Invalid commit data format: {commit}")
                            continue
                            
                        sha = commit.get('sha')
                        if not sha:
                            self.logger.warning(f"Commit missing SHA: {commit}")
                            continue
                        
                        # Fetch detailed commit info for stats
                        additions = None
                        deletions = None
                        total_changes = None
                        try:
                            commit_detail_url = f"{base_url}/repos/{owner}/{repo_name}/commits/{sha}"
                            commit_detail = self._make_request(commit_detail_url)
                            if commit_detail and isinstance(commit_detail, dict):
                                stats = commit_detail.get('stats', {})
                                additions = stats.get('additions')
                                deletions = stats.get('deletions')
                                total_changes = stats.get('total')
                        except Exception as e:
                            self.logger.warning(f"Failed to fetch commit stats for {sha}: {e}")
                        
                        # Get commit details
                        commit_data = commit.get('commit', {})
                        if not isinstance(commit_data, dict):
                            self.logger.warning(f"Invalid commit details format for SHA {sha}")
                            continue
                        
                        # Get author details safely
                        author_data = commit_data.get('author', {})
                        if not isinstance(author_data, dict):
                            self.logger.warning(f"Invalid author data format for SHA {sha}")
                            continue

                        try:
                            # Check if commit already exists
                            existing_commit = GitHubCommit.query.filter_by(
                                repo_id=repo.id,
                                sha=sha
                            ).first()
                            
                            commit_record_data = {
                                'team_id': team_id,
                                'repo_id': repo.id,
                                'repository_name': f"{owner}/{repo_name}",
                                'sha': sha,
                                'author_name': author_data.get('name', ''),
                                'author_email': author_data.get('email'),
                                'commit_date': datetime.strptime(author_data.get('date', ''), '%Y-%m-%dT%H:%M:%SZ') if author_data.get('date') else None,
                                'message': commit_data.get('message', ''),
                                'additions': additions,
                                'deletions': deletions,
                                'total_changes': total_changes,
                                'batch_id': batch_id
                            }

                            if existing_commit:
                                # Update existing commit
                                for key, value in commit_record_data.items():
                                    setattr(existing_commit, key, value)
                            else:
                                # Create new commit record
                                new_commit = GitHubCommit(**commit_record_data)
                                db.session.add(new_commit)

                            # Commit every 100 records to avoid memory issues
                            if total_commits % 100 == 0:
                                try:
                                    db.session.commit()
                                except Exception as e:
                                    db.session.rollback()
                                    self.logger.error(f"Error committing batch: {str(e)}")
                                    continue

                        except (KeyError, ValueError) as e:
                            self.logger.warning(f"Error parsing commit data for SHA {sha}: {str(e)}")
                            self.logger.info(f"Commit Data: {commit}")
                            continue

                    except Exception as e:
                        self.logger.error(f"Error processing commit {commit.get('sha', 'unknown')}: {str(e)}")
                        continue

                # Move to next page
                page += 1

            # Final commit for any remaining records
            try:
                db.session.commit()
                self.logger.info(f"Successfully processed {total_commits} commits for {repo_name}")
            except Exception as e:
                db.session.rollback()
                self.logger.error(f"Error in final commit: {str(e)}")

        except Exception as e:
            db.session.rollback()
            self.logger.error(f"Error fetching commits for {repo_name}: {str(e)}")
            raise

    def _fetch_contributors(self, team_id, base_url, owner, repo_name):
        """Fetch contributor metrics for a repository"""
        from database_new import db
        
        try:
            # Get repository from our database
            repo = Repository.query.filter_by(
                team_id=team_id,
                name=repo_name
            ).first()
            
            if not repo:
                self.logger.error(f"Repository {repo_name} not found in database")
                return
                
            params = {
                'per_page': 100,
                'page': 1,
                'anon': 0  # Only authenticated contributors
            }

            total_contributors = 0
            page = 1
            batch_id = str(uuid.uuid4())

            while True:
                params['page'] = page
                self.logger.info(f"Fetching contributors page {page} for {repo_name}")
                
                response = self._make_request(f"{base_url}/repos/{owner}/{repo_name}/contributors", params)
                if response is None:  # Check explicitly for None
                    self.logger.error(f"Failed to get response from API for {repo_name} contributors page {page}")
                    break

                contributors = response
                if not isinstance(contributors, list):
                    self.logger.warning(f"Expected list response but got {type(contributors)} for {repo_name} contributors")
                    break

                if not contributors:  # Empty list means no more contributors
                    self.logger.info(f"No more contributors to fetch for {repo_name}")
                    break

                self.logger.info(f"Processing {len(contributors)} contributors from page {page}")
                total_contributors += len(contributors)

                # Process each contributor
                for contributor in contributors:
                    try:
                        if not isinstance(contributor, dict):
                            self.logger.warning(f"Invalid contributor data format: {contributor}")
                            continue
                            
                        username = contributor.get('login')
                        if not username:
                            self.logger.warning(f"Contributor missing username: {contributor}")
                            continue

                        try:
                            # Check if contributor already exists
                            existing_contributor = GitHubContributor.query.filter_by(
                                repo_id=repo.id,
                                username=username
                            ).first()
                            
                            contributor_data = {
                                'team_id': team_id,
                                'repo_id': repo.id,
                                'repository': f"{owner}/{repo_name}",
                                'username': username,
                                'contributions': contributor.get('contributions', 0),
                                'batch_id': batch_id
                            }

                            if existing_contributor:
                                # Update existing contributor
                                for key, value in contributor_data.items():
                                    setattr(existing_contributor, key, value)
                            else:
                                # Create new contributor record
                                new_contributor = GitHubContributor(**contributor_data)
                                db.session.add(new_contributor)

                            # Commit every 100 records to avoid memory issues
                            if total_contributors % 100 == 0:
                                try:
                                    db.session.commit()
                                    self.logger.info(f"Committed batch of contributors for {repo_name}")
                                except Exception as e:
                                    db.session.rollback()
                                    self.logger.error(f"Error committing batch: {str(e)}")
                                    continue

                        except (KeyError, ValueError) as e:
                            self.logger.warning(f"Error parsing contributor data for {username}: {str(e)}")
                            self.logger.info(f"Contributor Data: {contributor}")
                            continue
                            
                    except Exception as e:
                        self.logger.error(f"Error processing contributor {contributor.get('login', 'unknown')}: {str(e)}")
                        continue

                # Move to next page
                page += 1

            # Final commit for any remaining records
            try:
                db.session.commit()
                self.logger.info(f"Successfully processed {total_contributors} contributors for {repo_name}")
            except Exception as e:
                db.session.rollback()
                self.logger.error(f"Error in final commit: {str(e)}")

        except Exception as e:
            db.session.rollback()
            self.logger.error(f"Error fetching contributors for {repo_name}: {str(e)}")
            raise

    def _fetch_languages(self, team_id, base_url, owner, repo_name):
        """Fetch language metrics for a repository"""
        from database_new import db
        
        try:
            # Get repository from our database
            repo = Repository.query.filter_by(
                team_id=team_id,
                name=repo_name
            ).first()
            
            if not repo:
                self.logger.error(f"Repository {repo_name} not found in database")
                return

            self.logger.info(f"Fetching languages for {repo_name}")
            response = self._make_request(f"{base_url}/repos/{owner}/{repo_name}/languages")
            if response is None:  # Check explicitly for None
                self.logger.error(f"Failed to get response from API for {repo_name} languages")
                return

            languages = response
            if not isinstance(languages, dict):
                self.logger.warning(f"Expected dict response but got {type(languages)} for {repo_name} languages")
                self.logger.info(f"Response: {languages}")
                return

            self.logger.info(f"Processing {len(languages)} languages for {repo_name}")
            batch_id = str(uuid.uuid4())

            try:
                # First, delete existing language records for this repo
                GitHubLanguage.query.filter_by(repo_id=repo.id).delete()
                
                # Calculate total bytes for percentage calculation
                total_bytes = sum(languages.values())

                # Add new language records
                for language_name, bytes_count in languages.items():
                    try:
                        if not isinstance(language_name, str) or not isinstance(bytes_count, (int, float)):
                            self.logger.warning(f"Invalid language data format: {language_name}: {bytes_count}")
                            continue
                            
                        # Calculate percentage
                        percentage = (bytes_count / total_bytes * 100) if total_bytes > 0 else 0
                            
                        language = GitHubLanguage(
                            repo_id=repo.id,
                            language_name=language_name,
                            bytes_of_code=bytes_count,
                            percentage=percentage,
                            batch_id=batch_id
                        )
                        db.session.add(language)

                    except Exception as e:
                        self.logger.error(f"Error processing language {language_name}: {str(e)}")
                        continue
                # Commit all changes
                db.session.commit()
                self.logger.info(f"Successfully processed languages for {repo_name}")
                
            except Exception as e:
                db.session.rollback()
                self.logger.error(f"Error saving languages for {repo_name}: {str(e)}")
                
        except Exception as e:
            db.session.rollback()
            self.logger.error(f"Error fetching languages for {repo_name}: {str(e)}")
            raise

    def _fetch_repository_details(self, team_id, base_url, owner, repo_name):
        """Fetch repository details"""
        from database_new import db
        
        try:
            response = self._make_request(f"{base_url}/repos/{owner}/{repo_name}")
            if not response:
                self.logger.error("Error fetching repository details: No response from API")
                return
                    
            repo_data = response

            # Update repository record
            repo = Repository.query.filter_by(
                    team_id=team_id,
                name=repo_name
            ).first()

            if repo:
                repo.description = repo_data.get('description', '')
                repo.stars = repo_data.get('stargazers_count', 0)
                repo.forks = repo_data.get('forks_count', 0)
                repo.open_issues = repo_data.get('open_issues_count', 0)
                repo.last_updated = datetime.strptime(repo_data['updated_at'], '%Y-%m-%dT%H:%M:%SZ')
                
                db.session.merge(repo)
                db.session.commit()

        except Exception as e:
            db.session.rollback()
            self.logger.error(f"Error fetching repository details: {str(e)}")
            raise

    def _estimate_lines_changed(self, pr):
        """Estimate lines changed based on PR characteristics"""
        title = pr.get("title", "").lower()

        # Base estimate
        base_lines = 50

        # Adjust based on keywords in title
        if any(keyword in title for keyword in ["fix", "bug", "patch", "hotfix"]):
            return base_lines // 2  # Bug fixes tend to be smaller
        elif any(
            keyword in title for keyword in ["feature", "add", "implement", "create"]
        ):
            return base_lines * 3  # Features tend to be larger
        elif any(
            keyword in title for keyword in ["refactor", "restructure", "reorganize"]
        ):
            return base_lines * 2  # Refactoring can be significant
        elif any(keyword in title for keyword in ["update", "modify", "change"]):
            return base_lines  # Updates are medium size
        elif any(keyword in title for keyword in ["test", "spec"]):
            return base_lines // 3  # Test changes tend to be smaller
        elif any(keyword in title for keyword in ["doc", "readme", "comment"]):
            return base_lines // 4  # Documentation changes are small
        else:
            return base_lines  # Default estimate
