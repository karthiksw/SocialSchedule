#!/usr/bin/env python3
"""
Database cleanup script - removes all data for fresh start
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app, db
from models_new import (
    Team, TeamMember, Configuration, Repository, 
    Metric, MetricEnhanced, DataRefresh, 
    BatchJobAudit, BatchJobConfig
)

def clear_all_data():
    """Clear all data from the database in correct order (respecting foreign keys)"""
    app = create_app()
    
    with app.app_context():
        try:
            print("🗑️  CLEARING ALL DATABASE DATA")
            print("="*50)
            
            # Delete in order of dependencies (child tables first)
            
            # 1. Clear metrics and related data
            print("📊 Deleting metrics data...")
            metric_count = Metric.query.count()
            enhanced_metric_count = MetricEnhanced.query.count()
            Metric.query.delete()
            MetricEnhanced.query.delete()
            print(f"   ✅ Deleted {metric_count} legacy metrics")
            print(f"   ✅ Deleted {enhanced_metric_count} enhanced metrics")
            
            # 2. Clear audit records
            print("📋 Deleting audit records...")
            audit_count = BatchJobAudit.query.count()
            BatchJobAudit.query.delete()
            print(f"   ✅ Deleted {audit_count} batch job audit records")
            
            # 3. Clear batch job config
            print("⚙️  Deleting batch job configurations...")
            config_count = BatchJobConfig.query.count()
            BatchJobConfig.query.delete()
            print(f"   ✅ Deleted {config_count} batch job configurations")
            
            # 4. Clear data refresh records
            print("🔄 Deleting data refresh records...")
            refresh_count = DataRefresh.query.count()
            DataRefresh.query.delete()
            print(f"   ✅ Deleted {refresh_count} data refresh records")
            
            # 5. Clear repositories
            print("📁 Deleting repositories...")
            repo_count = Repository.query.count()
            Repository.query.delete()
            print(f"   ✅ Deleted {repo_count} repositories")
            
            # 6. Clear configurations
            print("🔧 Deleting configurations...")
            config_count = Configuration.query.count()
            Configuration.query.delete()
            print(f"   ✅ Deleted {config_count} tool configurations")
            
            # 7. Clear team members
            print("👥 Deleting team members...")
            member_count = TeamMember.query.count()
            TeamMember.query.delete()
            print(f"   ✅ Deleted {member_count} team members")
            
            # 8. Clear teams (parent table, delete last)
            print("🏢 Deleting teams...")
            team_count = Team.query.count()
            Team.query.delete()
            print(f"   ✅ Deleted {team_count} teams")
            
            # Commit all changes
            db.session.commit()
            
            print("\n🎉 DATABASE CLEARED SUCCESSFULLY!")
            print("="*50)
            print("✅ All data has been removed from the database")
            print("✅ You can now create fresh teams and configurations")
            print("✅ The application will start with a clean slate")
            
            # Verify the cleanup
            print("\n📊 VERIFICATION - Final counts:")
            print(f"   Teams: {Team.query.count()}")
            print(f"   Team Members: {TeamMember.query.count()}")
            print(f"   Configurations: {Configuration.query.count()}")
            print(f"   Repositories: {Repository.query.count()}")
            print(f"   Legacy Metrics: {Metric.query.count()}")
            print(f"   Enhanced Metrics: {MetricEnhanced.query.count()}")
            print(f"   Data Refreshes: {DataRefresh.query.count()}")
            print(f"   Batch Audits: {BatchJobAudit.query.count()}")
            print(f"   Batch Configs: {BatchJobConfig.query.count()}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error clearing database: {e}")
            db.session.rollback()
            return False

def confirm_deletion():
    """Ask for user confirmation before deleting data"""
    print("⚠️  WARNING: This will delete ALL data from the database!")
    print("📊 This includes:")
    print("   - All teams and team members")
    print("   - All tool configurations") 
    print("   - All metrics data (legacy and enhanced)")
    print("   - All repositories")
    print("   - All batch job records")
    print("   - All data refresh records")
    print("\n🚨 This action CANNOT be undone!")
    
    while True:
        response = input("\nAre you sure you want to proceed? Type 'YES' to confirm: ").strip()
        if response == 'YES':
            return True
        elif response.upper() in ['NO', 'N', 'EXIT', 'QUIT']:
            return False
        else:
            print("Please type 'YES' to confirm or 'NO' to cancel.")

def main():
    """Main function"""
    print("🗑️  DATABASE CLEANUP UTILITY")
    print("="*40)
    
    if confirm_deletion():
        success = clear_all_data()
        if success:
            print("\n✅ Database cleanup completed successfully!")
            print("🚀 You can now restart the application and create fresh data.")
        else:
            print("\n❌ Database cleanup failed. Check the error messages above.")
            sys.exit(1)
    else:
        print("\n❌ Database cleanup cancelled by user.")
        sys.exit(0)

if __name__ == "__main__":
    main() 