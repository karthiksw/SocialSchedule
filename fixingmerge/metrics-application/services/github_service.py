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
)
from services.postgresql_metrics_service import postgresql_metrics_service


class GitHubService:
    def __init__(self, base_url, api_token):
        self.base_url = base_url.rstrip("/")
        self.api_token = api_token
        self.headers = {
            "Authorization": f"Bearer {api_token}",
            "Accept": "application/vnd.github.v3+json",
        }

    def _make_request(self, url, params=None):
        """Make a request to the GitHub API"""
        try:
            response = requests.get(
                url, headers=self.headers, params=params, timeout=30, verify=False
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error making request to {url}: {str(e)}")
            return None

    def _get_api_url(self):
        """Convert base URL to API URL"""
        if "github.ibm.com" in self.base_url:
            return "https://github.ibm.com/api/v3"
        return "https://api.github.com"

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
            print(f"Error checking/adding team member activity: {str(e)}")
            return False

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
        """Fetch all GitHub metrics for a team"""
        try:
            print(f"🔄 Starting GitHub metrics collection for team {team_id}")
            
            # First scan for repositories
            self._scan_repositories(team_id)
            print("✅ Repository scan completed")
            
            # Then fetch metrics for ALL repositories regardless of selection status
            repositories = Repository.query.filter_by(team_id=team_id).all()
            print(f"📊 Processing metrics for {len(repositories)} repositories")
            
            for repo in repositories:
                try:
                    print(f"📈 Fetching metrics for repository: {repo.name}")
                    self._fetch_repository_metrics(team_id, repo)
                    
                except Exception as e:
                    print(f"❌ Error processing repository {repo.name}: {str(e)}")
                    continue
                    
            print(f"✅ GitHub metrics collection completed for team {team_id}")
                
        except Exception as e:
            print(f"❌ Error in GitHub metrics collection: {str(e)}")
            raise

    def _scan_repositories(self, team_id):
        """Scan and update repository list without modifying selection status"""
        try:
            # Get repositories from GitHub
            github_repos = self.get_repositories()
            if not github_repos:
                print("⚠️ No repositories found in GitHub")
                return
                
            print(f"📝 Found {len(github_repos)} repositories in GitHub")
            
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
            
            db.session.commit()
            print(f"✅ Repository scan completed: {added_count} added, {updated_count} updated")
            
        except Exception as e:
            print(f"❌ Error scanning repositories: {str(e)}")
            db.session.rollback()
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
            print(f"Error fetching metrics for {repo.name}: {str(e)}")

    def _fetch_pull_requests(self, team_id, base_url, owner, repo):
        try:
            repo_obj = Repository.query.filter_by(team_id=team_id, name=repo).first()
            if not repo_obj:
                print(f"Repository object not found for {repo}")
                return
            url = f"{base_url}/repos/{owner}/{repo}/pulls?state=all"
            response = requests.get(url, headers=self.headers, timeout=30, verify=False)
            response.raise_for_status()
            prs = response.json()
            pr_id_map = {}
            
            print(f"📊 Found {len(prs)} pull requests for {repo}")
            
            for pr in prs:
                try:
                    # Check if this PR already exists
                    existing_pr = GitHubPullRequest.query.filter_by(
                        repo_id=repo_obj.id,
                        pr_number=pr.get("number"),
                        batch_id="manual"
                    ).first()
                    
                    if existing_pr:
                        # Use existing PR ID for reviews
                        pr_id_map[pr.get("number")] = existing_pr.id
                        continue
                    
                    # Create new PR record
                    pr_obj = GitHubPullRequest(
                        repo_id=repo_obj.id,
                        pr_number=pr.get("number"),
                        title=pr.get("title"),
                        state=pr.get("state"),
                        created_at=pr.get("created_at"),
                        updated_at=pr.get("updated_at"),
                        closed_at=pr.get("closed_at"),
                        merged_at=pr.get("merged_at"),
                        author_name=pr.get("user", {}).get("login"),
                        batch_id="manual",
                    )
                    db.session.add(pr_obj)
                    db.session.flush()  # get pr_obj.id
                    pr_id_map[pr.get("number")] = pr_obj.id
                    
                    # Team member activity for PR
                    if pr.get("user", {}).get("login"):
                        self._add_team_member_activity_if_not_exists(
                            team_id=team_id,
                            member_name=pr.get("user", {}).get("login"),
                            activity_type="pr_opened",
                            activity_date=pr.get("created_at"),
                            repo_id=repo_obj.id,
                            batch_id="manual"
                        )
                    
                    # Fetch and insert reviews for this PR
                    reviews_url = (
                        f"{base_url}/repos/{owner}/{repo}/pulls/{pr.get('number')}/reviews"
                    )
                    reviews_response = requests.get(
                        reviews_url, headers=self.headers, timeout=15, verify=False
                    )
                    if reviews_response.status_code == 200:
                        reviews = reviews_response.json()
                        print(f"📊 Found {len(reviews)} reviews for PR #{pr.get('number')}")
                        
                        for review in reviews:
                            try:
                                # Check if this review already exists
                                existing_review = GitHubPullRequestReview.query.filter_by(
                                    pr_id=pr_obj.id,
                                    reviewer_name=review.get("user", {}).get("login"),
                                    state=review.get("state"),
                                    submitted_at=review.get("submitted_at"),
                                    batch_id="manual"
                                ).first()
                                
                                if existing_review:
                                    continue
                                
                                review_obj = GitHubPullRequestReview(
                                    pr_id=pr_obj.id,
                                    reviewer_name=review.get("user", {}).get("login"),
                                    state=review.get("state"),
                                    submitted_at=review.get("submitted_at"),
                                    batch_id="manual",
                                )
                                db.session.add(review_obj)
                                
                                # Team member activity for review
                                if review.get("user", {}).get("login"):
                                    self._add_team_member_activity_if_not_exists(
                                        team_id=team_id,
                                        member_name=review.get("user", {}).get("login"),
                                        activity_type="pr_reviewed",
                                        activity_date=review.get("submitted_at"),
                                        repo_id=repo_obj.id,
                                        batch_id="manual"
                                    )
                            except Exception as review_error:
                                print(f"Error processing review: {str(review_error)}")
                                # Continue with next review
                                continue
                                
                except Exception as pr_error:
                    print(f"Error processing PR #{pr.get('number')}: {str(pr_error)}")
                    # Continue with next PR
                    continue
            
            # Commit all changes
            db.session.commit()
            print(f"✅ Successfully stored {len(prs)} PRs for {repo}")
            
        except Exception as e:
            print(f"Error fetching pull requests: {str(e)}")
            db.session.rollback()

    def _fetch_commits(self, team_id, base_url, owner, repo):
        """Fetch commit metrics using repository stats API for better performance"""
        try:
            repo_obj = Repository.query.filter_by(team_id=team_id, name=repo).first()
            if not repo_obj:
                print(f"Repository object not found for {repo}")
                return

            # First delete existing commits for this repo and batch_id
            GitHubCommit.query.filter_by(
                repo_id=repo_obj.id, batch_id="manual"
            ).delete()
            db.session.commit()

            # Use paginated commits API for exact count
            page = 1
            per_page = 100
            all_commits = []

            while True:
                url = f"{base_url}/repos/{owner}/{repo}/commits"
                params = {"per_page": per_page, "page": page}
                response = self._make_request(url, params=params)

                if not response or not isinstance(response, list):
                    print(f"❌ Invalid response from GitHub API: {response}")
                    break

                if len(response) == 0:
                    break

                all_commits.extend(response)
                print(f"📥 Fetched {len(response)} commits from page {page}")

                if len(response) < per_page:
                    break

                page += 1
                if page > 10:  # Limit to 1000 commits
                    break

            print(f"📊 Total commits fetched: {len(all_commits)}")

            # Process commits and store in database
            for commit in all_commits:
                try:
                    commit_data = commit.get("commit", {})
                    author = commit_data.get("author", {})

                    # Calculate changes
                    stats = commit.get("stats", {})
                    additions = stats.get("additions", 0)
                    deletions = stats.get("deletions", 0)
                    total_changes = additions + deletions

                    # Create commit record
                    commit_obj = GitHubCommit(
                        repo_id=repo_obj.id,
                        sha=commit.get("sha"),
                        author_name=author.get("name"),
                        author_email=author.get("email"),
                        commit_date=author.get("date"),
                        message=commit_data.get("message"),
                        additions=additions,
                        deletions=deletions,
                        total_changes=total_changes,
                        batch_id="manual",
                    )
                    db.session.add(commit_obj)

                    # Team member activity for commit
                    if author.get("name"):
                        self._add_team_member_activity_if_not_exists(
                            team_id=team_id,
                            member_name=author.get("name"),
                            activity_type="commit",
                            activity_date=author.get("date"),
                            repo_id=repo_obj.id,
                            batch_id="manual"
                        )
                except Exception as commit_error:
                    print(f"Error processing commit {commit.get('sha', 'unknown')}: {str(commit_error)}")
                    continue

            db.session.commit()
            print(f"✅ Successfully stored {len(all_commits)} commits for {repo}")

        except Exception as e:
            print(f"Error fetching commits: {str(e)}")
            db.session.rollback()

    def _fetch_contributors(self, team_id, base_url, owner, repo):
        """Fetch contributor metrics and store in GitHubTeamMemberActivity table instead of Metric table"""
        try:
            url = f"{base_url}/repos/{owner}/{repo}/contributors"
            response = requests.get(url, headers=self.headers, timeout=15, verify=False)
            response.raise_for_status()
            contributors = response.json()
            
            repo_obj = Repository.query.filter_by(team_id=team_id, name=repo).first()
            if not repo_obj:
                print(f"Repository object not found for {repo}")
                return
                
            for contrib in contributors:
                try:
                    self._add_team_member_activity_if_not_exists(
                        team_id=team_id,
                        member_name=contrib["login"],
                        activity_type="contributor",
                        activity_date=datetime.utcnow(),
                        repo_id=repo_obj.id,
                        batch_id="manual"
                    )
                except Exception as contrib_error:
                    print(f"Error processing contributor {contrib.get('login', 'unknown')}: {str(contrib_error)}")
                    continue
                    
            db.session.commit()
            print(f"✅ Successfully stored {len(contributors)} contributors for {repo}")
        except Exception as e:
            print(f"Error fetching contributors: {str(e)}")

    def _fetch_languages(self, team_id, base_url, owner, repo):
        try:
            repo_obj = Repository.query.filter_by(team_id=team_id, name=repo).first()
            if not repo_obj:
                print(f"Repository object not found for {repo}")
                return

            # First delete existing language entries for this repo and batch_id
            GitHubLanguage.query.filter_by(
                repo_id=repo_obj.id, batch_id="manual"
            ).delete()
            db.session.commit()

            url = f"{base_url}/repos/{owner}/{repo}/languages"
            response = requests.get(url, headers=self.headers, timeout=15, verify=False)
            response.raise_for_status()
            languages = response.json()

            # Calculate total bytes for percentage
            total_bytes = sum(languages.values())

            for lang, bytes_of_code in languages.items():
                percentage = (
                    (bytes_of_code / total_bytes * 100) if total_bytes > 0 else 0
                )
                db.session.add(
                    GitHubLanguage(
                        repo_id=repo_obj.id,
                        language_name=lang,
                        bytes_of_code=bytes_of_code,
                        percentage=percentage,
                        batch_id="manual",
                    )
                )
            db.session.commit()
        except Exception as e:
            print(f"Error fetching languages: {str(e)}")
            db.session.rollback()

    def _fetch_code_statistics(self, team_id, base_url, owner, repo):
        """Fetch code statistics and store in GitHubLanguage table instead of Metric table"""
        try:
            stats_url = f"{base_url}/repos/{owner}/{repo}/languages"
            response = requests.get(stats_url, headers=self.headers)
            if response.status_code == 200:
                languages = response.json()
                repo_obj = Repository.query.filter_by(
                    team_id=team_id, name=repo
                ).first()
                for lang, bytes_of_code in languages.items():
                    db.session.add(
                        GitHubLanguage(
                            repo_id=repo_obj.id,
                            language_name=lang,
                            bytes_of_code=bytes_of_code,
                            percentage=None,
                            batch_id="manual",
                        )
                    )
                db.session.commit()
        except Exception as e:
            print(f"Error fetching code statistics: {e}")

    def _fetch_repository_details(self, team_id, base_url, owner, repo):
        """Fetch repository details and store as activity or skip Metric table"""
        try:
		# Optionally, store as activity or skip storing in Metric table
                # Example: store as GitHubTeamMemberActivity for repo creation
            repo_url = f"{base_url}/repos/{owner}/{repo}"
            response = requests.get(repo_url, headers=self.headers)
            if response.status_code == 200:
                repo_data = response.json()
                repo_obj = Repository.query.filter_by(team_id=team_id, name=repo).first()
                if repo_obj:
                    # Use the duplicate-checking method instead of direct insertion
                    self._add_team_member_activity_if_not_exists(
                        team_id=team_id,
                        member_name=repo_data.get("owner", {}).get("login", "unknown"),
                        activity_type="repo_details",
                        activity_date=repo_data.get("created_at", datetime.utcnow()),
                        repo_id=repo_obj.id,
                        batch_id="manual"
                    )
                    db.session.commit()
        except Exception as e:
            print(f"Error fetching repository details: {e}")
            db.session.rollback()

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

    def _store_metric(self, team_id, metric_type, metric_name, value, metadata=None):
        """Store metric directly in the metrics table"""
        try:
            # Create new metric record
            metric = Metric(
                team_id=team_id,
                source="github",
                metric_type=metric_type,
                metric_name=metric_name,
                value=json.dumps(value),
                metadata=metadata,
            )

            # Add and commit to database
            db.session.add(metric)
            db.session.commit()

            return metric.id
        except Exception as e:
            print(f"❌ Error storing GitHub metric: {e}")
            db.session.rollback()
            return None
