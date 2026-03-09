import json
from datetime import datetime, timedelta
from sqlalchemy import text, func, and_, or_
from database_new import db
from github_model import (
    MetricEnhanced,
    BatchJobAudit,
    GitHubPullRequest,
    GitHubCommit,
    GitHubPullRequestReview,
    Repository,
    GitHubLanguage,
    GitHubTeamMemberActivity,
)


class PostgreSQLMetricsService:
    """PostgreSQL-based metrics service replacing MongoDB functionality"""

    def store_metric(
        self,
        team_id,
        source,
        metric_type,
        metric_name,
        value,
        metadata=None,
        timestamp=None,
    ):
        """Store a single metric in PostgreSQL"""
        try:
            # Ensure value is a dict/list for JSON storage
            if isinstance(value, str):
                try:
                    value = json.loads(value)
                except json.JSONDecodeError:
                    # If it's not valid JSON, store as string in a wrapper
                    value = {"raw_value": value}

            # Create new enhanced metric record
            metric = MetricEnhanced(
                team_id=team_id,
                source=source,
                metric_type=metric_type,
                metric_name=metric_name,
                value=value,
                metric_metadata=metadata,  # Use metric_metadata instead of metadata
                timestamp=timestamp
                or datetime.utcnow(),  # Use provided timestamp or current time
            )

            db.session.add(metric)
            db.session.commit()

            return metric.id

        except Exception as e:
            db.session.rollback()
            print(f"❌ Error storing metric: {e}")
            return None

    def store_metrics_batch(self, metrics_data):
        """Store multiple metrics in PostgreSQL efficiently"""
        try:
            if not metrics_data:
                return 0

            metrics = []
            for metric_data in metrics_data:
                value = metric_data["value"]
                if isinstance(value, str):
                    try:
                        value = json.loads(value)
                    except json.JSONDecodeError:
                        value = {"raw_value": value}

                metric = MetricEnhanced(
                    team_id=metric_data["team_id"],
                    source=metric_data["source"],
                    metric_type=metric_data["metric_type"],
                    metric_name=metric_data["metric_name"],
                    value=value,
                    metric_metadata=metric_data.get("metadata", {}),
                    timestamp=metric_data.get("timestamp", datetime.utcnow()),
                )
                metrics.append(metric)

            db.session.add_all(metrics)
            db.session.commit()
            return len(metrics)

        except Exception as e:
            db.session.rollback()
            print(f"❌ Error storing metrics batch in PostgreSQL: {e}")
            return 0

    def get_team_metrics(
            self,
            team_id,
            source=None,
            days=30,
            metric_type=None,
            use_event_dates=False):
        """
        Retrieve metrics for a team with filtering options

        Args:
            team_id: Team identifier
            source: Data source filter (github, jira, sonar)
            days: Number of days to filter
            metric_type: Type of metric to filter
            use_event_dates: If True, filter by GitHub/Jira event dates instead of PostgreSQL timestamp
        """
        try:
            # If source is github, fetch from GitHub tables and convert to
            # metrics format
            if source == "github":
                return self._get_github_metrics_from_tables(
                    team_id, days, metric_type)

            # For other sources, use the existing MetricEnhanced table
            query = MetricEnhanced.query.filter_by(team_id=team_id)

            if source:
                query = query.filter_by(source=source)

            if metric_type:
                query = query.filter_by(metric_type=metric_type)

            # Add date filter
            if days:
                current_time = datetime.utcnow()
                print(f"DEBUG: Current system time: {current_time}")
                cutoff_date = current_time - timedelta(days=days)
                print(
                    f"DEBUG: Cutoff date for {days} days filter: {cutoff_date}")

                if use_event_dates and source == "github":
                    # Filter by GitHub event dates stored in the metric values
                    # This is more complex as we need to check JSON fields
                    metrics = query.order_by(
                        MetricEnhanced.timestamp.desc()).all()

                    # Post-process to filter by GitHub event dates
                    filtered_metrics = []
                    for metric in metrics:
                        if self._is_within_event_date_range(
                            metric, cutoff_date, source
                        ):
                            filtered_metrics.append(metric)

                    # Convert to dictionary format
                    return [metric.to_dict() for metric in filtered_metrics]

                else:
                    # Use PostgreSQL timestamp (original behavior)
                    query = query.filter(
                        MetricEnhanced.timestamp >= cutoff_date)

            # Execute query with sorting
            metrics = query.order_by(MetricEnhanced.timestamp.desc()).all()

            # Convert to dictionary format compatible with MongoDB interface
            return [metric.to_dict() for metric in metrics]

        except Exception as e:
            print(f"❌ Error retrieving metrics from PostgreSQL: {e}")
            return []

    def _get_github_metrics_from_tables(self, team_id, days=30, metric_type=None):
        """
        Fetch GitHub metrics from the new GitHub tables and convert to metrics format
        """
        print(f"[DEBUG] _get_github_metrics_from_tables called for team {team_id}, days {days}, metric_type {metric_type}")
        try:
            # Get repositories for this team
            repositories = Repository.query.filter_by(team_id=team_id, selected=True).all()
            repo_ids = [repo.id for repo in repositories]

            print(f"[DEBUG] Found {len(repositories)} selected repositories: {[r.name for r in repositories]}")

            if not repo_ids:
                print(f"[DEBUG] No selected repositories found for team {team_id}")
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
                                        "date": commit.commit_date.isoformat()
                                    }
                                    for commit in commits
                                ]
                            },
                            "timestamp": datetime.utcnow(),
                            "metadata": {"repository": repo.name}
                        })

<<<<<<< HEAD
            # Fetch PR reviews if no specific metric type or if metric_type is
            # pr_reviews or pull_requests_quality
            if not metric_type or metric_type == "pr_reviews" or metric_type == "pull_requests_quality":
                reviews = (
                    GitHubPullRequestReview.query.join(GitHubPullRequest)
                    .filter(
                        GitHubPullRequest.repo_id.in_(repo_ids),
                        GitHubPullRequestReview.submitted_at >= cutoff_date,
                    )
                    .all()
                )

                if reviews:
                    # Group reviews by repository
                    reviews_by_repo = {}
                    for review in reviews:
                        repo_name = next(
                            (
                                repo.name
                                for repo in repositories
                                if repo.id == review.pr_id
                            ),
                            "Unknown",
                        )
                        if repo_name not in reviews_by_repo:
                            reviews_by_repo[repo_name] = []
                        reviews_by_repo[repo_name].append(review)

                    # Create metrics for each repository
                    for repo_name, review_list in reviews_by_repo.items():
                        # Get PRs for this repository
                        repo_id_for_name = next((repo.id for repo in repositories if repo.name == repo_name), None)
                        repo_prs = GitHubPullRequest.query.filter(
                            GitHubPullRequest.repo_id.in_(repo_ids),
                            GitHubPullRequest.created_at >= cutoff_date,
                            GitHubPullRequest.repo_id == repo_id_for_name
=======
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
>>>>>>> 271f3f2b155d3503da58f8866687fc9d0a6592fa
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
<<<<<<< HEAD
                                "metric_type": "pr_reviews",
                                "metric_name": f"PR Reviews - {repo_name}",
                                "value": {
                                    "total_reviews": len(review_list),
                                    "approved_reviews": len(
                                        [r for r in review_list if r.state == "APPROVED"]
                                    ),
                                    "review_details": [
                                        {
                                            "reviewer": r.reviewer_name,
                                            "state": r.state,
                                            "submitted_at": (
                                                r.submitted_at.isoformat()
                                                if r.submitted_at
                                                else None
                                            ),
                                            "pr_number": r.pr_id,
                                        }
                                        for r in review_list
                                    ]
                                },
                                "metadata": {"repository": repo_name},
=======
                                "metric_type": "languages",
                                "metric_name": f"{repo.name}_languages",
                                "value": language_stats,
>>>>>>> 271f3f2b155d3503da58f8866687fc9d0a6592fa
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

            print(f"[DEBUG] Returning {len(metrics)} metrics")
            return metrics

        except Exception as e:
            print(f"❌ Error fetching GitHub metrics from tables: {e}")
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
            print(f"❌ Error checking event date range: {e}")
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
            print(f"❌ Error parsing GitHub event dates: {e}")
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
            print(f"❌ Error parsing Jira event dates: {e}")
            return True  # Include by default if error

    def get_latest_metrics_by_type(self, team_id, source, metric_types):
        """Get the latest metric for each specified type using PostgreSQL window functions"""
        try:
            # Use DISTINCT ON for efficient latest-per-group query
            subquery = (
                db.session.query(MetricEnhanced) .filter(
                    and_(
                        MetricEnhanced.team_id == team_id,
                        MetricEnhanced.source == source,
                        MetricEnhanced.metric_type.in_(metric_types),
                    )) .order_by(
                    MetricEnhanced.metric_type,
                    MetricEnhanced.timestamp.desc()) .distinct(
                    MetricEnhanced.metric_type) .all())

            results = {}
            for metric in subquery:
                results[metric.metric_type] = metric.to_dict()

            return results

        except Exception as e:
            print(f"❌ Error retrieving latest metrics: {e}")
            return {}

    def delete_old_metrics(self, team_id=None, days=30):
        """Delete old metrics beyond retention period"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)

            query = MetricEnhanced.query.filter(
                MetricEnhanced.timestamp < cutoff_date)

            if team_id:
                query = query.filter_by(team_id=team_id)

            count = query.count()
            query.delete(synchronize_session=False)
            db.session.commit()

            return count

        except Exception as e:
            db.session.rollback()
            print(f"❌ Error deleting old metrics: {e}")
            return 0

    def get_metrics_summary(self, team_id, days=30):
        """Get summary statistics for team metrics using PostgreSQL aggregation"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)

            # Use raw SQL for complex aggregation with JSON_AGG
            sql = """
            WITH metric_stats AS (
                SELECT
                    source,
                    metric_type,
                    COUNT(*) as count,
                    MAX(timestamp) as latest_timestamp,
                    MIN(timestamp) as earliest_timestamp
                FROM metrics_enhanced
                WHERE team_id = :team_id
                  AND timestamp >= :cutoff_date
                GROUP BY source, metric_type
            )
            SELECT
                source,
                SUM(count) as total_records,
                JSON_AGG(
                    JSON_BUILD_OBJECT(
                        'type', metric_type,
                        'count', count,
                        'latest', latest_timestamp,
                        'earliest', earliest_timestamp
                    )
                ) as metric_types
            FROM metric_stats
            GROUP BY source
            """

            result = db.session.execute(
                text(sql), {"team_id": team_id, "cutoff_date": cutoff_date}
            )

            summary = {}
            for row in result:
                summary[row.source] = {
                    "total_records": row.total_records,
                    "metric_types": row.metric_types,
                }

            return summary

        except Exception as e:
            print(f"❌ Error getting metrics summary: {e}")
            return {}

    def update_metric_metadata(self, metric_id, metadata):
        """Update metadata for a specific metric"""
        try:
            metric = MetricEnhanced.query.get(metric_id)
            if metric:
                metric.metric_metadata = metadata
                db.session.commit()
                return True
            return False

        except Exception as e:
            db.session.rollback()
            print(f"❌ Error updating metric metadata: {e}")
            return False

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
            print(f"❌ Error storing audit record: {e}")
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
            print(f"❌ Error retrieving batch job records: {e}")
            return []

    def get_metrics_by_json_filter(
            self,
            team_id,
            json_path,
            value,
            operator="="):
        """Advanced JSON querying using PostgreSQL JSON operators"""
        try:
            if operator == "=":
                # Use ->> for text extraction and comparison
                query = MetricEnhanced.query.filter(
                    and_(
                        MetricEnhanced.team_id == team_id,
                        MetricEnhanced.value[json_path].astext == str(value),
                    )
                )
            elif operator == ">":
                # Cast to numeric for comparison
                query = MetricEnhanced.query.filter(
                    and_(
                        MetricEnhanced.team_id == team_id,
                        func.cast(
                            MetricEnhanced.value[json_path].astext,
                            db.Numeric) > value,
                    ))
            elif operator == "contains":
                # Use ? operator for key existence
                query = MetricEnhanced.query.filter(
                    and_(
                        MetricEnhanced.team_id == team_id,
                        MetricEnhanced.value.has_key(json_path),
                    )
                )

            metrics = query.order_by(MetricEnhanced.timestamp.desc()).all()
            return [metric.to_dict() for metric in metrics]

        except Exception as e:
            print(f"❌ Error in JSON filter query: {e}")
            return []

    def get_time_series_aggregation(
        self, team_id, source, metric_type, interval="hour", days=7
    ):
        """Time-series aggregation using PostgreSQL date functions"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)

            # Choose date truncation based on interval
            if interval == "hour":
                trunc_func = func.date_trunc("hour", MetricEnhanced.timestamp)
            elif interval == "day":
                trunc_func = func.date_trunc("day", MetricEnhanced.timestamp)
            elif interval == "week":
                trunc_func = func.date_trunc("week", MetricEnhanced.timestamp)
            else:
                trunc_func = func.date_trunc("hour", MetricEnhanced.timestamp)

            query = (
                db.session.query(
                    trunc_func.label("time_bucket"),
                    func.count(MetricEnhanced.id).label("count"),
                    func.array_agg(MetricEnhanced.value).label("values"),
                )
                .filter(
                    and_(
                        MetricEnhanced.team_id == team_id,
                        MetricEnhanced.source == source,
                        MetricEnhanced.metric_type == metric_type,
                        MetricEnhanced.timestamp >= cutoff_date,
                    )
                )
                .group_by("time_bucket")
                .order_by("time_bucket")
            )

            results = []
            for row in query.all():
                results.append(
                    {
                        "time_bucket": row.time_bucket.isoformat(),
                        "count": row.count,
                        "values": row.values,
                    }
                )

            return results

        except Exception as e:
            print(f"❌ Error in time-series aggregation: {e}")
            return []


# Global service instance
postgresql_metrics_service = PostgreSQLMetricsService()
