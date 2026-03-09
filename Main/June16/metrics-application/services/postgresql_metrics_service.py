import json
from datetime import datetime, timedelta
from sqlalchemy import text, func, and_, or_
from database_new import db
from github_model import (
    BatchJobAudit,
    GitHubPullRequest,
    GitHubCommit,
    GitHubPullRequestReview,
    Repository,
    GitHubLanguage,
    GitHubTeamMemberActivity,
)
import logging


class PostgreSQLMetricsService:
    """PostgreSQL-based metrics service replacing MongoDB functionality"""

    logger = logging.getLogger("PostgreSQLMetricsService")

    def __init__(self):
        """Initialize the PostgreSQLMetricsService"""
        pass

    def _get_github_metrics_from_tables(self, team_id, days=30, metric_type=None):
        """
        Fetch GitHub metrics from the new GitHub tables and convert to metrics format
        """
        self.logger.info(f"[DEBUG] _get_github_metrics_from_tables called for team {team_id}, days {days}, metric_type {metric_type}")
        try:
            # Get repositories for this team
            repositories = Repository.query.filter_by(team_id=team_id, selected=True).all()
            repo_ids = [repo.id for repo in repositories]

            self.logger.info(f"[DEBUG] Found {len(repositories)} selected repositories: {[r.name for r in repositories]}")

            if not repo_ids:
                self.logger.info(f"[DEBUG] No selected repositories found for team {team_id}")
                return []

            # Calculate cutoff date
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            metrics = []

            # Fetch commits if no specific metric type or if metric_type is commits
            if not metric_type or metric_type == "commits":
                commits_by_repo = {}
                for repo in repositories:
                    # Get commits for this repository
                    commits = GitHubCommit.query.filter(
                        GitHubCommit.repo_id == repo.id,
                        GitHubCommit.commit_date >= cutoff_date
                    ).all()

                    if commits:
                        # Group commits by author
                        author_commits = {}
                        for commit in commits:
                            if commit.author_name not in author_commits:
                                author_commits[commit.author_name] = 0
                            author_commits[commit.author_name] += 1

                        metrics.append({
                            "id": None,
                            "team_id": team_id,
                            "source": "github",
                            "metric_type": "commits",
                            "metric_name": f"{repo.name}_commits",
                            "value": {
                                "total_commits": len(commits),
                                "developer_commits": author_commits,
                                "commit_details": [
                                    {
                                        "sha": commit.sha,
                                        "message": commit.message,
                                        "author": commit.author_name,
                                        "date": commit.commit_date.isoformat(),
                                        "additions": commit.additions,
                                        "deletions": commit.deletions,
                                        "total_changes": commit.total_changes
                                    }
                                    for commit in commits
                                ]
                            },
                            "timestamp": datetime.utcnow(),
                            "metadata": {"repository": repo.name}
                        })

            # Fetch languages for each repository
            if not metric_type or metric_type == "languages":
                for repo in repositories:
                    # Get the latest batch_id for this repository
                    latest_language = GitHubLanguage.query.filter_by(repo_id=repo.id).order_by(GitHubLanguage.batch_id.desc()).first()
                    
                    if latest_language:
                        # Get all languages for this batch
                        languages = GitHubLanguage.query.filter_by(
                            repo_id=repo.id,
                            batch_id=latest_language.batch_id
                        ).all()
                        
                        if languages:
                            # Calculate total bytes
                            total_bytes = sum(lang.bytes_of_code for lang in languages)
                            
                            # Create language statistics
                            language_stats = {}
                            for lang in languages:
                                language_stats[lang.language_name] = lang.bytes_of_code
                            
                            metrics.append({
                                "id": None,
                                "team_id": team_id,
                                "source": "github",
                                "metric_type": "languages",
                                "metric_name": f"{repo.name}_languages",
                                "value": language_stats,
                                "timestamp": datetime.utcnow(),
                                "metadata": {"repository": repo.name}
                            })

            # Fetch pull requests if no specific metric type or if metric_type is pull_requests
            if not metric_type or metric_type == "pull_requests":
                for repo in repositories:
                    # Get pull requests for this repository
                    prs = GitHubPullRequest.query.filter(
                        GitHubPullRequest.repo_id == repo.id,
                        GitHubPullRequest.created_at >= cutoff_date
                    ).all()

                    if prs:
                        # Get reviews for these PRs
                        pr_ids = [pr.id for pr in prs]
                        reviews = GitHubPullRequestReview.query.filter(
                            GitHubPullRequestReview.pr_id.in_(pr_ids)
                        ).all()

                        # Group reviews by PR
                        reviews_by_pr = {}
                        for review in reviews:
                            if review.pr_id not in reviews_by_pr:
                                reviews_by_pr[review.pr_id] = []
                            reviews_by_pr[review.pr_id].append(review)

                        # Process PR data
                        pr_list = []
                        approved_prs = 0
                        rejected_prs = 0

                        for pr in prs:
                            pr_reviews = reviews_by_pr.get(pr.id, [])
                            
                            # Calculate PR state
                            is_approved = any(review.state == 'APPROVED' for review in pr_reviews)
                            is_rejected = any(review.state == 'CHANGES_REQUESTED' for review in pr_reviews)
                            
                            if is_approved:
                                approved_prs += 1
                            if is_rejected:
                                rejected_prs += 1

                            pr_list.append({
                                "number": pr.pr_number,
                                "title": pr.title,
                                "state": pr.state,
                                "created_at": pr.created_at.isoformat() if pr.created_at else None,
                                "merged_at": pr.merged_at.isoformat() if pr.merged_at else None,
                                "author": pr.author_name,
                                "review_count": len(pr_reviews)
                            })

                        metrics.append({
                            "id": None,
                            "team_id": team_id,
                            "source": "github",
                            "metric_type": "pull_requests",
                            "metric_name": f"{repo.name}_pull_requests",
                            "value": {
                                "total_prs": len(prs),
                                "approved_prs": approved_prs,
                                "rejected_prs": rejected_prs,
                                "pr_details": pr_list
                            },
                            "timestamp": datetime.utcnow(),
                            "metadata": {"repository": repo.name}
                        })

            # Add contributors metric
            if not metric_type or metric_type == "contributors":
                for repo in repositories:
                    # Get unique contributors from commits and PRs
                    contributors = set()
                    
                    # Add commit authors
                    commit_authors = GitHubCommit.query.filter(
                        GitHubCommit.repo_id == repo.id,
                        GitHubCommit.commit_date >= cutoff_date
                    ).with_entities(GitHubCommit.author_name).distinct().all()
                    contributors.update(author[0] for author in commit_authors if author[0])

                    # Add PR authors
                    pr_authors = GitHubPullRequest.query.filter(
                        GitHubPullRequest.repo_id == repo.id,
                        GitHubPullRequest.created_at >= cutoff_date
                    ).with_entities(GitHubPullRequest.author_name).distinct().all()
                    contributors.update(author[0] for author in pr_authors if author[0])

                    if contributors:
                        metrics.append({
                            "id": None,
                            "team_id": team_id,
                            "source": "github",
                            "metric_type": "contributors",
                            "metric_name": f"{repo.name}_contributors",
                            "value": {
                                "contributors": list(contributors)
                            },
                            "timestamp": datetime.utcnow(),
                            "metadata": {"repository": repo.name}
                        })

            self.logger.info(f"[DEBUG] Returning {len(metrics)} metrics")
            return metrics

        except Exception as e:
            self.logger.error(f"❌ Error fetching GitHub metrics from tables: {e}")
            return []

    def _calculate_pr_quality_metrics(self, prs, reviews, repo_name):
        """Calculate PR quality metrics for a repository."""
        if not prs:
            return None

        # Initialize metrics
        total_review_time = 0
        total_prs_with_reviews = 0
        total_reviewers = 0
        pr_sizes = {"small": 0, "medium": 0, "large": 0}
        
        # Group reviews by PR
        reviews_by_pr = {}
        for review in reviews:
            if review.pr_id not in reviews_by_pr:
                reviews_by_pr[review.pr_id] = []
            reviews_by_pr[review.pr_id].append(review)

        # Calculate metrics
        for pr in prs:
            pr_reviews = reviews_by_pr.get(pr.id, [])
            
            # Count reviewers
            unique_reviewers = len(set(r.reviewer_name for r in pr_reviews))
            total_reviewers += unique_reviewers
            
            # Calculate review time
            if pr_reviews:
                total_prs_with_reviews += 1
                first_review = min(pr_reviews, key=lambda r: r.submitted_at)
                if pr.created_at and first_review.submitted_at:
                    review_time = (first_review.submitted_at - pr.created_at).total_seconds() / 3600
                    total_review_time += review_time
            
            # Determine PR size based on title keywords
            title = pr.title.lower() if pr.title else ""
            if any(keyword in title for keyword in ["fix", "bug", "patch", "hotfix", "test", "doc"]):
                pr_sizes["small"] += 1
            elif any(keyword in title for keyword in ["feature", "add", "implement", "create"]):
                pr_sizes["large"] += 1
            else:
                pr_sizes["medium"] += 1

        # Calculate final metrics
        total_prs = len(prs)
        avg_review_time = total_review_time / total_prs_with_reviews if total_prs_with_reviews > 0 else 0
        avg_reviewers = total_reviewers / total_prs if total_prs > 0 else 0

        return {
            "id": f"pr_quality_{repo_name}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
            "team_id": prs[0].repo.team_id if prs and prs[0].repo else None,
            "source": "github",
            "metric_type": "pull_requests_quality",
            "metric_name": f"PR Quality - {repo_name}",
            "value": {
                "avg_time_to_review_hours": avg_review_time,
                "avg_reviewers_per_pr": avg_reviewers,
                "pr_size_distribution": pr_sizes,
                "review_distribution": {
                    "with_reviews": total_prs_with_reviews,
                    "without_reviews": total_prs - total_prs_with_reviews
                }
            },
            "metadata": {"repository": repo_name},
            "timestamp": datetime.utcnow()
        }

    def _is_within_event_date_range(self, metric, cutoff_date, source):
        """
        Check if a metric's event dates fall within the specified range

        Args:
            metric: MetricEnhanced object
            cutoff_date: Datetime threshold
            source: Data source (github, jira, sonar)
        """
        try:
            if not metric.value or not isinstance(metric.value, dict):
                return False

            if source == "github":
                return self._check_github_event_dates(
                    metric.value, cutoff_date, metric.metric_type
                )
            elif source == "jira":
                return self._check_jira_event_dates(
                    metric.value, cutoff_date, metric.metric_type
                )
            else:
                # For other sources, fall back to PostgreSQL timestamp
                return metric.timestamp >= cutoff_date

        except Exception as e:
            self.logger.error(f"❌ Error checking event date range: {e}")
            return True  # Include by default if error

    def _check_github_event_dates(self, value_data, cutoff_date, metric_type):
        """Check GitHub-specific event dates"""
        try:
            from dateutil.parser import parse as parse_date

            if metric_type == "pull_requests":
                # Check PR creation dates
                pr_details = value_data.get("pr_details", [])
                for pr in pr_details:
                    if "created_at" in pr:
                        pr_date = parse_date(
                            pr["created_at"]).replace(
                            tzinfo=None)
                        if pr_date >= cutoff_date:
                            return True
                return len(pr_details) == 0  # Include if no PR details

            elif metric_type == "commits":
                # For commits, first check total_commits in the main value
                total_commits = value_data.get("total_commits", 0)
                if total_commits > 0:
                    # Check commit details if available
                    commit_details = value_data.get("commit_details", [])
                    if commit_details:
                        for commit in commit_details:
                            # First check committer_date, then fall back to
                            # date
                            if "committer_date" in commit:
                                commit_date = parse_date(
                                    commit["committer_date"]
                                ).replace(tzinfo=None)
                                if commit_date >= cutoff_date:
                                    return True
                            elif "date" in commit:
                                commit_date = parse_date(
                                    commit["date"]).replace(
                                    tzinfo=None)
                                if commit_date >= cutoff_date:
                                    return True
                        return False
                    else:
                        # If we have total_commits but no details, include the
                        # metric
                        return True
                return False

            elif metric_type in ["repository_details", "code_statistics"]:
                # Check repository update dates
                if "updated_at" in value_data:
                    repo_date = parse_date(value_data["updated_at"]).replace(
                        tzinfo=None
                    )
                    return repo_date >= cutoff_date
                return True

            else:
                # For other GitHub metrics, include by default
                return True

        except Exception as e:
            self.logger.error(f"❌ Error parsing GitHub event dates: {e}")
            return True  # Include by default if error

    def _check_jira_event_dates(self, value_data, cutoff_date, metric_type):
        """Check Jira-specific event dates"""
        try:
            from dateutil.parser import parse as parse_date

            if metric_type == "issues":
                # Check issue creation/update dates
                issue_details = value_data.get("issue_details", [])
                for issue in issue_details:
                    if "created" in issue:
                        issue_date = parse_date(
                            issue["created"]).replace(
                            tzinfo=None)
                        if issue_date >= cutoff_date:
                            return True
                    if "updated" in issue:
                        issue_date = parse_date(
                            issue["updated"]).replace(
                            tzinfo=None)
                        if issue_date >= cutoff_date:
                            return True
                return len(issue_details) == 0  # Include if no issue details

            else:
                return True

        except Exception as e:
            self.logger.error(f"❌ Error parsing Jira event dates: {e}")
            return True  # Include by default if error

    def store_audit_record(
            self,
            job_id,
            job_type,
            team_id=None,
            status="started",
            job_metadata=None):
        """Store batch job audit record in PostgreSQL"""
        try:
            audit = BatchJobAudit(
                job_id=job_id,
                job_type=job_type,
                team_id=team_id,
                status=status,
                job_metadata=job_metadata or {},
            )

            db.session.add(audit)
            db.session.commit()
            return audit.id

        except Exception as e:
            db.session.rollback()
            self.logger.error(f"❌ Error storing audit record: {e}")
            return None

    def get_recent_batch_jobs(self, limit=50, team_id=None):
        """Get recent batch job audit records"""
        try:
            query = BatchJobAudit.query

            if team_id:
                query = query.filter_by(team_id=team_id)

            jobs = query.order_by(
                BatchJobAudit.start_time.desc()).limit(limit).all()

            return [job.to_dict() for job in jobs]

        except Exception as e:
            self.logger.error(f"❌ Error retrieving batch job records: {e}")
            return []

    
# Global service instance
postgresql_metrics_service = PostgreSQLMetricsService()
