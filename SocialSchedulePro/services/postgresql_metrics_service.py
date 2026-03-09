import json
from datetime import datetime, timedelta
from sqlalchemy import text, func, and_, or_
from database_new import db
from models_new import MetricEnhanced, BatchJobAudit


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
    
    def get_team_metrics(self, team_id, source=None, days=30, metric_type=None):
        """Retrieve metrics for a team with filtering options"""
        try:
            query = MetricEnhanced.query.filter_by(team_id=team_id)
            
            if source:
                query = query.filter_by(source=source)
            
            if metric_type:
                query = query.filter_by(metric_type=metric_type)
            
            # Add date filter based on actual Git timestamps for commits
            if days:
                cutoff_date = datetime.utcnow() - timedelta(days=days)
                query = query.filter(MetricEnhanced.timestamp >= cutoff_date)
            
            # Execute query with sorting
            metrics = query.order_by(MetricEnhanced.timestamp.desc()).all()
            
            # Convert to dictionary format compatible with MongoDB interface
            return [metric.to_dict() for metric in metrics]
            
        except Exception as e:
            print(f"❌ Error retrieving metrics from PostgreSQL: {e}")
            return []
    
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
        """Get time-series aggregation of metrics using PostgreSQL window functions"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Determine time truncation based on interval
            interval_map = {
                'hour': "date_trunc('hour', timestamp)",
                'day': "date_trunc('day', timestamp)", 
                'week': "date_trunc('week', timestamp)",
                'month': "date_trunc('month', timestamp)"
            }
            
            truncate_expr = interval_map.get(interval, "date_trunc('hour', timestamp)")
            
            sql = f"""
            SELECT 
                {truncate_expr} as time_bucket,
                COUNT(*) as metric_count,
                AVG(CAST(value->>'value' AS NUMERIC)) as avg_value,
                MIN(CAST(value->>'value' AS NUMERIC)) as min_value,
                MAX(CAST(value->>'value' AS NUMERIC)) as max_value
            FROM metrics_enhanced 
            WHERE team_id = :team_id 
              AND source = :source 
              AND metric_type = :metric_type
              AND timestamp >= :cutoff_date
            GROUP BY time_bucket 
            ORDER BY time_bucket
            """
            
            result = db.session.execute(text(sql), {
                'team_id': team_id,
                'source': source, 
                'metric_type': metric_type,
                'cutoff_date': cutoff_date
            })
            
            return [dict(row) for row in result]
            
        except Exception as e:
            print(f"❌ Error getting time series aggregation: {e}")
            return []
    

    
    def get_individual_commits_filtered(self, team_id, days=30):
        """Get individual commits filtered by their actual Git commit timestamps"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Query individual commits using their Git timestamps
            query = MetricEnhanced.query.filter(
                and_(
                    MetricEnhanced.team_id == team_id,
                    MetricEnhanced.source == 'github',
                    MetricEnhanced.metric_type == 'commit',  # Individual commits
                    MetricEnhanced.timestamp >= cutoff_date   # This is now the Git commit timestamp!
                )
            ).order_by(MetricEnhanced.timestamp.desc())
            
            commits = query.all()
            
            print(f"📊 Found {len(commits)} individual commits in last {days} days using Git timestamps")
            
            # Group commits by repository for processing
            commits_by_repo = {}
            for commit_metric in commits:
                commit_data = commit_metric.value
                repo = commit_data.get('repository')
                
                if repo not in commits_by_repo:
                    commits_by_repo[repo] = []
                
                commits_by_repo[repo].append({
                    'sha': commit_data.get('sha'),
                    'author_login': commit_data.get('author_login'),
                    'author_name': commit_data.get('author_name'),
                    'commit_date': commit_data.get('commit_date'),
                    'commit_message': commit_data.get('commit_message'),
                    'repository': repo,
                    'timestamp': commit_metric.timestamp,
                    'stats': commit_data.get('stats', {}),
                    'files_changed': commit_data.get('files_changed', 0)
                })
            
            # Create aggregated metrics compatible with existing dashboard code
            aggregated_metrics = []
            
            for repo, repo_commits in commits_by_repo.items():
                # Aggregate data for this repository
                developer_commits = {}
                commits_by_month = {}
                
                for commit in repo_commits:
                    # Developer stats
                    author = commit.get('author_login') or commit.get('author_name', 'Unknown')
                    developer_commits[author] = developer_commits.get(author, 0) + 1
                    
                    # Monthly distribution based on Git commit date
                    if commit.get('commit_date'):
                        month = commit['commit_date'][:7]  # YYYY-MM
                        commits_by_month[month] = commits_by_month.get(month, 0) + 1
                
                # Create aggregated metric for this repository
                aggregated_data = {
                    'total_commits': len(repo_commits),
                    'developer_commits': developer_commits,
                    'commits_by_month': commits_by_month,
                    'repository': repo,
                    'filtered_by_git_timestamps': True,
                    'commits_within_period': len(repo_commits),
                    'period_days': days
                }
                
                # Create mock metric object compatible with existing code
                class MockCommitMetric:
                    def __init__(self, data, repo_name):
                        self.id = f"filtered_{repo_name}_{days}days"
                        self.team_id = team_id
                        self.source = 'github'
                        self.metric_type = 'commits'
                        self.metric_name = f'{repo_name}_commits_filtered'
                        self.value = json.dumps(data) if isinstance(data, dict) else str(data)
                        self.timestamp = datetime.utcnow()
                        self.metadata = {'filtered_by_git_timestamps': True, 'repository': repo_name}
                
                aggregated_metrics.append(MockCommitMetric(aggregated_data, repo))
            
            return aggregated_metrics
            
        except Exception as e:
            print(f"❌ Error retrieving filtered commits: {e}")
            return []
    
    def get_commits_summary_for_dashboard(self, team_id, days=30):
        """Get commit data properly filtered by Git timestamps for dashboard display"""
        try:
            print(f"📊 Getting commit summary for team {team_id}, filtered by Git timestamps for last {days} days")
            
            # Get individual commits filtered by their Git timestamps
            filtered_commits = self.get_individual_commits_filtered(team_id, days)
            
            # Also get summary metrics for additional data
            summary_metrics = self.get_team_metrics(
                team_id=team_id,
                source='github',
                metric_type='commits_summary',
                days=None  # Don't filter summary by date
            )
            
            # Combine results - prioritize filtered individual commits
            if filtered_commits:
                print(f"✅ Using filtered individual commits: {len(filtered_commits)} repository groups")
                return filtered_commits
            elif summary_metrics:
                print(f"⚠️ Falling back to summary metrics: {len(summary_metrics)} summaries")
                return [self.convert_pg_metric_to_legacy_format(metric) for metric in summary_metrics]
            else:
                print(f"📊 No commit data found for team {team_id}")
                return []
            
        except Exception as e:
            print(f"❌ Error getting commits summary: {e}")
            return []
    
    def convert_pg_metric_to_legacy_format(self, pg_metric_dict):
        """Convert PostgreSQL metric dict to legacy Metric object format"""
        class MockMetric:
            def __init__(self, pg_data):
                # Handle both dictionary and object formats
                if isinstance(pg_data, dict):
                    self.id = pg_data['id']
                    self.team_id = pg_data['team_id']
                    self.source = pg_data['source']
                    self.metric_type = pg_data['metric_type']
                    self.metric_name = pg_data['metric_name']
                    self.value = json.dumps(pg_data['value']) if isinstance(pg_data['value'], (dict, list)) else str(pg_data['value'])
                    self.timestamp = pg_data['timestamp']
                    self.metadata = pg_data.get('metric_metadata', {})
                else:
                    # Handle object format (MockMetric or SQLAlchemy model)
                    self.id = getattr(pg_data, 'id', None)
                    self.team_id = getattr(pg_data, 'team_id', None)
                    self.source = getattr(pg_data, 'source', None)
                    self.metric_type = getattr(pg_data, 'metric_type', None)
                    self.metric_name = getattr(pg_data, 'metric_name', None)
                    value = getattr(pg_data, 'value', None)
                    self.value = json.dumps(value) if isinstance(value, (dict, list)) else str(value) if value is not None else ''
                    self.timestamp = getattr(pg_data, 'timestamp', None)
                    self.metadata = getattr(pg_data, 'metadata', {}) or getattr(pg_data, 'metric_metadata', {}) or {}
            
            def __getitem__(self, key):
                """Make MockMetric subscriptable for template compatibility"""
                if hasattr(self, key):
                    return getattr(self, key)
                else:
                    raise KeyError(f"'{key}' not found in MockMetric")
            
            def __contains__(self, key):
                """Support 'in' operator for template compatibility"""
                return hasattr(self, key)
        
        return MockMetric(pg_metric_dict)


# Global service instance
postgresql_metrics_service = PostgreSQLMetricsService() 