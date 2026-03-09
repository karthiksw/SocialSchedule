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
        """
        Get team metrics with filtering based on actual activity dates in the value field.
        This is particularly important for GitHub metrics where we want to filter by
        commit dates and PR dates rather than collection timestamps.
        """
        try:
            # Calculate the cutoff date
            cutoff_date = (datetime.utcnow() - timedelta(days=days)).strftime('%Y-%m-%d')
            
            # Base query for metrics
            query = """
                SELECT m.*
                FROM metrics m
                WHERE m.team_id = :team_id
            """
            
            params = {'team_id': team_id, 'cutoff_date': cutoff_date}
            
            # Add source filter if specified
            if source:
                query += " AND m.source = :source"
                params['source'] = source
            
            # Add metric type filter if specified
            if metric_type:
                query += " AND m.metric_type = :metric_type"
                params['metric_type'] = metric_type
            
            # Special handling for GitHub metrics to filter by actual activity dates
            if source == 'github':
                if metric_type == 'commits':
                    # Filter commits based on actual commit dates in the value field
                    query = """
                        WITH commit_dates AS (
                            SELECT 
                                m.*,
                                jsonb_array_elements(CAST(m.value::json->'commit_details' AS jsonb)) AS commit
                            FROM metrics m
                            WHERE m.team_id = :team_id
                            AND m.source = 'github'
                            AND m.metric_type = 'commits'
                        )
                        SELECT DISTINCT m.*
                        FROM metrics m
                        INNER JOIN commit_dates cd ON cd.id = m.id
                        WHERE cd.commit->>'date' >= :cutoff_date
                    """
                elif metric_type == 'pull_requests':
                    # Filter PRs based on actual PR creation dates in the value field
                    query = """
                        WITH pr_dates AS (
                            SELECT 
                                m.*,
                                jsonb_array_elements(CAST(m.value::json->'pr_details' AS jsonb)) AS pr
                            FROM metrics m
                            WHERE m.team_id = :team_id
                            AND m.source = 'github'
                            AND m.metric_type = 'pull_requests'
                        )
                        SELECT DISTINCT m.*
                        FROM metrics m
                        INNER JOIN pr_dates pd ON pd.id = m.id
                        WHERE pd.pr->>'created_at' >= :cutoff_date
                    """
                else:
                    # For other GitHub metrics, use regular timestamp filtering
                    query += " AND m.timestamp >= :cutoff_timestamp"
                    params['cutoff_timestamp'] = datetime.utcnow() - timedelta(days=days)
            else:
                # For non-GitHub metrics, use regular timestamp filtering
                query += " AND m.timestamp >= :cutoff_timestamp"
                params['cutoff_timestamp'] = datetime.utcnow() - timedelta(days=days)
            
            # Execute query
            result = db.session.execute(text(query), params)
            metrics = result.fetchall()
            
            # Convert to list of dicts for consistency
            return [
                {
                    'id': metric.id,
                    'team_id': metric.team_id,
                    'source': metric.source,
                    'metric_type': metric.metric_type,
                    'metric_name': metric.metric_name,
                    'value': json.loads(metric.value) if metric.value else {},
                    'timestamp': metric.timestamp
                }
                for metric in metrics
            ]
            
        except Exception as e:
            print(f"Error getting team metrics: {e}")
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

    def get_metrics_by_date_range(self, team_id, start_date, end_date, source=None, metric_type=None):
        """
        Get metrics within a specific date range based on actual activity dates.
        Dates should be provided in YYYY-MM-DD format.
        """
        try:
            query = """
                WITH github_dates AS (
                    SELECT 
                        m.*,
                        CASE 
                            WHEN m.metric_type = 'commits' THEN
                                jsonb_array_elements(CAST(m.value::json->'commit_details' AS jsonb))->>'date'
                            WHEN m.metric_type = 'pull_requests' THEN
                                jsonb_array_elements(CAST(m.value::json->'pr_details' AS jsonb))->>'created_at'
                        END as activity_date
                    FROM metrics m
                    WHERE m.team_id = :team_id
                    AND m.source = 'github'
                )
                SELECT DISTINCT m.*
                FROM metrics m
                LEFT JOIN github_dates gd ON gd.id = m.id
                WHERE 
                    (m.source != 'github' AND m.timestamp BETWEEN :start_date AND :end_date)
                    OR 
                    (m.source = 'github' AND gd.activity_date BETWEEN :start_date AND :end_date)
            """
            
            params = {
                'team_id': team_id,
                'start_date': start_date,
                'end_date': end_date
            }
            
            if source:
                query += " AND m.source = :source"
                params['source'] = source
            
            if metric_type:
                query += " AND m.metric_type = :metric_type"
                params['metric_type'] = metric_type
            
            result = db.session.execute(text(query), params)
            metrics = result.fetchall()
            
            return [
                {
                    'id': metric.id,
                    'team_id': metric.team_id,
                    'source': metric.source,
                    'metric_type': metric.metric_type,
                    'metric_name': metric.metric_name,
                    'value': json.loads(metric.value) if metric.value else {},
                    'timestamp': metric.timestamp
                }
                for metric in metrics
            ]
            
        except Exception as e:
            print(f"Error getting metrics by date range: {e}")
            return []


# Global service instance
postgresql_metrics_service = PostgreSQLMetricsService() 