import json
from datetime import datetime, timedelta
from sqlalchemy import text, func, and_, or_
from database_new import db
from models_new import MetricEnhanced, BatchJobAudit, Repository


class PostgreSQLMetricsService:
    """PostgreSQL-based metrics service replacing MongoDB functionality"""
    
    def store_metric(self, team_id, source, metric_type, metric_name, value, metadata=None, timestamp=None):
        """Store a single metric in PostgreSQL"""
        try:
            # Ensure value is a dict/list for JSON storage
            if isinstance(value, str):
                try:
                    value = json.loads(value)
                except json.JSONDecodeError:
                    # If it's not valid JSON, store as string in a wrapper
                    value = {'raw_value': value}
            
            # Create new enhanced metric record
            metric = MetricEnhanced(
                team_id=team_id,
                source=source,
                metric_type=metric_type,
                metric_name=metric_name,
                value=value,
                metric_metadata=metadata,  # Use metric_metadata instead of metadata
                timestamp=timestamp or datetime.utcnow()  # Use provided timestamp or current time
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
                value = metric_data['value']
                if isinstance(value, str):
                    try:
                        value = json.loads(value)
                    except json.JSONDecodeError:
                        value = {"raw_value": value}
                
                metric = MetricEnhanced(
                    team_id=metric_data['team_id'],
                    source=metric_data['source'],
                    metric_type=metric_data['metric_type'],
                    metric_name=metric_data['metric_name'],
                    value=value,
                    metric_metadata=metric_data.get('metadata', {}),
                    timestamp=metric_data.get('timestamp', datetime.utcnow())
                )
                metrics.append(metric)
            
            db.session.add_all(metrics)
            db.session.commit()
            return len(metrics)
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error storing metrics batch in PostgreSQL: {e}")
            return 0
    
    def get_team_metrics(self, team_id, source=None, days=30, metric_type=None, use_event_dates=False):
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
                print(f"DEBUG: Cutoff date for {days} days filter: {cutoff_date}")
                
                if use_event_dates and source == 'github':
                    # Filter by GitHub event dates stored in the metric values
                    # This is more complex as we need to check JSON fields
                    metrics = query.order_by(MetricEnhanced.timestamp.desc()).all()
                    
                    # Post-process to filter by GitHub event dates
                    filtered_metrics = []
                    for metric in metrics:
                        if self._is_within_event_date_range(metric, cutoff_date, source):
                            filtered_metrics.append(metric)
                    
                    # Convert to dictionary format
                    return [metric.to_dict() for metric in filtered_metrics]
                    
                else:
                    # Use PostgreSQL timestamp (original behavior)
                    query = query.filter(MetricEnhanced.timestamp >= cutoff_date)
            
            # Execute query with sorting
            metrics = query.order_by(MetricEnhanced.timestamp.desc()).all()
            
            # Convert to dictionary format compatible with MongoDB interface
            return [metric.to_dict() for metric in metrics]
            
        except Exception as e:
            print(f"❌ Error retrieving metrics from PostgreSQL: {e}")
            return []
    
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
                
            if source == 'github':
                return self._check_github_event_dates(metric.value, cutoff_date, metric.metric_type)
            elif source == 'jira':
                return self._check_jira_event_dates(metric.value, cutoff_date, metric.metric_type)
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
            
            if metric_type == 'pull_requests':
                # Check PR creation dates
                pr_details = value_data.get('pr_details', [])
                for pr in pr_details:
                    if 'created_at' in pr:
                        pr_date = parse_date(pr['created_at']).replace(tzinfo=None)
                        if pr_date >= cutoff_date:
                            return True
                return len(pr_details) == 0  # Include if no PR details
                        
            elif metric_type == 'commits':
                # For commits, first check total_commits in the main value
                total_commits = value_data.get('total_commits', 0)
                if total_commits > 0:
                    # Check commit details if available
                    commit_details = value_data.get('commit_details', [])
                    if commit_details:
                        for commit in commit_details:
                            # First check committer_date, then fall back to date
                            if 'committer_date' in commit:
                                commit_date = parse_date(commit['committer_date']).replace(tzinfo=None)
                                if commit_date >= cutoff_date:
                                    return True
                            elif 'date' in commit:
                                commit_date = parse_date(commit['date']).replace(tzinfo=None)
                                if commit_date >= cutoff_date:
                                    return True
                        return False
                    else:
                        # If we have total_commits but no details, include the metric
                        return True
                return False
                    
            elif metric_type in ['repository_details', 'code_statistics']:
                # Check repository update dates
                if 'updated_at' in value_data:
                    repo_date = parse_date(value_data['updated_at']).replace(tzinfo=None)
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
            
            if metric_type == 'issues':
                # Check issue creation/update dates
                issue_details = value_data.get('issue_details', [])
                for issue in issue_details:
                    if 'created' in issue:
                        issue_date = parse_date(issue['created']).replace(tzinfo=None)
                        if issue_date >= cutoff_date:
                            return True
                    if 'updated' in issue:
                        issue_date = parse_date(issue['updated']).replace(tzinfo=None)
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
            subquery = db.session.query(MetricEnhanced).filter(
                and_(
                    MetricEnhanced.team_id == team_id,
                    MetricEnhanced.source == source,
                    MetricEnhanced.metric_type.in_(metric_types)
                )
            ).order_by(
                MetricEnhanced.metric_type,
                MetricEnhanced.timestamp.desc()
            ).distinct(MetricEnhanced.metric_type).all()
            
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
            
            query = MetricEnhanced.query.filter(MetricEnhanced.timestamp < cutoff_date)
            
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
            
            result = db.session.execute(text(sql), {
                'team_id': team_id,
                'cutoff_date': cutoff_date
            })
            
            summary = {}
            for row in result:
                summary[row.source] = {
                    'total_records': row.total_records,
                    'metric_types': row.metric_types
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
    
    def store_audit_record(self, job_id, job_type, team_id=None, status='started', job_metadata=None):
        """Store batch job audit record in PostgreSQL"""
        try:
            audit = BatchJobAudit(
                job_id=job_id,
                job_type=job_type,
                team_id=team_id,
                status=status,
                job_metadata=job_metadata or {}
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
            
            jobs = query.order_by(BatchJobAudit.start_time.desc()).limit(limit).all()
            
            return [job.to_dict() for job in jobs]
            
        except Exception as e:
            print(f"❌ Error retrieving batch job records: {e}")
            return []
    
    def get_metrics_by_json_filter(self, team_id, json_path, value, operator='='):
        """Advanced JSON querying using PostgreSQL JSON operators"""
        try:
            if operator == '=':
                # Use ->> for text extraction and comparison
                query = MetricEnhanced.query.filter(
                    and_(
                        MetricEnhanced.team_id == team_id,
                        MetricEnhanced.value[json_path].astext == str(value)
                    )
                )
            elif operator == '>':
                # Cast to numeric for comparison
                query = MetricEnhanced.query.filter(
                    and_(
                        MetricEnhanced.team_id == team_id,
                        func.cast(MetricEnhanced.value[json_path].astext, db.Numeric) > value
                    )
                )
            elif operator == 'contains':
                # Use ? operator for key existence
                query = MetricEnhanced.query.filter(
                    and_(
                        MetricEnhanced.team_id == team_id,
                        MetricEnhanced.value.has_key(json_path)
                    )
                )
            
            metrics = query.order_by(MetricEnhanced.timestamp.desc()).all()
            return [metric.to_dict() for metric in metrics]
            
        except Exception as e:
            print(f"❌ Error in JSON filter query: {e}")
            return []
    
    def get_time_series_aggregation(self, team_id, source, metric_type, interval='hour', days=7):
        """Time-series aggregation using PostgreSQL date functions"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Choose date truncation based on interval
            if interval == 'hour':
                trunc_func = func.date_trunc('hour', MetricEnhanced.timestamp)
            elif interval == 'day':
                trunc_func = func.date_trunc('day', MetricEnhanced.timestamp)
            elif interval == 'week':
                trunc_func = func.date_trunc('week', MetricEnhanced.timestamp)
            else:
                trunc_func = func.date_trunc('hour', MetricEnhanced.timestamp)
            
            query = db.session.query(
                trunc_func.label('time_bucket'),
                func.count(MetricEnhanced.id).label('count'),
                func.array_agg(MetricEnhanced.value).label('values')
            ).filter(
                and_(
                    MetricEnhanced.team_id == team_id,
                    MetricEnhanced.source == source,
                    MetricEnhanced.metric_type == metric_type,
                    MetricEnhanced.timestamp >= cutoff_date
                )
            ).group_by('time_bucket').order_by('time_bucket')
            
            results = []
            for row in query.all():
                results.append({
                    'time_bucket': row.time_bucket.isoformat(),
                    'count': row.count,
                    'values': row.values
                })
            
            return results
            
        except Exception as e:
            print(f"❌ Error in time-series aggregation: {e}")
            return []
    
    def _get_github_metrics_from_tables(self, team_id, days, metric_type=None):
        """
        Fetch GitHub metrics from the new GitHub-specific tables
        
        Args:
            team_id: Team identifier
            days: Number of days to filter
            metric_type: Optional metric type filter
            
        Returns:
            List of metrics in the same format as MetricEnhanced.to_dict()
        """
        try:
            current_time = datetime.utcnow()
            cutoff_date = current_time - timedelta(days=days)
            
            print(f"DEBUG: Fetching GitHub metrics from tables for team {team_id}, last {days} days")
            print(f"DEBUG: Cutoff date: {cutoff_date}")
            
            metrics = []
            
            # Get selected repositories for this team
            repositories = Repository.query.filter_by(
                team_id=team_id, selected=True
            ).all()
            
            selected_repo_names = [repo.name for repo in repositories]
            print(f"DEBUG: Selected repositories: {selected_repo_names}")
            
            # Fetch from github_commits table
            if not metric_type or metric_type == 'commits':
                commits_metrics = self._fetch_github_commits(team_id, cutoff_date, selected_repo_names)
                metrics.extend(commits_metrics)
            
            # Fetch from github_pull_requests table
            if not metric_type or metric_type == 'pull_requests':
                pr_metrics = self._fetch_github_pull_requests(team_id, cutoff_date, selected_repo_names)
                metrics.extend(pr_metrics)
            
            # Fetch from github_contributors table
            if not metric_type or metric_type == 'contributors':
                contributor_metrics = self._fetch_github_contributors(team_id, cutoff_date, selected_repo_names)
                metrics.extend(contributor_metrics)
            
            # Fetch from github_languages table
            if not metric_type or metric_type == 'languages':
                language_metrics = self._fetch_github_languages(team_id, cutoff_date, selected_repo_names)
                metrics.extend(language_metrics)
            
            # Fetch from github_repositories table
            if not metric_type or metric_type == 'repository_details':
                repo_metrics = self._fetch_github_repositories(team_id, cutoff_date, selected_repo_names)
                metrics.extend(repo_metrics)
            
            print(f"DEBUG: Retrieved {len(metrics)} GitHub metrics from tables")
            return metrics
            
        except Exception as e:
            print(f"❌ Error fetching GitHub metrics from tables: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _fetch_github_commits(self, team_id, cutoff_date, repo_names):
        """Fetch commit metrics from github_commits table"""
        try:
            # Use raw SQL to query the github_commits table
            query = text("""
                SELECT 
                    id, team_id, repository_name, author, commit_hash, 
                    commit_message, commit_date, author_date, committer_date,
                    created_at, updated_at
                FROM github_commits 
                WHERE team_id = :team_id 
                AND commit_date >= :cutoff_date
                AND repository_name = ANY(:repo_names)
                ORDER BY commit_date DESC
            """)
            
            result = db.session.execute(query, {
                'team_id': team_id,
                'cutoff_date': cutoff_date,
                'repo_names': repo_names
            })
            
            commits_data = result.fetchall()
            
            # Group commits by repository
            commits_by_repo = {}
            for commit in commits_data:
                repo_name = commit.repository_name
                if repo_name not in commits_by_repo:
                    commits_by_repo[repo_name] = {
                        'total_commits': 0,
                        'developer_commits': {},
                        'commit_details': [],
                        'latest_commit_date': None
                    }
                
                commits_by_repo[repo_name]['total_commits'] += 1
                
                # Count by developer
                author = commit.author
                if author not in commits_by_repo[repo_name]['developer_commits']:
                    commits_by_repo[repo_name]['developer_commits'][author] = 0
                commits_by_repo[repo_name]['developer_commits'][author] += 1
                
                # Add commit details
                commit_detail = {
                    'sha': commit.commit_hash[:8] if commit.commit_hash else '',
                    'author': author,
                    'message': commit.commit_message[:100] if commit.commit_message else '',
                    'date': commit.commit_date.isoformat() if commit.commit_date else '',
                    'author_date': commit.author_date.isoformat() if commit.author_date else '',
                    'committer_date': commit.committer_date.isoformat() if commit.committer_date else ''
                }
                commits_by_repo[repo_name]['commit_details'].append(commit_detail)
                
                # Track latest commit date
                if commit.commit_date:
                    if not commits_by_repo[repo_name]['latest_commit_date'] or commit.commit_date > commits_by_repo[repo_name]['latest_commit_date']:
                        commits_by_repo[repo_name]['latest_commit_date'] = commit.commit_date
            
            # Convert to metrics format
            metrics = []
            for repo_name, data in commits_by_repo.items():
                metric = {
                    'id': f"commits_{repo_name}_{team_id}",
                    'team_id': team_id,
                    'source': 'github',
                    'metric_type': 'commits',
                    'metric_name': f'{repo_name}_commits',
                    'value': data,
                    'metadata': {
                        'repository': repo_name,
                        'event_date': data['latest_commit_date'].isoformat() if data['latest_commit_date'] else None,
                        'has_event_dates': True
                    },
                    'timestamp': data['latest_commit_date'] or datetime.utcnow(),
                    'created_at': datetime.utcnow()
                }
                metrics.append(metric)
            
            return metrics
            
        except Exception as e:
            print(f"❌ Error fetching GitHub commits: {e}")
            return []
    
    def _fetch_github_pull_requests(self, team_id, cutoff_date, repo_names):
        """Fetch pull request metrics from github_pull_requests table"""
        try:
            # Use raw SQL to query the github_pull_requests table
            query = text("""
                SELECT 
                    id, team_id, repository_name, pr_number, title, author,
                    state, created_at, updated_at, closed_at, merged_at,
                    additions, deletions, changed_files, comments_count,
                    review_comments_count
                FROM github_pull_requests 
                WHERE team_id = :team_id 
                AND created_at >= :cutoff_date
                AND repository_name = ANY(:repo_names)
                ORDER BY created_at DESC
            """)
            
            result = db.session.execute(query, {
                'team_id': team_id,
                'cutoff_date': cutoff_date,
                'repo_names': repo_names
            })
            
            prs_data = result.fetchall()
            
            # Group PRs by repository
            prs_by_repo = {}
            for pr in prs_data:
                repo_name = pr.repository_name
                if repo_name not in prs_by_repo:
                    prs_by_repo[repo_name] = {
                        'total_prs': 0,
                        'open_prs': 0,
                        'merged_prs': 0,
                        'closed_prs': 0,
                        'developer_prs': {},
                        'prs_by_date': {},
                        'pr_details': []
                    }
                
                prs_by_repo[repo_name]['total_prs'] += 1
                
                # Count by state
                state = pr.state
                if state == 'open':
                    prs_by_repo[repo_name]['open_prs'] += 1
                elif pr.merged_at:
                    prs_by_repo[repo_name]['merged_prs'] += 1
                else:
                    prs_by_repo[repo_name]['closed_prs'] += 1
                
                # Count by developer
                author = pr.author
                if author not in prs_by_repo[repo_name]['developer_prs']:
                    prs_by_repo[repo_name]['developer_prs'][author] = {
                        'total': 0, 'open': 0, 'merged': 0, 'closed': 0
                    }
                prs_by_repo[repo_name]['developer_prs'][author]['total'] += 1
                
                if state == 'open':
                    prs_by_repo[repo_name]['developer_prs'][author]['open'] += 1
                elif pr.merged_at:
                    prs_by_repo[repo_name]['developer_prs'][author]['merged'] += 1
                else:
                    prs_by_repo[repo_name]['developer_prs'][author]['closed'] += 1
                
                # Add PR details
                pr_detail = {
                    'number': pr.pr_number,
                    'title': pr.title,
                    'author': author,
                    'created_at': pr.created_at.isoformat() if pr.created_at else '',
                    'updated_at': pr.updated_at.isoformat() if pr.updated_at else '',
                    'closed_at': pr.closed_at.isoformat() if pr.closed_at else '',
                    'merged_at': pr.merged_at.isoformat() if pr.merged_at else '',
                    'state': state,
                    'is_merged': bool(pr.merged_at),
                    'comments': pr.comments_count or 0,
                    'review_comments': pr.review_comments_count or 0,
                    'additions': pr.additions or 0,
                    'deletions': pr.deletions or 0,
                    'changed_files': pr.changed_files or 0
                }
                prs_by_repo[repo_name]['pr_details'].append(pr_detail)
            
            # Convert to metrics format
            metrics = []
            for repo_name, data in prs_by_repo.items():
                metric = {
                    'id': f"prs_{repo_name}_{team_id}",
                    'team_id': team_id,
                    'source': 'github',
                    'metric_type': 'pull_requests',
                    'metric_name': f'{repo_name}_pull_requests',
                    'value': data,
                    'metadata': {
                        'repository': repo_name,
                        'has_event_dates': True
                    },
                    'timestamp': datetime.utcnow(),
                    'created_at': datetime.utcnow()
                }
                metrics.append(metric)
            
            return metrics
            
        except Exception as e:
            print(f"❌ Error fetching GitHub pull requests: {e}")
            return []
    
    def _fetch_github_contributors(self, team_id, cutoff_date, repo_names):
        """Fetch contributor metrics from github_contributors table"""
        try:
            # Use raw SQL to query the github_contributors table
            query = text("""
                SELECT 
                    id, team_id, repository_name, contributor_name, 
                    contributions_count, created_at, updated_at
                FROM github_contributors 
                WHERE team_id = :team_id 
                AND repository_name = ANY(:repo_names)
                ORDER BY contributions_count DESC
            """)
            
            result = db.session.execute(query, {
                'team_id': team_id,
                'repo_names': repo_names
            })
            
            contributors_data = result.fetchall()
            
            # Group contributors by repository
            contributors_by_repo = {}
            for contrib in contributors_data:
                repo_name = contrib.repository_name
                if repo_name not in contributors_by_repo:
                    contributors_by_repo[repo_name] = {
                        'total_contributors': 0,
                        'contributors': []
                    }
                
                contributors_by_repo[repo_name]['total_contributors'] += 1
                contributors_by_repo[repo_name]['contributors'].append(contrib.contributor_name)
            
            # Convert to metrics format
            metrics = []
            for repo_name, data in contributors_by_repo.items():
                metric = {
                    'id': f"contributors_{repo_name}_{team_id}",
                    'team_id': team_id,
                    'source': 'github',
                    'metric_type': 'contributors',
                    'metric_name': f'{repo_name}_contributors',
                    'value': data,
                    'metadata': {
                        'repository': repo_name
                    },
                    'timestamp': datetime.utcnow(),
                    'created_at': datetime.utcnow()
                }
                metrics.append(metric)
            
            return metrics
            
        except Exception as e:
            print(f"❌ Error fetching GitHub contributors: {e}")
            return []
    
    def _fetch_github_languages(self, team_id, cutoff_date, repo_names):
        """Fetch language metrics from github_languages table"""
        try:
            # Use raw SQL to query the github_languages table
            query = text("""
                SELECT 
                    id, team_id, repository_name, language_name, 
                    lines_of_code, created_at, updated_at
                FROM github_languages 
                WHERE team_id = :team_id 
                AND repository_name = ANY(:repo_names)
                ORDER BY lines_of_code DESC
            """)
            
            result = db.session.execute(query, {
                'team_id': team_id,
                'repo_names': repo_names
            })
            
            languages_data = result.fetchall()
            
            # Group languages by repository
            languages_by_repo = {}
            for lang in languages_data:
                repo_name = lang.repository_name
                if repo_name not in languages_by_repo:
                    languages_by_repo[repo_name] = {}
                
                languages_by_repo[repo_name][lang.language_name] = lang.lines_of_code
            
            # Convert to metrics format
            metrics = []
            for repo_name, languages in languages_by_repo.items():
                metric = {
                    'id': f"languages_{repo_name}_{team_id}",
                    'team_id': team_id,
                    'source': 'github',
                    'metric_type': 'languages',
                    'metric_name': f'{repo_name}_languages',
                    'value': languages,
                    'metadata': {
                        'repository': repo_name
                    },
                    'timestamp': datetime.utcnow(),
                    'created_at': datetime.utcnow()
                }
                metrics.append(metric)
            
            return metrics
            
        except Exception as e:
            print(f"❌ Error fetching GitHub languages: {e}")
            return []
    
    def _fetch_github_repositories(self, team_id, cutoff_date, repo_names):
        """Fetch repository details from github_repositories table"""
        try:
            # Use raw SQL to query the github_repositories table
            query = text("""
                SELECT 
                    id, team_id, repository_name, full_name, description,
                    private, created_at, updated_at, pushed_at, size,
                    stargazers_count, forks_count, open_issues_count,
                    default_branch, language, topics
                FROM github_repositories 
                WHERE team_id = :team_id 
                AND repository_name = ANY(:repo_names)
            """)
            
            result = db.session.execute(query, {
                'team_id': team_id,
                'repo_names': repo_names
            })
            
            repos_data = result.fetchall()
            
            # Convert to metrics format
            metrics = []
            for repo in repos_data:
                repo_details = {
                    'name': repo.repository_name,
                    'full_name': repo.full_name,
                    'description': repo.description or '',
                    'private': repo.private,
                    'created_at': repo.created_at.isoformat() if repo.created_at else '',
                    'updated_at': repo.updated_at.isoformat() if repo.updated_at else '',
                    'pushed_at': repo.pushed_at.isoformat() if repo.pushed_at else '',
                    'size': repo.size or 0,
                    'stargazers_count': repo.stargazers_count or 0,
                    'forks_count': repo.forks_count or 0,
                    'open_issues_count': repo.open_issues_count or 0,
                    'default_branch': repo.default_branch or 'main',
                    'language': repo.language,
                    'topics': repo.topics or []
                }
                
                metric = {
                    'id': f"repo_{repo.repository_name}_{team_id}",
                    'team_id': team_id,
                    'source': 'github',
                    'metric_type': 'repository_details',
                    'metric_name': repo.full_name or repo.repository_name,
                    'value': repo_details,
                    'metadata': {
                        'repository': repo.repository_name
                    },
                    'timestamp': datetime.utcnow(),
                    'created_at': datetime.utcnow()
                }
                metrics.append(metric)
            
            return metrics
            
        except Exception as e:
            print(f"❌ Error fetching GitHub repositories: {e}")
            return []


# Global service instance
postgresql_metrics_service = PostgreSQLMetricsService() 