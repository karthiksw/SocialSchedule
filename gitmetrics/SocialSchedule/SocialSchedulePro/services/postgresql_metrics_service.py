import json
from datetime import datetime, timedelta, UTC
from sqlalchemy import text, func, and_, or_
from database_new import db
from models_new import Metric, BatchJobAudit


class PostgreSQLMetricsService:
    """PostgreSQL-based metrics service replacing MongoDB functionality"""
    
    def store_metric(self, team_id, source, metric_type, metric_name, value, metadata=None, timestamp=None):
        """Store a single metric in PostgreSQL"""
        try:
            # Ensure value is JSON string for storage
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            
            # Create new metric record
            metric = Metric(
                team_id=team_id,
                source=source,
                metric_type=metric_type,
                metric_name=metric_name,
                value=value,
                metadata=json.dumps(metadata) if metadata else None,
                timestamp=timestamp or datetime.now(UTC)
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
                if isinstance(value, (dict, list)):
                    value = json.dumps(value)
                
                metadata = metric_data.get('metadata')
                if metadata and isinstance(metadata, (dict, list)):
                    metadata = json.dumps(metadata)
                
                metric = Metric(
                    team_id=metric_data['team_id'],
                    source=metric_data['source'],
                    metric_type=metric_data['metric_type'],
                    metric_name=metric_data['metric_name'],
                    value=value,
                    metadata=metadata,
                    timestamp=metric_data.get('timestamp', datetime.now(UTC))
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
            query = Metric.query.filter_by(team_id=team_id)
            
            if source:
                query = query.filter_by(source=source)
            
            if metric_type:
                query = query.filter_by(metric_type=metric_type)
            
            # Add date filter based on activity dates in value field
            if days and source == 'github':
                cutoff_date = datetime.now(UTC) - timedelta(days=days)
                cutoff_str = cutoff_date.isoformat()
                
                # Get all metrics and filter in Python
                # This is not as efficient but guarantees correct date filtering
                metrics = query.order_by(Metric.timestamp.desc()).all()
                filtered_metrics = []
                
                for metric in metrics:
                    try:
                        # Parse JSON value
                        if isinstance(metric.value, str):
                            value = json.loads(metric.value)
                        else:
                            value = metric.value
                        
                        if metric.metric_type == 'pull_requests':
                            # Check PR creation dates
                            pr_details = value.get('pr_details', [])
                            has_valid_dates = False
                            has_recent_pr = False
                            for pr in pr_details:
                                try:
                                    if pr.get('created_at'):
                                        pr_date = datetime.fromisoformat(pr['created_at'].replace('Z', '+00:00')).replace(tzinfo=UTC)
                                        if (datetime.now(UTC) - pr_date).days <= days:
                                            has_recent_pr = True
                                            break
                                        has_valid_dates = True
                                except (ValueError, TypeError):
                                    continue
                            # Include if has recent PR or no valid dates
                            if has_recent_pr or not has_valid_dates:
                                filtered_metrics.append(metric)
                        elif metric.metric_type == 'commits':
                            # Check commit dates
                            commit_dates = value.get('commit_dates', [])
                            if not commit_dates:  # Include if no dates
                                filtered_metrics.append(metric)
                            else:
                                has_valid_dates = False
                                has_recent_commit = False
                                # Check if any commit is within the time window
                                for date_str in commit_dates:
                                    try:
                                        commit_date = datetime.fromisoformat(date_str.replace('Z', '+00:00')).replace(tzinfo=UTC)
                                        if (datetime.now(UTC) - commit_date).days <= days:
                                            has_recent_commit = True
                                            break
                                        has_valid_dates = True
                                    except (ValueError, TypeError):
                                        continue
                                # Include if has recent commit or no valid dates
                                if has_recent_commit or not has_valid_dates:
                                    filtered_metrics.append(metric)
                        elif metric.metric_type == 'code_statistics':
                            # Check repo update date
                            updated_at = value.get('updated_at')
                            if not updated_at:  # Include if no date
                                filtered_metrics.append(metric)
                            else:
                                try:
                                    update_date = datetime.fromisoformat(updated_at.replace('Z', '+00:00')).replace(tzinfo=UTC)
                                    if (datetime.now(UTC) - update_date).days <= days:
                                        filtered_metrics.append(metric)
                                except (ValueError, TypeError):
                                    # Include if date is invalid
                                    filtered_metrics.append(metric)
                        else:
                            # Include other GitHub metrics by default
                            filtered_metrics.append(metric)
                    except Exception as e:
                        print(f"❌ Error processing metric {metric.id}: {e}")
                        # Include metrics that cause errors to be safe
                        filtered_metrics.append(metric)
                
                # Convert metrics to dict format
                return [
                    {
                        'id': m.id,
                        'team_id': m.team_id,
                        'source': m.source,
                        'metric_type': m.metric_type,
                        'metric_name': m.metric_name,
                        'value': json.loads(m.value) if isinstance(m.value, str) else m.value,
                        'metadata': json.loads(m.metadata) if m.metadata and isinstance(m.metadata, str) else m.metadata,
                        'timestamp': m.timestamp.isoformat() if m.timestamp else None
                    }
                    for m in filtered_metrics
                ]
            
            elif days:
                # For non-GitHub metrics, fall back to collection timestamp
                cutoff_date = datetime.now(UTC) - timedelta(days=days)
                query = query.filter(Metric.timestamp >= cutoff_date)
            
            # Execute query with sorting
            metrics = query.order_by(Metric.timestamp.desc()).all()
            
            # Convert to dictionary format
            return [
                {
                    'id': m.id,
                    'team_id': m.team_id,
                    'source': m.source,
                    'metric_type': m.metric_type,
                    'metric_name': m.metric_name,
                    'value': json.loads(m.value) if isinstance(m.value, str) else m.value,
                    'metadata': json.loads(m.metadata) if m.metadata and isinstance(m.metadata, str) else m.metadata,
                    'timestamp': m.timestamp.isoformat() if m.timestamp else None
                }
                for m in metrics
            ]
            
        except Exception as e:
            print(f"❌ Error retrieving metrics from PostgreSQL: {e}")
            return []
    
    def get_latest_metrics_by_type(self, team_id, source, metric_types):
        """Get the latest metric for each specified type using PostgreSQL window functions"""
        try:
            # Use DISTINCT ON for efficient latest-per-group query
            subquery = db.session.query(Metric).filter(
                and_(
                    Metric.team_id == team_id,
                    Metric.source == source,
                    Metric.metric_type.in_(metric_types)
                )
            ).order_by(
                Metric.metric_type,
                Metric.timestamp.desc()
            ).distinct(Metric.metric_type).all()
            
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
            
            query = Metric.query.filter(Metric.timestamp < cutoff_date)
            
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
                FROM metrics 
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
            metric = Metric.query.get(metric_id)
            if metric:
                metric.metadata = json.dumps(metadata)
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
                query = Metric.query.filter(
                    and_(
                        Metric.team_id == team_id,
                        Metric.value[json_path].astext == str(value)
                    )
                )
            elif operator == '>':
                # Cast to numeric for comparison
                query = Metric.query.filter(
                    and_(
                        Metric.team_id == team_id,
                        func.cast(Metric.value[json_path].astext, db.Numeric) > value
                    )
                )
            elif operator == 'contains':
                # Use ? operator for key existence
                query = Metric.query.filter(
                    and_(
                        Metric.team_id == team_id,
                        Metric.value.has_key(json_path)
                    )
                )
            
            metrics = query.order_by(Metric.timestamp.desc()).all()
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
                trunc_func = func.date_trunc('hour', Metric.timestamp)
            elif interval == 'day':
                trunc_func = func.date_trunc('day', Metric.timestamp)
            elif interval == 'week':
                trunc_func = func.date_trunc('week', Metric.timestamp)
            else:
                trunc_func = func.date_trunc('hour', Metric.timestamp)
            
            query = db.session.query(
                trunc_func.label('time_bucket'),
                func.count(Metric.id).label('count'),
                func.array_agg(Metric.value).label('values')
            ).filter(
                and_(
                    Metric.team_id == team_id,
                    Metric.source == source,
                    Metric.metric_type == metric_type,
                    Metric.timestamp >= cutoff_date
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


# Global service instance
postgresql_metrics_service = PostgreSQLMetricsService() 