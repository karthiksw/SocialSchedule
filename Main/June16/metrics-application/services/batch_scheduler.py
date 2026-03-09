import os
import uuid
import time
import traceback
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
import logging

from database_new import db
from github_model import Team, Configuration, BatchJobConfig, BatchJobAudit
from services.centralized_data_service import centralized_data_service


class BatchScheduler:
    logger = logging.getLogger("BatchScheduler")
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
                self.logger.info("🚀 Background batch scheduler started successfully")
                
        except Exception as e:
            self.logger.error(f"❌ Failed to start batch scheduler: {e}")
            
    def stop(self):
        """Stop the background scheduler"""
        if self.scheduler and self.is_running:
            self.scheduler.shutdown()
            self.is_running = False
            self.logger.info("🛑 Background batch scheduler stopped")
            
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
        self.logger.info("✅ Default batch job configuration initialized")
        
    def _schedule_metrics_job(self):
        """Schedule the main metrics fetching job"""
        # Get interval from configuration
        interval_config = BatchJobConfig.query.filter_by(key='metrics_fetch_interval_hours').first()
        interval_minutes = int(float(interval_config.value) * 60) if interval_config else 3  # Default to 3 minutes for testing
        
        enabled_config = BatchJobConfig.query.filter_by(key='metrics_fetch_enabled').first()
        enabled = enabled_config.value.lower() == 'true' if enabled_config else True
        
        if not enabled:
            self.logger.warning("⚠️ Metrics fetching is disabled in configuration")
            return
            
        # Schedule FULL HISTORICAL SYNC job - runs weekly for comprehensive data collection
        self.scheduler.add_job(
            func=self._run_full_historical_sync_job,
            trigger='cron',
            day_of_week='sun',
            hour=2,
            minute=0,
            id='full_historical_sync',
            replace_existing=True,
            coalesce=True,
            misfire_grace_time=3600,  # Allow job to still run if missed by up to 1 hour
            max_instances=1
        )
        self.logger.info(f"📅 Scheduled FULL HISTORICAL SYNC job: Weekly on Sundays at 2 AM")
        
        # Schedule INCREMENTAL SYNC job - runs frequently to get recent updates
        self.scheduler.add_job(
            func=self._run_incremental_sync_job,
            trigger='interval',
            minutes=interval_minutes,
            id='incremental_sync',
            replace_existing=True,
            coalesce=True,
            misfire_grace_time=300,  # Allow job to still run if missed by up to 5 minutes
            max_instances=1
        )
        self.logger.info(f"🔄 Scheduled INCREMENTAL SYNC job: Every {interval_minutes} minutes")
        
        # Schedule cleanup job - runs daily to clean old data
        self.scheduler.add_job(
            func=self._run_cleanup_job,
            trigger='cron',
            hour=1,
            minute=0,
            id='cleanup',
            replace_existing=True,
            coalesce=True,
            misfire_grace_time=3600,  # Allow job to still run if missed by up to 1 hour
            max_instances=1
        )
        self.logger.info("🧹 Scheduled CLEANUP job: Daily at 1 AM")
        
    def _run_full_historical_sync_job(self):
        """Full historical sync job - collects ALL data from ALL tools for ALL teams"""
        job_id = str(uuid.uuid4())
        start_time = datetime.utcnow()
        
        self.logger.info(f"🔄 Starting FULL HISTORICAL SYNC job {job_id} at {start_time}")
        self.logger.info("📊 This will collect ALL historical data from GitHub, Jira, and SonarCube")
        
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
                
                self.logger.info(f"✅ FULL HISTORICAL SYNC job {job_id} completed")
                self.logger.info(f"📈 Results: {collection_results.get('teams_successful', 0)}/{collection_results.get('teams_processed', 0)} teams")
                self.logger.info(f"📊 Total metrics: {collection_results.get('total_metrics_collected', 0)}")
                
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
                
                self.logger.error(f"💥 Critical error in FULL HISTORICAL SYNC job {job_id}: {e}")
                traceback.print_exc()
    
    def _run_incremental_sync_job(self):
        """Incremental sync job - collects recent data from all tools for all teams"""
        job_id = str(uuid.uuid4())
        start_time = datetime.utcnow()
        
        self.logger.info(f"🔄 Starting INCREMENTAL SYNC job {job_id} at {start_time}")
        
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
                # Get incremental fetch hours from config
                fetch_hours_config = BatchJobConfig.query.filter_by(key='incremental_fetch_hours').first()
                fetch_hours = int(fetch_hours_config.value) if fetch_hours_config else 25
                
                # Use centralized data service for incremental data collection
                collection_results = centralized_data_service.collect_all_team_data(
                    full_historical_sync=False
                )
                
                # Update main audit record with results
                end_time = datetime.utcnow()
                duration = int((end_time - start_time).total_seconds())
                
                main_audit.end_time = end_time
                main_audit.status = 'completed' if collection_results.get('teams_successful', 0) > 0 else 'failed'
                main_audit.records_processed = collection_results.get('teams_processed', 0)
                main_audit.job_metadata = {
                    'job_id': job_id,
                    'collection_mode': 'incremental',
                    'hours_fetched': fetch_hours,
                    'teams_successful': collection_results.get('teams_successful', 0),
                    'total_metrics_collected': collection_results.get('total_metrics_collected', 0),
                    'tool_summary': collection_results.get('summary_by_tool', {}),
                    'errors': collection_results.get('errors', [])[:10]  # Limit error list size
                }
                
                db.session.commit()
                
                if main_audit.status == 'failed':
                    self.logger.warning(f"⚠️ INCREMENTAL SYNC job {job_id} completed with errors")
                    self.logger.warning(f"Errors: {collection_results.get('errors', [])[:3]}")  # Show first 3 errors
                else:
                    self.logger.info(f"✅ INCREMENTAL SYNC job {job_id} completed successfully")
                    self.logger.info(f"Processed {main_audit.records_processed} records")
                
            except Exception as e:
                self.logger.error(f"❌ INCREMENTAL SYNC job {job_id} failed: {str(e)}")
                main_audit.end_time = datetime.utcnow()
                main_audit.status = 'failed'
                main_audit.job_metadata = {
                    'job_id': job_id,
                    'error': str(e),
                    'traceback': traceback.format_exc()
                }
                db.session.commit()
                
                # Don't raise the exception - let the job fail gracefully
                # This prevents the scheduler from potentially disabling the job
    
    def _run_metrics_fetch_job(self):
        """Legacy method - redirects to incremental sync for backward compatibility"""
        self.logger.warning("⚠️ Legacy _run_metrics_fetch_job called - redirecting to incremental sync")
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
        
        self.logger.info(f"🧹 Cleanup job scheduled every {interval_hours} hours")
        
    def _run_cleanup_job(self):
        """Clean up old audit records and PostgreSQL data"""
        job_id = str(uuid.uuid4())
        start_time = datetime.utcnow()
        
        self.logger.info(f"🧹 Starting cleanup job {job_id} at {start_time}")
        
        with self.app.app_context():
            # Create cleanup audit record
            cleanup_audit = BatchJobAudit(
                job_type='data_cleanup',
                status='running',
                start_time=start_time,
                job_metadata={'job_id': job_id}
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
                
                db.session.commit()
                
                # Update cleanup audit record
                cleanup_audit.end_time = datetime.utcnow()
                cleanup_audit.status = 'completed'
                cleanup_audit.records_processed = deleted_count
                cleanup_audit.job_metadata = {
                    'job_id': job_id,
                    'audit_records_deleted': deleted_count,
                    'retention_days': retention_days
                }
                
                db.session.commit()
                
                self.logger.info(f"✅ Cleanup completed: {deleted_count} audit records + {metrics_deleted} metrics deleted")
                
            except Exception as e:
                # Update audit record with error
                cleanup_audit.end_time = datetime.utcnow()
                cleanup_audit.status = 'failed'
                cleanup_audit.error_message = str(e)[:1000]  # Limit error size
                cleanup_audit.job_metadata = {
                    'job_id': job_id,
                    'critical_error': str(e)
                }
                db.session.commit()
                
                self.logger.error(f"❌ Cleanup job {job_id} failed: {e}")
                traceback.print_exc()
    
    def _job_executed(self, event):
        """Handle job execution events"""
        pass
    
    def _job_error(self, event):
        """Handle job error events"""
        self.logger.error(f"❌ Scheduled job error: {event.exception}")
    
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
            self.logger.error(f"❌ Error getting job status: {e}")
            return {
                'scheduler_running': False,
                'jobs': [],
                'error': str(e)
            }
    
    def trigger_manual_job(self, job_type='metrics_fetch'):
        """Trigger a manual job execution"""
        try:
            self.logger.info(f"🎯 Triggering manual {job_type} job...")
            
            if not self.scheduler or not self.is_running:
                self.logger.error("❌ Scheduler is not running!")
                return False
            
            # Reset rate limiter to clear any blocked state
            from services.rate_limiter import rate_limiter
            rate_limiter.reset()
            
            # Ensure we're in an application context
            if not self.app:
                self.logger.error("❌ No Flask application context available!")
                return False
            
            # Import here to avoid circular imports
            from services.centralized_data_service import centralized_data_service
            
            # Ensure centralized data service has app context
            if not centralized_data_service.app:
                centralized_data_service.init_app(self.app)
            
            with self.app.app_context():
                if job_type == 'metrics_fetch':
                    self._run_incremental_sync_job()
                    return True
                elif job_type == 'full_historical':
                    self._run_full_historical_sync_job()
                    return True
                elif job_type == 'cleanup':
                    self._run_cleanup_job()
                    return True
                else:
                    self.logger.error(f"❌ Unknown job type: {job_type}")
                    return False
                
        except Exception as e:
            self.logger.error(f"❌ Error triggering manual job: {e}")
            traceback.print_exc()
            return False

# Global scheduler instance
batch_scheduler = BatchScheduler() 