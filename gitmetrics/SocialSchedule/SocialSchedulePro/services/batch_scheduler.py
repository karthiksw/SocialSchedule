import os
import uuid
import time
import traceback
from datetime import datetime, timedelta, UTC
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
from typing import Dict, List, Optional
import json
from sqlalchemy import and_, or_

from database_new import db
from models_new import Team, Configuration, BatchJobConfig, BatchJobAudit, Metric


class BatchScheduler:
    def __init__(self, app=None):
        self.app = app
        self.scheduler = None
        self.is_running = False
        
    def init_app(self, app):
        """Initialize the scheduler with Flask app context"""
        self.app = app
        self.scheduler = BackgroundScheduler()
        
        # Add event listeners
        self.scheduler.add_listener(self._job_executed, EVENT_JOB_EXECUTED)
        self.scheduler.add_listener(self._job_error, EVENT_JOB_ERROR)
        
    def start(self):
        """Start the background scheduler"""
        if not self.scheduler or self.is_running:
            return
            
        try:
            with self.app.app_context():
                # Initialize default configuration
                self._init_default_config()
                
                # Schedule the main metrics fetch job
                self._schedule_metrics_job()
                
                # Schedule cleanup job
                self._schedule_cleanup_job()
                
                self.scheduler.start()
                self.is_running = True
                print("🚀 Background batch scheduler started successfully")
                
        except Exception as e:
            print(f"❌ Failed to start batch scheduler: {e}")
            
    def stop(self):
        """Stop the background scheduler"""
        if self.scheduler and self.is_running:
            self.scheduler.shutdown()
            self.is_running = False
            print("🛑 Background batch scheduler stopped")
            
    def _init_default_config(self):
        """Initialize default batch job configuration"""
        default_configs = [
            {
                'key': 'metrics_fetch_interval_hours',
                'value': '24',
                'description': 'Interval in hours for fetching metrics from all tools'
            },
            {
                'key': 'metrics_fetch_enabled',
                'value': 'true',
                'description': 'Enable/disable automatic metrics fetching'
            },
            {
                'key': 'cleanup_interval_hours',
                'value': '168',  # 7 days
                'description': 'Interval in hours for cleaning up old audit records'
            },
            {
                'key': 'incremental_fetch_hours',
                'value': '25',  # Slightly more than 24 to ensure overlap
                'description': 'How many hours of data to fetch in incremental mode'
            },
            {
                'key': 'max_audit_retention_days',
                'value': '30',
                'description': 'Maximum days to retain batch job audit records'
            }
        ]
        
        for config in default_configs:
            existing = BatchJobConfig.query.filter_by(key=config['key']).first()
            if not existing:
                batch_config = BatchJobConfig(
                    key=config['key'],
                    value=config['value'],
                    description=config['description']
                )
                db.session.add(batch_config)
        
        db.session.commit()
        print("✅ Default batch job configuration initialized")
        
    def _schedule_metrics_job(self):
        """Schedule the main metrics fetching job"""
        # Get interval from configuration
        interval_config = BatchJobConfig.query.filter_by(key='metrics_fetch_interval_hours').first()
        interval_hours = int(interval_config.value) if interval_config else 24
        
        enabled_config = BatchJobConfig.query.filter_by(key='metrics_fetch_enabled').first()
        enabled = enabled_config.value.lower() == 'true' if enabled_config else True
        
        if not enabled:
            print("⚠️ Metrics fetching is disabled in configuration")
            return
            
        # Schedule FULL HISTORICAL SYNC job - runs weekly for comprehensive data collection
        self.scheduler.add_job(
            func=self._run_full_historical_sync_job,
            trigger=CronTrigger(day_of_week='sun', hour=2, minute=0),  # Every Sunday at 2 AM
            id='full_historical_sync_job',
            name='Full Historical Sync - All Data from All Tools',
            replace_existing=True,
            max_instances=1
        )
        
        # Schedule INCREMENTAL sync job - runs daily for recent updates
        self.scheduler.add_job(
            func=self._run_incremental_sync_job,
            trigger=IntervalTrigger(hours=interval_hours),
            id='incremental_sync_job',
            name='Incremental Sync - Recent Data Updates',
            replace_existing=True,
            max_instances=1
        )
        
        print(f"📅 Full historical sync job scheduled weekly (Sundays at 2 AM)")
        print(f"📅 Incremental sync job scheduled every {interval_hours} hours")
        
    def _run_full_historical_sync_job(self):
        """Full historical sync job - collects ALL data from ALL tools for ALL teams"""
        from services.centralized_data_service import centralized_data_service
        
        job_id = str(uuid.uuid4())
        start_time = datetime.utcnow()
        
        print(f"🔄 Starting FULL HISTORICAL SYNC job {job_id} at {start_time}")
        print("📊 This will collect ALL historical data from GitHub, Jira, and SonarCube")
        
        with self.app.app_context():
            # Create main job audit record
            main_audit = BatchJobAudit(
                job_type='full_historical_sync',
                start_time=start_time,
                status='running'
            )
            db.session.add(main_audit)
            db.session.commit()
            
            try:
                # Use centralized data service for FULL HISTORICAL data collection
                collection_results = centralized_data_service.collect_all_team_data(full_historical_sync=True)
                
                # Update main audit record with results
                end_time = datetime.utcnow()
                duration = int((end_time - start_time).total_seconds())
                
                main_audit.end_time = end_time
                main_audit.status = 'completed' if collection_results.get('teams_successful', 0) > 0 else 'failed'
                main_audit.records_processed = collection_results.get('teams_processed', 0)
                main_audit.job_metadata = {
                    'job_id': job_id,
                    'collection_mode': 'full_historical',
                    'teams_successful': collection_results.get('teams_successful', 0),
                    'total_metrics_collected': collection_results.get('total_metrics_collected', 0),
                    'tool_summary': collection_results.get('summary_by_tool', {}),
                    'errors': collection_results.get('errors', [])[:10]  # Limit error list size
                }
                
                db.session.commit()
                
                print(f"✅ FULL HISTORICAL SYNC job {job_id} completed")
                print(f"📈 Results: {collection_results.get('teams_successful', 0)}/{collection_results.get('teams_processed', 0)} teams")
                print(f"📊 Total metrics: {collection_results.get('total_metrics_collected', 0)}")
                
            except Exception as e:
                # Update audit record with error
                main_audit.end_time = datetime.utcnow()
                main_audit.status = 'failed'
                main_audit.error_message = str(e)[:1000]  # Limit error size
                main_audit.job_metadata = {
                    'job_id': job_id, 
                    'collection_mode': 'full_historical',
                    'critical_error': str(e)
                }
                
                db.session.commit()
                
                print(f"💥 Critical error in FULL HISTORICAL SYNC job {job_id}: {e}")
                traceback.print_exc()
    
    def _run_incremental_sync_job(self):
        """Incremental sync job - collects recent data updates"""
        from services.centralized_data_service import centralized_data_service
        
        job_id = str(uuid.uuid4())
        start_time = datetime.utcnow()
        
        print(f"🔄 Starting INCREMENTAL SYNC job {job_id} at {start_time}")
        print("📊 This will collect recent data updates from all tools")
        
        with self.app.app_context():
            # Create main job audit record
            main_audit = BatchJobAudit(
                job_type='incremental_sync',
                start_time=start_time,
                status='running'
            )
            db.session.add(main_audit)
            db.session.commit()
            
            try:
                # Use centralized data service for INCREMENTAL data collection
                collection_results = centralized_data_service.collect_all_team_data(full_historical_sync=False)
                
                # Update main audit record with results
                end_time = datetime.utcnow()
                duration = int((end_time - start_time).total_seconds())
                
                main_audit.end_time = end_time
                main_audit.status = 'completed' if collection_results.get('teams_successful', 0) > 0 else 'failed'
                main_audit.records_processed = collection_results.get('teams_processed', 0)
                main_audit.job_metadata = {
                    'job_id': job_id,
                    'collection_mode': 'incremental',
                    'teams_successful': collection_results.get('teams_successful', 0),
                    'total_metrics_collected': collection_results.get('total_metrics_collected', 0),
                    'tool_summary': collection_results.get('summary_by_tool', {}),
                    'errors': collection_results.get('errors', [])[:10]  # Limit error list size
                }
                
                db.session.commit()
                
                print(f"✅ INCREMENTAL SYNC job {job_id} completed")
                print(f"📈 Results: {collection_results.get('teams_successful', 0)}/{collection_results.get('teams_processed', 0)} teams")
                print(f"📊 Total metrics: {collection_results.get('total_metrics_collected', 0)}")
                
            except Exception as e:
                # Update audit record with error
                main_audit.end_time = datetime.utcnow()
                main_audit.status = 'failed'
                main_audit.error_message = str(e)[:1000]  # Limit error size
                main_audit.job_metadata = {
                    'job_id': job_id,
                    'collection_mode': 'incremental',
                    'critical_error': str(e)
                }
                
                db.session.commit()
                
                print(f"💥 Critical error in INCREMENTAL SYNC job {job_id}: {e}")
                traceback.print_exc()
    
    def _run_metrics_fetch_job(self):
        """Legacy method - redirects to incremental sync for backward compatibility"""
        print("⚠️ Legacy _run_metrics_fetch_job called - redirecting to incremental sync")
        self._run_incremental_sync_job()
    
    def _schedule_cleanup_job(self):
        """Schedule the cleanup job for old audit records"""
        cleanup_config = BatchJobConfig.query.filter_by(key='cleanup_interval_hours').first()
        interval_hours = int(cleanup_config.value) if cleanup_config else 168  # 7 days
        
        # Schedule cleanup job - runs less frequently
        self.scheduler.add_job(
            func=self._run_cleanup_job,
            trigger=IntervalTrigger(hours=interval_hours),
            id='cleanup_job',
            name='Cleanup Old Audit Records',
            replace_existing=True,
            max_instances=1
        )
        
        print(f"🧹 Cleanup job scheduled every {interval_hours} hours")
        
    def _run_cleanup_job(self):
        """Clean up old audit records and PostgreSQL data"""
        job_id = str(uuid.uuid4())
        start_time = datetime.utcnow()
        
        print(f"🧹 Starting cleanup job {job_id} at {start_time}")
        
        with self.app.app_context():
            # Create cleanup audit record
            cleanup_audit = BatchJobAudit(
                job_id=job_id,
                job_type='data_cleanup',
                status='started',
                start_time=start_time
            )
            db.session.add(cleanup_audit)
            db.session.commit()
            
            try:
                # Get retention settings
                retention_config = BatchJobConfig.query.filter_by(key='max_audit_retention_days').first()
                retention_days = int(retention_config.value) if retention_config else 30
                
                cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
                
                # Clean up old batch job audit records
                deleted_count = BatchJobAudit.query.filter(
                    BatchJobAudit.start_time < cutoff_date
                ).delete(synchronize_session=False)
                
                # Clean up old metrics from enhanced table
                metrics_deleted = Metric.query.filter(
                    Metric.timestamp < cutoff_date
                ).delete(synchronize_session=False)
                
                db.session.commit()
                
                # Update cleanup audit record
                cleanup_audit.end_time = datetime.utcnow()
                cleanup_audit.duration_seconds = int((cleanup_audit.end_time - start_time).total_seconds())
                cleanup_audit.status = 'completed'
                cleanup_audit.records_processed = deleted_count + metrics_deleted
                cleanup_audit.job_metadata = {
                    'audit_records_deleted': deleted_count,
                    'metrics_deleted': metrics_deleted,
                    'retention_days': retention_days
                }
                
                db.session.commit()
                
                print(f"✅ Cleanup completed: {deleted_count} audit records + {metrics_deleted} metrics deleted")
                
            except Exception as e:
                # Update audit record with error
                cleanup_audit.end_time = datetime.utcnow()
                cleanup_audit.duration_seconds = int((cleanup_audit.end_time - start_time).total_seconds())
                cleanup_audit.status = 'failed'
                cleanup_audit.error_message = str(e)
                db.session.commit()
                
                print(f"❌ Cleanup job {job_id} failed: {e}")
    
    def _job_executed(self, event):
        """Handle job execution events"""
        pass
    
    def _job_error(self, event):
        """Handle job error events"""
        print(f"❌ Scheduled job error: {event.exception}")
    
    def get_job_status(self):
        """Get current scheduler and job status"""
        try:
            if not self.scheduler or not self.is_running:
                return {
                    'scheduler_running': False,
                    'jobs': []
                }
            
            jobs = []
            for job in self.scheduler.get_jobs():
                jobs.append({
                    'id': job.id,
                    'name': job.name,
                    'next_run': job.next_run_time.isoformat() if job.next_run_time else None,
                    'trigger': str(job.trigger)
                })
            
            return {
                'scheduler_running': True,
                'jobs': jobs
            }
            
        except Exception as e:
            print(f"❌ Error getting job status: {e}")
            return {
                'scheduler_running': False,
                'jobs': [],
                'error': str(e)
            }
    
    def trigger_manual_job(self, job_type='metrics_fetch'):
        """Trigger a manual job execution"""
        try:
            if job_type == 'metrics_fetch':
                self.scheduler.add_job(
                    func=self._run_metrics_fetch_job,
                    trigger='date',
                    run_date=datetime.utcnow(),
                    id=f'manual_metrics_fetch_{int(time.time())}',
                    replace_existing=True
                )
                return True
            elif job_type == 'cleanup':
                self.scheduler.add_job(
                    func=self._run_cleanup_job,
                    trigger='date',
                    run_date=datetime.utcnow(),
                    id=f'manual_cleanup_{int(time.time())}',
                    replace_existing=True
                )
                return True
            else:
                print(f"❌ Unknown job type: {job_type}")
                return False
                
        except Exception as e:
            print(f"❌ Error triggering manual job: {e}")
            return False

    def cleanup_old_metrics(self, days: int = 30) -> int:
        """Clean up metrics older than specified days"""
        try:
            cutoff_date = datetime.now(UTC) - timedelta(days=days)
            
            # Delete old metrics
            metrics_deleted = Metric.query.filter(
                Metric.timestamp < cutoff_date
            ).delete()
            
            db.session.commit()
            return metrics_deleted
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error cleaning up old metrics: {e}")
            return 0
    
    def cleanup_old_audit_records(self, days: int = 30) -> int:
        """Clean up audit records older than specified days"""
        try:
            cutoff_date = datetime.now(UTC) - timedelta(days=days)
            
            # Delete old audit records
            audits_deleted = BatchJobAudit.query.filter(
                BatchJobAudit.start_time < cutoff_date
            ).delete()
            
            db.session.commit()
            return audits_deleted
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error cleaning up old audit records: {e}")
            return 0
    
    def get_job_status(self, job_id: str) -> Optional[Dict]:
        """Get status of a batch job"""
        try:
            audit = BatchJobAudit.query.filter_by(job_id=job_id).first()
            if audit:
                return {
                    'job_id': audit.job_id,
                    'job_type': audit.job_type,
                    'status': audit.status,
                    'start_time': audit.start_time.isoformat() if audit.start_time else None,
                    'end_time': audit.end_time.isoformat() if audit.end_time else None,
                    'metadata': audit.job_metadata
                }
            return None
            
        except Exception as e:
            print(f"❌ Error getting job status: {e}")
            return None
    
    def get_recent_jobs(self, limit: int = 50) -> List[Dict]:
        """Get recent batch jobs"""
        try:
            jobs = BatchJobAudit.query.order_by(
                BatchJobAudit.start_time.desc()
            ).limit(limit).all()
            
            return [
                {
                    'job_id': job.job_id,
                    'job_type': job.job_type,
                    'status': job.status,
                    'start_time': job.start_time.isoformat() if job.start_time else None,
                    'end_time': job.end_time.isoformat() if job.end_time else None,
                    'metadata': job.job_metadata
                }
                for job in jobs
            ]
            
        except Exception as e:
            print(f"❌ Error getting recent jobs: {e}")
            return []
    
    def get_job_config(self, job_type: str) -> Optional[Dict]:
        """Get configuration for a job type"""
        try:
            config = BatchJobConfig.query.filter_by(job_type=job_type).first()
            if config:
                return {
                    'job_type': config.job_type,
                    'schedule': config.schedule,
                    'enabled': config.enabled,
                    'parameters': config.parameters
                }
            return None
            
        except Exception as e:
            print(f"❌ Error getting job config: {e}")
            return None
    
    def update_job_config(self, job_type: str, config: Dict) -> bool:
        """Update configuration for a job type"""
        try:
            job_config = BatchJobConfig.query.filter_by(job_type=job_type).first()
            if not job_config:
                job_config = BatchJobConfig(job_type=job_type)
            
            job_config.schedule = config.get('schedule', '')
            job_config.enabled = config.get('enabled', True)
            job_config.parameters = config.get('parameters', {})
            
            db.session.add(job_config)
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error updating job config: {e}")
            return False
    
    def store_job_start(self, job_id: str, job_type: str, metadata: Dict = None) -> bool:
        """Record job start in audit log"""
        try:
            audit = BatchJobAudit(
                job_id=job_id,
                job_type=job_type,
                status='started',
                start_time=datetime.now(UTC),
                job_metadata=metadata or {}
            )
            
            db.session.add(audit)
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error storing job start: {e}")
            return False
    
    def store_job_end(self, job_id: str, status: str = 'completed', metadata: Dict = None) -> bool:
        """Record job completion in audit log"""
        try:
            audit = BatchJobAudit.query.filter_by(job_id=job_id).first()
            if audit:
                audit.status = status
                audit.end_time = datetime.now(UTC)
                if metadata:
                    audit.job_metadata.update(metadata)
                
                db.session.commit()
                return True
            return False
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error storing job end: {e}")
            return False

# Global scheduler instance
batch_scheduler = BatchScheduler() 