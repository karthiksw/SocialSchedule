from datetime import datetime, timedelta
from typing import Dict, Any
from models_new import BatchJobConfig
from services.github_batch_job_service import GitHubBatchJobService
from database_new import db

class BatchJobScheduler:
    def __init__(self):
        self.job_handlers = {
            'github': self._handle_github_job
        }
    
    def run_scheduled_jobs(self) -> Dict[str, Any]:
        """Run all scheduled jobs that are due"""
        results = {
            'success': [],
            'failed': []
        }
        
        # Get all active jobs that are due
        due_jobs = BatchJobConfig.query.filter(
            BatchJobConfig.is_active == True,
            BatchJobConfig.next_run <= datetime.utcnow()
        ).all()
        
        for job in due_jobs:
            try:
                # Run the appropriate job handler
                if job.tool_name in self.job_handlers:
                    result = self.job_handlers[job.tool_name](job)
                    if result['status'] == 'success':
                        results['success'].append({
                            'job_id': job.id,
                            'tool': job.tool_name,
                            'message': result['message']
                        })
                    else:
                        results['failed'].append({
                            'job_id': job.id,
                            'tool': job.tool_name,
                            'error': result['message']
                        })
                
                # Update job status
                job.last_run = datetime.utcnow()
                job.next_run = self._calculate_next_run(job)
                db.session.add(job)
                
            except Exception as e:
                results['failed'].append({
                    'job_id': job.id,
                    'tool': job.tool_name,
                    'error': str(e)
                })
        
        db.session.commit()
        return results
    
    def _handle_github_job(self, job: BatchJobConfig) -> Dict[str, Any]:
        """Handle GitHub metrics collection job"""
        service = GitHubBatchJobService(job.team_id)
        return service.collect_metrics()
    
    def _calculate_next_run(self, job: BatchJobConfig) -> datetime:
        """Calculate next run time based on schedule"""
        if not job.schedule:
            # Default to 24 hours if no schedule specified
            return datetime.utcnow() + timedelta(hours=24)
        
        # Parse cron expression and calculate next run
        # This is a simplified version - you might want to use a proper cron parser
        parts = job.schedule.split()
        if len(parts) != 5:
            return datetime.utcnow() + timedelta(hours=24)
        
        # For now, just add 24 hours
        return datetime.utcnow() + timedelta(hours=24)
    
    def trigger_job(self, job_id: int) -> Dict[str, Any]:
        """Manually trigger a specific job"""
        job = BatchJobConfig.query.get(job_id)
        if not job:
            return {'status': 'error', 'message': 'Job not found'}
        
        if not job.is_active:
            return {'status': 'error', 'message': 'Job is not active'}
        
        try:
            if job.tool_name in self.job_handlers:
                result = self.job_handlers[job.tool_name](job)
                
                # Update job status
                job.last_run = datetime.utcnow()
                job.next_run = self._calculate_next_run(job)
                db.session.add(job)
                db.session.commit()
                
                return result
            
            return {'status': 'error', 'message': f'No handler for tool: {job.tool_name}'}
            
        except Exception as e:
            db.session.rollback()
            return {'status': 'error', 'message': str(e)} 