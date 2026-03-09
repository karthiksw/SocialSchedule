import os
import sys

# Add the parent directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database_new import db, create_app
from models_new import Metric, MetricEnhanced

def cleanup_old_metrics():
    """Clean up old metrics data from metrics and metrics_enhanced tables"""
    app = create_app()
    
    with app.app_context():
        try:
            print("Cleaning up old metrics data...")
            
            # Delete all records from metrics_enhanced
            MetricEnhanced.query.delete()
            print("Cleared metrics_enhanced table")
            
            # Delete all records from metrics
            Metric.query.delete()
            print("Cleared metrics table")
            
            db.session.commit()
            print("Cleanup completed successfully!")
            
        except Exception as e:
            db.session.rollback()
            print(f"Cleanup failed: {str(e)}")
            raise

if __name__ == '__main__':
    cleanup_old_metrics() 