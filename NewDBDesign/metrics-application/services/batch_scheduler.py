import os
import uuid
import time
import traceback
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

from database_new import db
from models_new import Team, Configuration, BatchJobConfig, BatchJobAudit
from services.centralized_data_service import centralized_data_service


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
        """Start the scheduler"""
        try:
            print("🔄 Starting APScheduler...")
            if not self.scheduler.running:
                self.scheduler.start()
                print("✅ APScheduler started successfully")
                
                # Verify scheduler is running
                if self.scheduler.running:
                    print("✅ Scheduler is running")
                    print(f"📊 Current jobs: {len(self.scheduler.get_jobs())}")
                else:
                    print("❌ Scheduler failed to start")
            else:
                print("ℹ️ Scheduler is already running")
                
        except Exception as e:
            print(f"❌ Error starting scheduler: {e}")
            import traceback
            traceback.print_exc()
            raise
        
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
        """Run the metrics fetch job"""
        try:
            print("🚀 Starting metrics fetch job...")
            print("📊 Current job status:", self.get_job_status())
            
            # Get all teams
            teams = Team.query.all()
            print(f"👥 Found {len(teams)} teams to process")
            
            for team in teams:
                try:
                    print(f"\n🔄 Processing team: {team.name}")
                    print(f"📅 Last sync: {team.last_sync}")
                    
                    # Collect data for the team
                    print("🔄 Collecting team data...")
                    self.centralized_data_service.collect_all_team_data(
                        team_id=team.id,
                        full_historical_sync=False
                    )
                    print(f"✅ Completed processing for team: {team.name}")
                    
                except Exception as e:
                    print(f"❌ Error processing team {team.name}: {e}")
                    import traceback
                    traceback.print_exc()
                    continue
            
            print("\n✅ Metrics fetch job completed successfully")
            
        except Exception as e:
            print(f"❌ Error in metrics fetch job: {e}")
            import traceback
            traceback.print_exc()
    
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
                
                # Clean up old metrics from enhanced table
                from models_new import MetricEnhanced
                metrics_deleted = MetricEnhanced.query.filter(
                    MetricEnhanced.timestamp < cutoff_date
                ).delete(synchronize_session=False)
                
                db.session.commit()
                
                # Update cleanup audit record
                cleanup_audit.end_time = datetime.utcnow()
                cleanup_audit.status = 'completed'
                cleanup_audit.records_processed = deleted_count + metrics_deleted
                cleanup_audit.job_metadata = {
                    'job_id': job_id,
                    'audit_records_deleted': deleted_count,
                    'metrics_deleted': metrics_deleted,
                    'retention_days': retention_days
                }
                
                db.session.commit()
                
                print(f"✅ Cleanup completed: {deleted_count} audit records + {metrics_deleted} metrics deleted")
                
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
            print(f"🔄 Triggering manual job: {job_type}")
            print(f"📊 Current scheduler status: {self.get_job_status()}")
            
            if job_type == 'metrics_fetch':
                print("🔄 Adding metrics fetch job to scheduler...")
                self.scheduler.add_job(
                    func=self._run_metrics_fetch_job,
                    trigger='date',
                    run_date=datetime.utcnow(),
                    id=f'manual_metrics_fetch_{int(time.time())}',
                    replace_existing=True
                )
                print("✅ Metrics fetch job added successfully")
                return True
            elif job_type == 'cleanup':
                print("🔄 Adding cleanup job to scheduler...")
                self.scheduler.add_job(
                    func=self._run_cleanup_job,
                    trigger='date',
                    run_date=datetime.utcnow(),
                    id=f'manual_cleanup_{int(time.time())}',
                    replace_existing=True
                )
                print("✅ Cleanup job added successfully")
                return True
            else:
                print(f"❌ Unknown job type: {job_type}")
                return False
                
        except Exception as e:
            print(f"❌ Error triggering manual job: {e}")
            import traceback
            traceback.print_exc()
            return False

# Global scheduler instance
batch_scheduler = BatchScheduler() 