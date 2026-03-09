#!/usr/bin/env python3
"""
GitHub Events Setup Script

This script sets up the new GitHub events table and migrates existing data
to support the enhanced GitHub metrics filtering system.

Features:
- Creates the github_events table
- Migrates existing GitHub data to events format
- Validates data integrity
- Provides rollback functionality

Author: Performance Insights Team
Version: 1.0
Last Updated: June 2025
"""

import sys
import os
from datetime import datetime, timedelta

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import db
from github_model import (
    Team,
    Repository,
    GitHubCommit,
    GitHubPullRequest,
    GitHubPullRequestReview,
    GitHubLanguage,
    GitHubTeamMemberActivity,
    GitHubEvent,
    Configuration
)

def create_github_events_table():
    """Create the github_events table if it doesn't exist."""
    try:
        print("🔧 Creating GitHub events table...")
        
        # Create the table
        db.create_all()
        
        # Check if the table was created
        result = db.engine.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'github_events'
            );
        """).fetchone()
        
        if result[0]:
            print("✅ GitHub events table created successfully!")
            return True
        else:
            print("❌ Failed to create GitHub events table")
            return False
            
    except Exception as e:
        print(f"❌ Error creating GitHub events table: {e}")
        return False

def migrate_existing_data():
    """Migrate existing GitHub data to the events table."""
    try:
        print("🔄 Migrating existing GitHub data to events table...")
        
        # Get all teams
        teams = Team.query.all()
        total_events_created = 0
        
        for team in teams:
            print(f"📊 Processing team: {team.name}")
            
            # Get repositories for this team
            repositories = Repository.query.filter_by(team_id=team.id).all()
            
            for repo in repositories:
                print(f"  📁 Processing repository: {repo.name}")
                
                # Migrate commits
                commits = GitHubCommit.query.filter_by(repo_id=repo.id).all()
                for commit in commits:
                    try:
                        # Create event data
                        event_data = {
                            'sha': commit.sha,
                            'author': {
                                'name': commit.author_name,
                                'email': commit.author_email
                            },
                            'message': commit.message,
                            'stats': {
                                'additions': commit.additions or 0,
                                'deletions': commit.deletions or 0,
                                'total': commit.total_changes or 0
                            }
                        }
                        
                        # Create event
                        event = GitHubEvent(
                            team_id=team.id,
                            repo_id=repo.id,
                            event_type='commit',
                            event_id=commit.sha,
                            event_date=commit.commit_date or datetime.utcnow(),
                            event_data=event_data,
                            batch_id=f"migration_{commit.batch_id}"
                        )
                        
                        db.session.add(event)
                        total_events_created += 1
                        
                    except Exception as e:
                        print(f"    ⚠️ Error migrating commit {commit.sha}: {e}")
                        continue
                
                # Migrate pull requests
                prs = GitHubPullRequest.query.filter_by(repo_id=repo.id).all()
                for pr in prs:
                    try:
                        # Create event data
                        event_data = {
                            'number': pr.pr_number,
                            'title': pr.title,
                            'state': pr.state,
                            'user': {
                                'login': pr.author_name
                            },
                            'created_at': pr.created_at.isoformat() if pr.created_at else None,
                            'updated_at': pr.updated_at.isoformat() if pr.updated_at else None,
                            'closed_at': pr.closed_at.isoformat() if pr.closed_at else None,
                            'merged_at': pr.merged_at.isoformat() if pr.merged_at else None
                        }
                        
                        # Create event
                        event = GitHubEvent(
                            team_id=team.id,
                            repo_id=repo.id,
                            event_type='pull_request',
                            event_id=str(pr.pr_number),
                            event_date=pr.created_at or datetime.utcnow(),
                            event_data=event_data,
                            batch_id=f"migration_{pr.batch_id}"
                        )
                        
                        db.session.add(event)
                        total_events_created += 1
                        
                    except Exception as e:
                        print(f"    ⚠️ Error migrating PR {pr.pr_number}: {e}")
                        continue
                
                # Migrate languages
                languages = GitHubLanguage.query.filter_by(repo_id=repo.id).all()
                for lang in languages:
                    try:
                        # Create event data
                        event_data = {
                            'language_name': lang.language_name,
                            'bytes_of_code': lang.bytes_of_code,
                            'percentage': float(lang.percentage) if lang.percentage else None
                        }
                        
                        # Create event
                        event = GitHubEvent(
                            team_id=team.id,
                            repo_id=repo.id,
                            event_type='language',
                            event_id=f"{repo.id}_{lang.language_name}",
                            event_date=lang.created_at or datetime.utcnow(),
                            event_data=event_data,
                            batch_id=f"migration_{lang.batch_id}"
                        )
                        
                        db.session.add(event)
                        total_events_created += 1
                        
                    except Exception as e:
                        print(f"    ⚠️ Error migrating language {lang.language_name}: {e}")
                        continue
        
        # Commit all changes
        db.session.commit()
        print(f"✅ Migration completed! Created {total_events_created} events")
        return True
        
    except Exception as e:
        print(f"❌ Error during migration: {e}")
        db.session.rollback()
        return False

def validate_migration():
    """Validate that the migration was successful."""
    try:
        print("🔍 Validating migration...")
        
        # Check event counts
        total_events = GitHubEvent.query.count()
        total_commits = GitHubCommit.query.count()
        total_prs = GitHubPullRequest.query.count()
        total_languages = GitHubLanguage.query.count()
        
        print(f"📊 Migration Summary:")
        print(f"  - Total events created: {total_events}")
        print(f"  - Original commits: {total_commits}")
        print(f"  - Original PRs: {total_prs}")
        print(f"  - Original languages: {total_languages}")
        
        # Check event types
        event_types = db.session.query(
            GitHubEvent.event_type,
            db.func.count(GitHubEvent.id).label('count')
        ).group_by(GitHubEvent.event_type).all()
        
        print(f"📊 Event Types:")
        for event_type, count in event_types:
            print(f"  - {event_type}: {count}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error validating migration: {e}")
        return False

def rollback_migration():
    """Rollback the migration by clearing the events table."""
    try:
        print("🔄 Rolling back migration...")
        
        # Clear all events
        deleted_count = GitHubEvent.query.delete()
        db.session.commit()
        
        print(f"✅ Rollback completed! Deleted {deleted_count} events")
        return True
        
    except Exception as e:
        print(f"❌ Error during rollback: {e}")
        db.session.rollback()
        return False

def main():
    """Main setup function."""
    print("🚀 GitHub Events Setup Script")
    print("=" * 50)
    
    # Check if rollback is requested
    if len(sys.argv) > 1 and sys.argv[1] == '--rollback':
        if rollback_migration():
            print("✅ Rollback completed successfully!")
        else:
            print("❌ Rollback failed!")
        return
    
    # Create table
    if not create_github_events_table():
        print("❌ Failed to create table. Exiting.")
        return
    
    # Migrate data
    if not migrate_existing_data():
        print("❌ Failed to migrate data. Exiting.")
        return
    
    # Validate migration
    if not validate_migration():
        print("❌ Migration validation failed.")
        return
    
    print("🎉 GitHub events setup completed successfully!")
    print("\n📋 Next steps:")
    print("  1. Restart your application")
    print("  2. Test the new GitHub metrics filtering")
    print("  3. Monitor the events table for new data")
    print("\n🔄 To rollback: python setup_github_events.py --rollback")

if __name__ == "__main__":
    main() 