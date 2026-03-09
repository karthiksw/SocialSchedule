#!/usr/bin/env python3
"""
Batch Scheduler Status Check and Restart Script

This script checks the status of the batch scheduler and restarts it if needed.
Useful for troubleshooting scheduler issues.
"""

import sys
from database_new import create_app
from services.batch_scheduler import batch_scheduler

def check_and_restart_scheduler():
    """Check batch scheduler status and restart if needed"""
    print("🔍 Checking batch scheduler status...")
    
    app = create_app()
    
    with app.app_context():
        try:
            # Check current status
            status = batch_scheduler.get_job_status()
            
            print(f"📊 Scheduler Status:")
            print(f"   Running: {status['scheduler_running']}")
            print(f"   Jobs scheduled: {len(status.get('jobs', []))}")
            
            if status.get('error'):
                print(f"   Error: {status['error']}")
            
            if status.get('jobs'):
                print("   Scheduled jobs:")
                for job in status['jobs']:
                    print(f"     - {job['name']} (ID: {job['id']})")
                    print(f"       Next run: {job['next_run']}")
            
            # Restart if not running
            if not status['scheduler_running']:
                print("\n🔄 Scheduler not running. Attempting to restart...")
                
                # Initialize and start
                batch_scheduler.init_app(app)
                batch_scheduler.start()
                
                # Check status again
                new_status = batch_scheduler.get_job_status()
                if new_status['scheduler_running']:
                    print("✅ Batch scheduler restarted successfully!")
                    print(f"   Jobs scheduled: {len(new_status.get('jobs', []))}")
                else:
                    print("❌ Failed to restart batch scheduler")
                    return False
            else:
                print("✅ Batch scheduler is already running")
            
            return True
            
        except Exception as e:
            print(f"❌ Error checking scheduler: {e}")
            import traceback
            traceback.print_exc()
            return False

if __name__ == '__main__':
    print("🎯 Batch Scheduler Status Checker")
    print("=" * 50)
    
    success = check_and_restart_scheduler()
    
    if success:
        print("\n🚀 Scheduler check completed successfully")
        sys.exit(0)
    else:
        print("\n💥 Scheduler check failed")
        sys.exit(1) 