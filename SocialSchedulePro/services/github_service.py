import json
import requests
from datetime import datetime, timedelta
from urllib.parse import urlparse
from database_new import db
from flask import current_app
from models_new import MetricEnhanced, Repository
from services.postgresql_metrics_service import postgresql_metrics_service

class GitHubService:
    def __init__(self, base_url, api_token):
        # Transform base URL to API URL
        base_url = base_url.rstrip('/')
        if 'github.com' in base_url and 'github.ibm.com' not in base_url:
            self.base_url = 'https://api.github.com'
        else:
            # Enterprise GitHub
            if '/api/v3' in base_url:
                self.base_url = base_url
            else:
                url_parts = base_url.split('/')
                # Get domain part only (e.g., https://github.enterprise.com)
                base_domain = '/'.join(url_parts[:3])
                self.base_url = f'{base_domain}/api/v3'
        
        print(f"🔍 Initialized GitHub service with base URL: {self.base_url}")
        
        self.api_token = api_token
        self.headers = {
            'Authorization': f'token {api_token}',
            'Accept': 'application/vnd.github.v3+json',
            'User-Agent': 'SocialSchedulePro'  # Add User-Agent header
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
                    print(f"❌ API Response Text: {response.text[:500]}")
                    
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
        """Fetch comprehensive GitHub metrics and store in MetricEnhanced table"""
        print(f"🔄 Fetching GitHub metrics for team {team_id}")
        
        try:
            # Get selected repositories
            repositories = Repository.query.filter_by(team_id=team_id, selected=True).all()
            if not repositories:
                print("❌ No selected repositories found")
                return
            
            print(f"📁 Found {len(repositories)} selected repositories")
            
            # Clear old metrics to avoid duplicates
            MetricEnhanced.query.filter_by(team_id=team_id, source='github').delete()
            db.session.commit()
            
            metrics_stored = 0
            for repo in repositories:
                try:
                    print(f"📊 Processing repository: {repo.name}")
                    
                    # Extract owner and repo name from URL or name
                    if '/' in repo.name:
                        owner, repo_name = repo.name.split('/', 1)
                    else:
                        # Assume owner from URL or default
                        owner = self._extract_owner_from_url(repo.url) if repo.url else 'unknown'
                        repo_name = repo.name
                    
                    # Fetch existing metrics
                    self._fetch_commits_enhanced(team_id, owner, repo_name)
                    self._fetch_pull_requests_enhanced(team_id, owner, repo_name)
                    self._fetch_contributors_enhanced(team_id, owner, repo_name)
                    self._fetch_languages_enhanced(team_id, owner, repo_name)
                    
                    # Fetch new quality and complexity metrics
                    self._fetch_code_quality_metrics(team_id, owner, repo_name)
                    self._fetch_code_frequency_metrics(team_id, owner, repo_name)
                    self._fetch_file_change_patterns(team_id, owner, repo_name)
                    self._fetch_code_ownership_metrics(team_id, owner, repo_name)
                    
                    metrics_stored += 8  # 8 metric types per repo now (4 old + 4 new)
                    
                except Exception as e:
                    print(f"❌ Error processing repository {repo.name}: {e}")
                    continue
            
            print(f"✅ GitHub metrics collection completed: {metrics_stored} metrics stored")
            
        except Exception as e:
            print(f"❌ Error in GitHub metrics collection: {e}")
            db.session.rollback()
    
    def _fetch_commits_enhanced(self, team_id, owner, repo):
        """Fetch commit metrics and store individual commits with their actual Git timestamps"""
        try:
            url = f"{self.base_url}/repos/{owner}/{repo}/commits"
            params = {
                'since': (datetime.utcnow() - timedelta(days=365)).isoformat(),
                'per_page': 100
            }
            
            all_commits = []
            page = 1
            
            while page <= 10:  # Limit to 1000 commits max
                params['page'] = page
                response = requests.get(url, headers=self.headers, params=params)
                
                if response.status_code != 200:
                    print(f"❌ Commits API error: {response.status_code}")
                    break
                
                commits = response.json()
                if not commits:
                    break
                
                all_commits.extend(commits)
                page += 1
                
                if len(commits) < 100:  # Last page
                    break
            
            print(f"📊 Processing {len(all_commits)} commits for {repo}")
            
            # Store each commit individually with its actual Git timestamp
            stored_count = 0
            for commit in all_commits:
                try:
                    # Extract Git commit timestamp
                    git_commit_date = commit.get('commit', {}).get('author', {}).get('date')
                    if not git_commit_date:
                        print(f"⚠️ Skipping commit {commit.get('sha', 'unknown')} - no commit date")
                        continue
                    
                    # Parse Git timestamp
                    commit_timestamp = datetime.fromisoformat(git_commit_date.replace('Z', '+00:00'))
                    
                    # Prepare individual commit data
                    commit_data = {
                        'sha': commit.get('sha'),
                        'author_login': commit.get('author', {}).get('login') if commit.get('author') else None,
                        'author_name': commit.get('commit', {}).get('author', {}).get('name'),
                        'author_email': commit.get('commit', {}).get('author', {}).get('email'),
                        'commit_message': commit.get('commit', {}).get('message'),
                        'commit_date': git_commit_date,
                        'repository': repo,
                        'url': commit.get('html_url'),
                        
                        # Commit stats (if available)
                        'stats': {
                            'total': commit.get('stats', {}).get('total', 0) if commit.get('stats') else 0,
                            'additions': commit.get('stats', {}).get('additions', 0) if commit.get('stats') else 0,
                            'deletions': commit.get('stats', {}).get('deletions', 0) if commit.get('stats') else 0
                        },
                        
                        # Files changed (if available)
                        'files_changed': len(commit.get('files', [])) if commit.get('files') else 0
                    }
                    
                    # Store individual commit with its actual Git timestamp
                    metric = MetricEnhanced(
                        team_id=team_id,
                        source='github',
                        metric_type='commit',  # Individual commit (not 'commits' aggregate)
                        metric_name=f'{repo}_commit_{commit.get("sha", "unknown")[:8]}',
                        value=commit_data,
                        metric_metadata={
                            'repository': repo,
                            'owner': owner,
                            'collection_method': 'api',
                            'api_version': 'v3',
                            'commit_sha': commit.get('sha'),
                            'is_individual_commit': True
                        },
                        timestamp=commit_timestamp  # ✅ Use actual Git commit timestamp!
                    )
                    db.session.add(metric)
                    stored_count += 1
                    
                except Exception as e:
                    print(f"❌ Error processing commit {commit.get('sha', 'unknown')}: {e}")
                    continue
            
            db.session.commit()
            print(f"✅ Stored {stored_count} individual commits for {repo} with Git timestamps")
            
            # Also store aggregated summary for backward compatibility
            commit_summary = {
                'total_commits': len(all_commits),
                'developer_commits': {},
                'commits_by_month': {},
                'repository': repo,
                'latest_commit_date': max([c.get('commit', {}).get('author', {}).get('date') for c in all_commits if c.get('commit', {}).get('author', {}).get('date')], default=None),
                'earliest_commit_date': min([c.get('commit', {}).get('author', {}).get('date') for c in all_commits if c.get('commit', {}).get('author', {}).get('date')], default=None)
            }
            
            for commit in all_commits:
                # Developer stats
                if commit.get('author') and commit['author']:
                    developer = commit['author']['login']
                    commit_summary['developer_commits'][developer] = commit_summary['developer_commits'].get(developer, 0) + 1
                
                # Monthly distribution
                if commit.get('commit', {}).get('author', {}).get('date'):
                    commit_date = commit['commit']['author']['date'][:7]  # YYYY-MM
                    commit_summary['commits_by_month'][commit_date] = commit_summary['commits_by_month'].get(commit_date, 0) + 1
            
            # Store summary metric with current timestamp (for metadata/collection tracking)
            summary_metric = MetricEnhanced(
                team_id=team_id,
                source='github',
                metric_type='commits_summary',
                metric_name=f'{repo}_commits_summary',
                value=commit_summary,
                metric_metadata={
                    'repository': repo,
                    'owner': owner,
                    'collection_method': 'api',
                    'api_version': 'v3',
                    'is_aggregated_summary': True,
                    'individual_commits_count': stored_count
                },
                timestamp=datetime.utcnow()  # Collection time for summary
            )
            db.session.add(summary_metric)
            db.session.commit()
            
            print(f"✅ Stored commits summary for {repo}")
            
        except Exception as e:
            print(f"❌ Error fetching commits for {repo}: {e}")
            db.session.rollback()
    
    def _fetch_pull_requests_enhanced(self, team_id, owner, repo):
        """Fetch comprehensive pull request metrics including quality metrics and store in MetricEnhanced table"""
        try:
            url = f"{self.base_url}/repos/{owner}/{repo}/pulls"
            params = {'state': 'all', 'per_page': 100}
            
            all_prs = []
            page = 1
            
            while page <= 5:  # Limit to 500 PRs max
                params['page'] = page
                response = requests.get(url, headers=self.headers, params=params)
                
                if response.status_code != 200:
                    print(f"❌ PRs API error: {response.status_code}")
                    break
                
                prs = response.json()
                if not prs:
                    break
                
                all_prs.extend(prs)
                page += 1
                
                if len(prs) < 100:  # Last page
                    break
            
            # Process PR data with enhanced quality metrics
            pr_data = {
                'total_prs': len(all_prs),
                'merged_prs': len([pr for pr in all_prs if pr.get('merged_at')]),
                'open_prs': len([pr for pr in all_prs if pr.get('state') == 'open']),
                'closed_prs': len([pr for pr in all_prs if pr.get('state') == 'closed' and not pr.get('merged_at')]),
                'pr_authors': {},
                'repository': repo,
                
                # New PR Quality Metrics
                'review_metrics': {
                    'total_reviews': 0,
                    'avg_reviewers_per_pr': 0,
                    'avg_time_to_first_review_hours': 0,
                    'prs_with_reviews': 0
                },
                'comment_metrics': {
                    'total_review_comments': 0,
                    'avg_comments_per_pr': 0,
                    'discussion_depth': {
                        'light': 0,    # 0-2 comments
                        'moderate': 0, # 3-7 comments
                        'heavy': 0     # 8+ comments
                    }
                },
                'timing_metrics': {
                    'avg_merge_time_hours': 0,
                    'fastest_merge_hours': None,
                    'slowest_merge_hours': None
                },
                'rejection_metrics': {
                    'rejection_rate': 0,
                    'total_rejected': 0,
                    'common_rejection_reasons': {}
                }
            }
            
            # Calculate metrics for each PR
            merge_times = []
            review_times = []
            total_reviewers = 0
            total_comments = 0
            
            for pr in all_prs:
                try:
                    # Basic author tracking
                    if pr.get('user', {}).get('login'):
                        author = pr['user']['login']
                        pr_data['pr_authors'][author] = pr_data['pr_authors'].get(author, 0) + 1
                    
                    # Get detailed PR information including reviews and comments
                    pr_details = self._fetch_pr_detailed_metrics(owner, repo, pr['number'])
                    
                    if pr_details:
                        # Review metrics
                        review_count = pr_details.get('review_count', 0)
                        time_to_first_review = pr_details.get('time_to_first_review_hours')
                        
                        if review_count > 0:
                            pr_data['review_metrics']['prs_with_reviews'] += 1
                            total_reviewers += review_count
                            
                            if time_to_first_review is not None:
                                review_times.append(time_to_first_review)
                        
                        # Comment metrics
                        comment_count = pr_details.get('total_comments', 0)
                        total_comments += comment_count
                        
                        # Categorize discussion depth
                        if comment_count <= 2:
                            pr_data['comment_metrics']['discussion_depth']['light'] += 1
                        elif comment_count <= 7:
                            pr_data['comment_metrics']['discussion_depth']['moderate'] += 1
                        else:
                            pr_data['comment_metrics']['discussion_depth']['heavy'] += 1
                        
                        # Timing metrics (for merged PRs)
                        if pr.get('merged_at') and pr.get('created_at'):
                            merge_time = self._calculate_time_difference(
                                pr['created_at'], pr['merged_at']
                            )
                            if merge_time is not None:
                                merge_times.append(merge_time)
                
                except Exception as e:
                    print(f"❌ Error processing PR #{pr['number']}: {e}")
                    continue
            
            # Calculate aggregate metrics
            merged_prs_count = pr_data['merged_prs']
            total_prs_count = pr_data['total_prs']
            prs_with_reviews = pr_data['review_metrics']['prs_with_reviews']
            
            # Review metrics calculations
            if prs_with_reviews > 0:
                pr_data['review_metrics']['avg_reviewers_per_pr'] = round(total_reviewers / prs_with_reviews, 2)
            
            if review_times:
                pr_data['review_metrics']['avg_time_to_first_review_hours'] = round(sum(review_times) / len(review_times), 2)
            
            pr_data['review_metrics']['total_reviews'] = total_reviewers
            
            # Comment metrics calculations
            if total_prs_count > 0:
                pr_data['comment_metrics']['avg_comments_per_pr'] = round(total_comments / total_prs_count, 2)
            
            pr_data['comment_metrics']['total_review_comments'] = total_comments
            
            # Timing metrics calculations
            if merge_times:
                pr_data['timing_metrics']['avg_merge_time_hours'] = round(sum(merge_times) / len(merge_times), 2)
                pr_data['timing_metrics']['fastest_merge_hours'] = round(min(merge_times), 2)
                pr_data['timing_metrics']['slowest_merge_hours'] = round(max(merge_times), 2)
            
            # Rejection metrics calculations
            closed_without_merge = pr_data['closed_prs']
            pr_data['rejection_metrics']['total_rejected'] = closed_without_merge
            
            if total_prs_count > 0:
                pr_data['rejection_metrics']['rejection_rate'] = round((closed_without_merge / total_prs_count) * 100, 2)
            
            # Calculate average lines per PR (existing logic)
            total_lines = 0
            prs_with_changes = 0
            
            for pr in all_prs:
                if pr.get('additions') is not None and pr.get('deletions') is not None:
                    total_lines += pr['additions'] + pr['deletions']
                    prs_with_changes += 1
            
            pr_data['avg_lines_per_pr'] = round(total_lines / max(prs_with_changes, 1), 2)
            
            # Store in MetricEnhanced table
            metric = MetricEnhanced(
                team_id=team_id,
                source='github',
                metric_type='pull_requests_quality',
                metric_name=f'{repo}_pull_requests_quality',
                value=pr_data,
                metric_metadata={
                    'repository': repo,
                    'owner': owner,
                    'collection_method': 'api',
                    'api_version': 'v3',
                    'metrics_included': [
                        'review_metrics', 'comment_metrics', 
                        'timing_metrics', 'rejection_metrics'
                    ]
                },
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
            
            print(f"✅ Stored enhanced PR quality metrics for {repo}:")
            print(f"   📊 Total PRs: {pr_data['total_prs']}")
            print(f"   ⏱️  Avg merge time: {pr_data['timing_metrics']['avg_merge_time_hours']} hours")
            print(f"   👥 Avg reviewers per PR: {pr_data['review_metrics']['avg_reviewers_per_pr']}")
            print(f"   💬 Avg comments per PR: {pr_data['comment_metrics']['avg_comments_per_pr']}")
            print(f"   ❌ Rejection rate: {pr_data['rejection_metrics']['rejection_rate']}%")
            
        except Exception as e:
            print(f"❌ Error fetching enhanced pull requests for {repo}: {e}")
            db.session.rollback()
    
    def _fetch_pr_detailed_metrics(self, owner, repo, pr_number):
        """Fetch detailed metrics for a specific pull request"""
        try:
            pr_details = {
                'review_count': 0,
                'total_comments': 0,
                'time_to_first_review_hours': None
            }
            
            # Get PR basic info
            pr_url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}"
            pr_response = requests.get(pr_url, headers=self.headers)
            
            if pr_response.status_code != 200:
                return pr_details
            
            pr_info = pr_response.json()
            pr_created_at = pr_info.get('created_at')
            
            # Get reviews
            reviews_url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}/reviews"
            reviews_response = requests.get(reviews_url, headers=self.headers)
            
            if reviews_response.status_code == 200:
                reviews = reviews_response.json()
                unique_reviewers = set()
                first_review_time = None
                
                for review in reviews:
                    if review.get('user', {}).get('login'):
                        unique_reviewers.add(review['user']['login'])
                    
                    # Track first review time
                    if review.get('submitted_at') and not first_review_time:
                        first_review_time = review['submitted_at']
                
                pr_details['review_count'] = len(unique_reviewers)
                
                # Calculate time to first review
                if first_review_time and pr_created_at:
                    time_diff = self._calculate_time_difference(pr_created_at, first_review_time)
                    pr_details['time_to_first_review_hours'] = time_diff
            
            # Get review comments (line-specific comments)
            review_comments_url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}/comments"
            review_comments_response = requests.get(review_comments_url, headers=self.headers)
            
            comment_count = 0
            if review_comments_response.status_code == 200:
                review_comments = review_comments_response.json()
                comment_count += len(review_comments)
            
            # Get general comments (conversation comments)
            comments_url = f"{self.base_url}/repos/{owner}/{repo}/issues/{pr_number}/comments"
            comments_response = requests.get(comments_url, headers=self.headers)
            
            if comments_response.status_code == 200:
                general_comments = comments_response.json()
                comment_count += len(general_comments)
            
            pr_details['total_comments'] = comment_count
            
            return pr_details
            
        except Exception as e:
            print(f"❌ Error fetching detailed metrics for PR #{pr_number}: {e}")
            return {
                'review_count': 0,
                'total_comments': 0,
                'time_to_first_review_hours': None
            }
    
    def _calculate_time_difference(self, start_time, end_time):
        """Calculate time difference in hours between two ISO datetime strings"""
        try:
            start = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            diff = end - start
            return diff.total_seconds() / 3600  # Convert to hours
        except Exception as e:
            print(f"❌ Error calculating time difference: {e}")
            return None
    
    def _fetch_contributors_enhanced(self, team_id, owner, repo):
        """Fetch contributor metrics and store in MetricEnhanced table"""
        try:
            url = f"{self.base_url}/repos/{owner}/{repo}/contributors"
            params = {'per_page': 100}
            
            print(f"🔍 Making GitHub API request to: {url}")
            print(f"🔍 With headers: {self.headers}")
            
            response = requests.get(url, headers=self.headers, params=params)
            
            if response.status_code != 200:
                print(f"❌ Contributors API error: {response.status_code}")
                print(f"❌ Response text: {response.text[:500]}")
                return
            
            contributors = response.json()
            
            # Process contributor data
            contributor_data = {
                'total_contributors': len(contributors),
                'active_contributors': len([c for c in contributors if c.get('contributions', 0) > 5]),
                'top_contributors': sorted(contributors, key=lambda x: x.get('contributions', 0), reverse=True)[:10],
                'contributions_distribution': {c.get('login', 'unknown'): c.get('contributions', 0) for c in contributors},
                'repository': repo
            }
            
            # Store in MetricEnhanced table
            metric = MetricEnhanced(
                team_id=team_id,
                source='github',
                metric_type='contributors',
                metric_name=f'{repo}_contributors',
                value=contributor_data,
                metric_metadata={
                    'repository': repo,
                    'owner': owner,
                    'collection_method': 'api',
                    'api_version': 'v3'
                },
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
            
            print(f"✅ Stored {contributor_data['total_contributors']} contributors for {repo}")
            
        except Exception as e:
            print(f"❌ Error fetching contributors for {repo}: {e}")
            db.session.rollback()
    
    def _fetch_languages_enhanced(self, team_id, owner, repo):
        """Fetch language metrics and store in MetricEnhanced table"""
        try:
            url = f"{self.base_url}/repos/{owner}/{repo}/languages"
            
            response = requests.get(url, headers=self.headers)
            
            if response.status_code != 200:
                print(f"❌ Languages API error: {response.status_code}")
                return
            
            languages = response.json()
            
            # Process language data
            total_bytes = sum(languages.values())
            language_data = {
                'total_lines_of_code': total_bytes,  # Approximate
                'languages': languages,
                'language_percentages': {lang: round((bytes_count / total_bytes) * 100, 2) 
                                       for lang, bytes_count in languages.items()} if total_bytes > 0 else {},
                'primary_language': max(languages.items(), key=lambda x: x[1])[0] if languages else 'Unknown',
                'repository': repo
            }
            
            # Store in MetricEnhanced table
            metric = MetricEnhanced(
                team_id=team_id,
                source='github',
                metric_type='languages',
                metric_name=f'{repo}_languages',
                value=language_data,
                metric_metadata={
                    'repository': repo,
                    'owner': owner,
                    'collection_method': 'api',
                    'api_version': 'v3'
                },
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
            
            print(f"✅ Stored language data for {repo}: {language_data['primary_language']} ({len(languages)} languages)")
            
        except Exception as e:
            print(f"❌ Error fetching languages for {repo}: {e}")
            db.session.rollback()

    def _extract_owner_from_url(self, url):
        """Extract owner from GitHub URL"""
        parsed_url = urlparse(url)
        path_parts = parsed_url.path.strip('/').split('/')
        if len(path_parts) >= 2:
            return path_parts[-2]
        else:
            return None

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
                metric = MetricEnhanced(
                    team_id=team_id,
                    source='github',
                    metric_type='code_statistics',
                    metric_name=f'{owner}/{repo}',
                    value=json.dumps(code_stats),
                    metric_metadata={
                        'repository': repo,
                        'owner': owner,
                        'collection_method': 'api',
                        'api_version': 'v3'
                    },
                    timestamp=datetime.utcnow()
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
                metric = MetricEnhanced(
                    team_id=team_id,
                    source='github',
                    metric_type='repository_details',
                    metric_name=f'{owner}/{repo}',
                    value=json.dumps(repo_details),
                    metric_metadata={
                        'repository': repo,
                        'owner': owner,
                        'collection_method': 'api',
                        'api_version': 'v3'
                    },
                    timestamp=datetime.utcnow()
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
        """Store metric in PostgreSQL via the metrics service"""
        try:
            metric_id = postgresql_metrics_service.store_metric(
                team_id=team_id,
                source='github', 
                metric_type=metric_type,
                metric_name=metric_name,
                value=value,
                metadata=metadata
            )
            return metric_id
        except Exception as e:
            print(f"❌ Error storing GitHub metric: {e}")
            return None

    def _fetch_code_quality_metrics(self, team_id, owner, repo):
        """Fetch code quality and complexity metrics"""
        try:
            print(f"📈 Fetching code quality metrics for {repo}")
            
            # Get recent commits for code complexity analysis
            url = f"{self.base_url}/repos/{owner}/{repo}/commits"
            params = {
                'since': (datetime.utcnow() - timedelta(days=90)).isoformat(),
                'per_page': 100
            }
            
            response = requests.get(url, headers=self.headers, params=params)
            if response.status_code != 200:
                print(f"❌ Code quality API error: {response.status_code}")
                return
            
            commits = response.json()
            
            # Analyze code quality metrics
            quality_metrics = {
                'total_commits_analyzed': len(commits),
                'complexity_indicators': {
                    'large_commits': 0,  # Commits with >500 lines changed
                    'small_commits': 0,  # Commits with <50 lines changed
                    'medium_commits': 0,  # Commits with 50-500 lines changed
                },
                'commit_patterns': {
                    'fix_commits': 0,
                    'feature_commits': 0,
                    'refactor_commits': 0,
                    'docs_commits': 0,
                    'test_commits': 0
                },
                'code_churn': {
                    'high_churn_files': [],  # Files changed frequently
                    'avg_files_per_commit': 0,
                    'max_files_in_commit': 0
                },
                'repository': repo
            }
            
            total_files_changed = 0
            max_files = 0
            
            for commit in commits[:50]:  # Analyze last 50 commits for performance
                try:
                    # Get commit details
                    commit_url = f"{self.base_url}/repos/{owner}/{repo}/commits/{commit['sha']}"
                    commit_response = requests.get(commit_url, headers=self.headers)
                    
                    if commit_response.status_code == 200:
                        commit_details = commit_response.json()
                        
                        # Analyze commit size
                        additions = commit_details.get('stats', {}).get('additions', 0)
                        deletions = commit_details.get('stats', {}).get('deletions', 0)
                        total_changes = additions + deletions
                        
                        if total_changes > 500:
                            quality_metrics['complexity_indicators']['large_commits'] += 1
                        elif total_changes < 50:
                            quality_metrics['complexity_indicators']['small_commits'] += 1
                        else:
                            quality_metrics['complexity_indicators']['medium_commits'] += 1
                        
                        # Analyze commit message patterns
                        message = commit.get('commit', {}).get('message', '').lower()
                        if any(word in message for word in ['fix', 'bug', 'patch']):
                            quality_metrics['commit_patterns']['fix_commits'] += 1
                        elif any(word in message for word in ['feat', 'feature', 'add']):
                            quality_metrics['commit_patterns']['feature_commits'] += 1
                        elif any(word in message for word in ['refactor', 'restructure', 'cleanup']):
                            quality_metrics['commit_patterns']['refactor_commits'] += 1
                        elif any(word in message for word in ['doc', 'readme', 'comment']):
                            quality_metrics['commit_patterns']['docs_commits'] += 1
                        elif any(word in message for word in ['test', 'spec', 'coverage']):
                            quality_metrics['commit_patterns']['test_commits'] += 1
                        
                        # Track files changed
                        files_changed = len(commit_details.get('files', []))
                        total_files_changed += files_changed
                        max_files = max(max_files, files_changed)
                        
                except Exception as e:
                    print(f"❌ Error analyzing commit {commit['sha']}: {e}")
                    continue
            
            # Calculate averages
            if len(commits) > 0:
                quality_metrics['code_churn']['avg_files_per_commit'] = round(total_files_changed / len(commits), 2)
            quality_metrics['code_churn']['max_files_in_commit'] = max_files
            
            # Store metrics
            metric = MetricEnhanced(
                team_id=team_id,
                source='github',
                metric_type='code_quality',
                metric_name=f'{repo}_code_quality',
                value=quality_metrics,
                metric_metadata={
                    'repository': repo,
                    'owner': owner,
                    'collection_method': 'api',
                    'analysis_period_days': 90,
                    'commits_analyzed': len(commits)
                },
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
            
            print(f"✅ Stored code quality metrics for {repo}")
            
        except Exception as e:
            print(f"❌ Error fetching code quality metrics for {repo}: {e}")
            db.session.rollback()

    def _fetch_code_frequency_metrics(self, team_id, owner, repo):
        """Fetch code frequency metrics - lines added/deleted over time"""
        try:
            print(f"📊 Fetching code frequency metrics for {repo}")
            
            # Get commit activity for the past year
            url = f"{self.base_url}/repos/{owner}/{repo}/stats/code_frequency"
            response = requests.get(url, headers=self.headers)
            
            if response.status_code != 200:
                print(f"❌ Code frequency API error: {response.status_code}")
                return
            
            code_frequency_data = response.json()
            
            # Also get weekly commits stats
            commit_activity_url = f"{self.base_url}/repos/{owner}/{repo}/stats/commit_activity"
            commit_response = requests.get(commit_activity_url, headers=self.headers)
            
            frequency_metrics = {
                'weekly_changes': [],
                'total_additions_year': 0,
                'total_deletions_year': 0,
                'net_lines_year': 0,
                'peak_activity_week': None,
                'avg_weekly_additions': 0,
                'avg_weekly_deletions': 0,
                'activity_trend': 'stable',  # increasing, decreasing, stable
                'recent_activity': {},
                'repository': repo
            }
            
            if code_frequency_data and isinstance(code_frequency_data, list):
                total_additions = 0
                total_deletions = 0
                
                for week_data in code_frequency_data:
                    if len(week_data) >= 3:
                        week_timestamp = week_data[0]
                        additions = week_data[1]
                        deletions = abs(week_data[2])  # Deletions are negative in API
                        
                        week_info = {
                            'timestamp': week_timestamp,
                            'date': datetime.fromtimestamp(week_timestamp).strftime('%Y-%m-%d'),
                            'additions': additions,
                            'deletions': deletions,
                            'net_change': additions - deletions
                        }
                        frequency_metrics['weekly_changes'].append(week_info)
                        
                        total_additions += additions
                        total_deletions += deletions
                
                frequency_metrics['total_additions_year'] = total_additions
                frequency_metrics['total_deletions_year'] = total_deletions
                frequency_metrics['net_lines_year'] = total_additions - total_deletions
                
                # Calculate averages
                if len(frequency_metrics['weekly_changes']) > 0:
                    frequency_metrics['avg_weekly_additions'] = round(total_additions / len(frequency_metrics['weekly_changes']), 2)
                    frequency_metrics['avg_weekly_deletions'] = round(total_deletions / len(frequency_metrics['weekly_changes']), 2)
                    
                    # Find peak activity week
                    peak_week = max(frequency_metrics['weekly_changes'], 
                                  key=lambda x: x['additions'] + x['deletions'], default=None)
                    if peak_week:
                        frequency_metrics['peak_activity_week'] = peak_week['date']
                    
                    # Analyze trend (compare first quarter vs last quarter)
                    if len(frequency_metrics['weekly_changes']) >= 8:
                        first_quarter = frequency_metrics['weekly_changes'][:len(frequency_metrics['weekly_changes'])//4]
                        last_quarter = frequency_metrics['weekly_changes'][-len(frequency_metrics['weekly_changes'])//4:]
                        
                        first_avg = sum(w['additions'] + w['deletions'] for w in first_quarter) / len(first_quarter)
                        last_avg = sum(w['additions'] + w['deletions'] for w in last_quarter) / len(last_quarter)
                        
                        if last_avg > first_avg * 1.2:
                            frequency_metrics['activity_trend'] = 'increasing'
                        elif last_avg < first_avg * 0.8:
                            frequency_metrics['activity_trend'] = 'decreasing'
                        else:
                            frequency_metrics['activity_trend'] = 'stable'
            
            # Get recent activity (last 4 weeks)
            if len(frequency_metrics['weekly_changes']) >= 4:
                recent_weeks = frequency_metrics['weekly_changes'][-4:]
                frequency_metrics['recent_activity'] = {
                    'weeks': recent_weeks,
                    'total_additions': sum(w['additions'] for w in recent_weeks),
                    'total_deletions': sum(w['deletions'] for w in recent_weeks),
                    'avg_weekly_activity': round(sum(w['additions'] + w['deletions'] for w in recent_weeks) / 4, 2)
                }
            
            # Store metrics
            metric = MetricEnhanced(
                team_id=team_id,
                source='github',
                metric_type='code_frequency',
                metric_name=f'{repo}_code_frequency',
                value=frequency_metrics,
                metric_metadata={
                    'repository': repo,
                    'owner': owner,
                    'collection_method': 'api',
                    'data_source': 'github_stats_api',
                    'period': 'last_52_weeks'
                },
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
            
            print(f"✅ Stored code frequency metrics for {repo}")
            
        except Exception as e:
            print(f"❌ Error fetching code frequency metrics for {repo}: {e}")
            db.session.rollback()

    def _fetch_file_change_patterns(self, team_id, owner, repo):
        """Fetch file change patterns - most frequently changed files"""
        try:
            print(f"📁 Fetching file change patterns for {repo}")
            
            # Get recent commits to analyze file changes
            url = f"{self.base_url}/repos/{owner}/{repo}/commits"
            params = {
                'since': (datetime.utcnow() - timedelta(days=180)).isoformat(),
                'per_page': 100
            }
            
            all_commits = []
            page = 1
            
            # Get commits from last 6 months
            while page <= 3:  # Limit to 300 commits for performance
                params['page'] = page
                response = requests.get(url, headers=self.headers, params=params)
                
                if response.status_code != 200:
                    break
                
                commits = response.json()
                if not commits:
                    break
                
                all_commits.extend(commits)
                page += 1
                
                if len(commits) < 100:
                    break
            
            file_change_data = {
                'file_changes': {},  # filename -> change count
                'file_extensions': {},  # extension -> change count
                'directory_changes': {},  # directory -> change count
                'frequently_changed_files': [],
                'file_change_types': {
                    'modifications': 0,
                    'additions': 0,
                    'deletions': 0,
                    'renames': 0
                },
                'hotspot_analysis': {
                    'top_changed_files': [],
                    'change_distribution': {},
                    'maintenance_burden': 'low'  # low, medium, high
                },
                'commits_analyzed': len(all_commits),
                'repository': repo
            }
            
            for commit in all_commits[:100]:  # Analyze last 100 commits
                try:
                    # Get commit details to see file changes
                    commit_url = f"{self.base_url}/repos/{owner}/{repo}/commits/{commit['sha']}"
                    commit_response = requests.get(commit_url, headers=self.headers)
                    
                    if commit_response.status_code == 200:
                        commit_details = commit_response.json()
                        files = commit_details.get('files', [])
                        
                        for file_info in files:
                            filename = file_info.get('filename', '')
                            status = file_info.get('status', 'modified')
                            
                            # Count file changes
                            file_change_data['file_changes'][filename] = file_change_data['file_changes'].get(filename, 0) + 1
                            
                            # Count by file extension
                            if '.' in filename:
                                extension = filename.split('.')[-1].lower()
                                file_change_data['file_extensions'][extension] = file_change_data['file_extensions'].get(extension, 0) + 1
                            
                            # Count by directory
                            if '/' in filename:
                                directory = '/'.join(filename.split('/')[:-1])
                                file_change_data['directory_changes'][directory] = file_change_data['directory_changes'].get(directory, 0) + 1
                            
                            # Count change types
                            if status == 'modified':
                                file_change_data['file_change_types']['modifications'] += 1
                            elif status == 'added':
                                file_change_data['file_change_types']['additions'] += 1
                            elif status == 'removed':
                                file_change_data['file_change_types']['deletions'] += 1
                            elif status == 'renamed':
                                file_change_data['file_change_types']['renames'] += 1
                
                except Exception as e:
                    print(f"❌ Error analyzing commit {commit['sha']}: {e}")
                    continue
            
            # Analyze hotspots - files changed most frequently
            sorted_files = sorted(file_change_data['file_changes'].items(), 
                                key=lambda x: x[1], reverse=True)
            
            file_change_data['frequently_changed_files'] = sorted_files[:20]  # Top 20
            file_change_data['hotspot_analysis']['top_changed_files'] = [
                {'filename': f[0], 'change_count': f[1]} for f in sorted_files[:10]
            ]
            
            # Determine maintenance burden
            if sorted_files and len(sorted_files) > 0:
                max_changes = sorted_files[0][1]
                if max_changes >= 10:
                    file_change_data['hotspot_analysis']['maintenance_burden'] = 'high'
                elif max_changes >= 5:
                    file_change_data['hotspot_analysis']['maintenance_burden'] = 'medium'
                else:
                    file_change_data['hotspot_analysis']['maintenance_burden'] = 'low'
            
            # Change distribution analysis
            total_files = len(file_change_data['file_changes'])
            if total_files > 0:
                high_churn = len([f for f in file_change_data['file_changes'].values() if f >= 5])
                medium_churn = len([f for f in file_change_data['file_changes'].values() if 2 <= f < 5])
                low_churn = len([f for f in file_change_data['file_changes'].values() if f == 1])
                
                file_change_data['hotspot_analysis']['change_distribution'] = {
                    'high_churn_files': high_churn,
                    'medium_churn_files': medium_churn,
                    'low_churn_files': low_churn,
                    'total_files': total_files,
                    'churn_ratio': round((high_churn / total_files) * 100, 2) if total_files > 0 else 0
                }
            
            # Store metrics
            metric = MetricEnhanced(
                team_id=team_id,
                source='github',
                metric_type='file_change_patterns',
                metric_name=f'{repo}_file_changes',
                value=file_change_data,
                metric_metadata={
                    'repository': repo,
                    'owner': owner,
                    'collection_method': 'api',
                    'analysis_period_days': 180,
                    'commits_analyzed': len(all_commits)
                },
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
            
            print(f"✅ Stored file change patterns for {repo}")
            
        except Exception as e:
            print(f"❌ Error fetching file change patterns for {repo}: {e}")
            db.session.rollback()

    def _fetch_code_ownership_metrics(self, team_id, owner, repo):
        """Fetch code ownership distribution among developers"""
        try:
            print(f"👥 Fetching code ownership metrics for {repo}")
            
            # Get contributor statistics
            contributors_url = f"{self.base_url}/repos/{owner}/{repo}/stats/contributors"
            response = requests.get(contributors_url, headers=self.headers)
            
            if response.status_code != 200:
                print(f"❌ Contributors API error: {response.status_code}")
                return
            
            contributors_data = response.json()
            
            # Get recent commits to analyze file-level ownership
            commits_url = f"{self.base_url}/repos/{owner}/{repo}/commits"
            params = {
                'since': (datetime.utcnow() - timedelta(days=180)).isoformat(),
                'per_page': 100
            }
            
            commits_response = requests.get(commits_url, headers=self.headers, params=params)
            all_commits = commits_response.json() if commits_response.status_code == 200 else []
            
            ownership_metrics = {
                'contributors_summary': {},
                'file_ownership': {},  # filename -> {developer: contribution_count}
                'directory_ownership': {},  # directory -> {developer: contribution_count}
                'ownership_distribution': {
                    'primary_owners': {},  # files with clear primary owner (>60% contributions)
                    'shared_ownership': {},  # files with shared ownership
                    'orphaned_files': [],  # files with no clear owner
                },
                'bus_factor': {
                    'critical_files': [],  # files owned by single developer
                    'risk_score': 'low',  # low, medium, high
                    'ownership_concentration': 0
                },
                'collaboration_patterns': {
                    'cross_developer_files': 0,
                    'siloed_developers': [],
                    'collaborative_developers': []
                },
                'commits_analyzed': len(all_commits),
                'repository': repo
            }
            
            # Process contributor statistics
            if contributors_data and isinstance(contributors_data, list):
                total_contributions = sum(c.get('total', 0) for c in contributors_data)
                
                for contributor in contributors_data:
                    login = contributor.get('author', {}).get('login', 'unknown')
                    contributions = contributor.get('total', 0)
                    
                    ownership_metrics['contributors_summary'][login] = {
                        'total_contributions': contributions,
                        'percentage': round((contributions / total_contributions * 100), 2) if total_contributions > 0 else 0,
                        'weekly_contributions': contributor.get('weeks', [])
                    }
            
            # Analyze file-level ownership from recent commits
            for commit in all_commits[:50]:  # Analyze last 50 commits
                try:
                    commit_url = f"{self.base_url}/repos/{owner}/{repo}/commits/{commit['sha']}"
                    commit_response = requests.get(commit_url, headers=self.headers)
                    
                    if commit_response.status_code == 200:
                        commit_details = commit_response.json()
                        author = commit.get('author', {}).get('login', 'unknown') if commit.get('author') else 'unknown'
                        files = commit_details.get('files', [])
                        
                        for file_info in files:
                            filename = file_info.get('filename', '')
                            
                            # Track file ownership
                            if filename not in ownership_metrics['file_ownership']:
                                ownership_metrics['file_ownership'][filename] = {}
                            
                            ownership_metrics['file_ownership'][filename][author] = ownership_metrics['file_ownership'][filename].get(author, 0) + 1
                            
                            # Track directory ownership
                            if '/' in filename:
                                directory = '/'.join(filename.split('/')[:-1])
                                if directory not in ownership_metrics['directory_ownership']:
                                    ownership_metrics['directory_ownership'][directory] = {}
                                
                                ownership_metrics['directory_ownership'][directory][author] = ownership_metrics['directory_ownership'][directory].get(author, 0) + 1
                
                except Exception as e:
                    print(f"❌ Error analyzing commit {commit['sha']}: {e}")
                    continue
            
            # Analyze ownership patterns
            primary_owners = {}
            shared_files = {}
            orphaned_files = []
            critical_files = []
            
            for filename, authors in ownership_metrics['file_ownership'].items():
                total_changes = sum(authors.values())
                if total_changes == 0:
                    continue
                
                # Find primary contributor
                main_contributor = max(authors.items(), key=lambda x: x[1])
                main_percentage = (main_contributor[1] / total_changes) * 100
                
                if main_percentage >= 70:
                    # Clear primary owner
                    primary_owners[filename] = {
                        'owner': main_contributor[0],
                        'ownership_percentage': round(main_percentage, 2),
                        'total_changes': total_changes
                    }
                    
                    # Check if it's a critical file (single contributor)
                    if len(authors) == 1:
                        critical_files.append({
                            'filename': filename,
                            'owner': main_contributor[0],
                            'changes': total_changes
                        })
                
                elif main_percentage >= 40:
                    # Shared ownership
                    shared_files[filename] = {
                        'contributors': [{'name': k, 'changes': v, 'percentage': round((v/total_changes)*100, 2)} 
                                       for k, v in sorted(authors.items(), key=lambda x: x[1], reverse=True)],
                        'total_changes': total_changes
                    }
                else:
                    # Potential orphaned file
                    orphaned_files.append({
                        'filename': filename,
                        'contributors': len(authors),
                        'total_changes': total_changes,
                        'top_contributor': main_contributor[0],
                        'top_percentage': round(main_percentage, 2)
                    })
            
            ownership_metrics['ownership_distribution']['primary_owners'] = primary_owners
            ownership_metrics['ownership_distribution']['shared_ownership'] = shared_files
            ownership_metrics['ownership_distribution']['orphaned_files'] = orphaned_files
            
            # Calculate bus factor and risk
            ownership_metrics['bus_factor']['critical_files'] = critical_files
            
            total_files = len(ownership_metrics['file_ownership'])
            critical_file_count = len(critical_files)
            
            if total_files > 0:
                concentration = (critical_file_count / total_files) * 100
                ownership_metrics['bus_factor']['ownership_concentration'] = round(concentration, 2)
                
                if concentration >= 60:
                    ownership_metrics['bus_factor']['risk_score'] = 'high'
                elif concentration >= 30:
                    ownership_metrics['bus_factor']['risk_score'] = 'medium'
                else:
                    ownership_metrics['bus_factor']['risk_score'] = 'low'
            
            # Analyze collaboration patterns
            cross_developer_files = len([f for f in ownership_metrics['file_ownership'].values() if len(f) > 1])
            ownership_metrics['collaboration_patterns']['cross_developer_files'] = cross_developer_files
            
            # Identify collaborative vs siloed developers
            developer_file_counts = {}
            for file_authors in ownership_metrics['file_ownership'].values():
                for author in file_authors:
                    developer_file_counts[author] = developer_file_counts.get(author, 0) + 1
            
            for developer, file_count in developer_file_counts.items():
                # Check how many files this developer shares with others
                shared_files_count = 0
                for file_authors in ownership_metrics['file_ownership'].values():
                    if developer in file_authors and len(file_authors) > 1:
                        shared_files_count += 1
                
                collaboration_ratio = (shared_files_count / file_count) * 100 if file_count > 0 else 0
                
                if collaboration_ratio >= 60:
                    ownership_metrics['collaboration_patterns']['collaborative_developers'].append({
                        'developer': developer,
                        'collaboration_ratio': round(collaboration_ratio, 2),
                        'total_files': file_count,
                        'shared_files': shared_files_count
                    })
                elif collaboration_ratio <= 20 and file_count >= 3:
                    ownership_metrics['collaboration_patterns']['siloed_developers'].append({
                        'developer': developer,
                        'collaboration_ratio': round(collaboration_ratio, 2),
                        'total_files': file_count,
                        'shared_files': shared_files_count
                    })
            
            # Store metrics
            metric = MetricEnhanced(
                team_id=team_id,
                source='github',
                metric_type='code_ownership',
                metric_name=f'{repo}_code_ownership',
                value=ownership_metrics,
                metric_metadata={
                    'repository': repo,
                    'owner': owner,
                    'collection_method': 'api',
                    'analysis_period_days': 180,
                    'commits_analyzed': len(all_commits)
                },
                timestamp=datetime.utcnow()
            )
            db.session.add(metric)
            db.session.commit()
            
            print(f"✅ Stored code ownership metrics for {repo}")
            
        except Exception as e:
            print(f"❌ Error fetching code ownership metrics for {repo}: {e}")
            db.session.rollback()
