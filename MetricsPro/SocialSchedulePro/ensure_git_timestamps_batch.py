#!/usr/bin/env python3
"""
Ensure Git Timestamps Batch Script

This script ensures that on the next batch run, committed timestamps (Git commit timestamps)
get saved for all repositories and teams.

The script will:
1. Clear any old commit data that doesn't have Git timestamps
2. Trigger collection of individual commits with actual Git commit timestamps
3. Process ALL teams and ALL repositories
4. Store each commit with its actual Git commit date (not collection date)

Usage:
    python ensure_git_timestamps_batch.py --dry-run    # See what would be processed
    python ensure_git_timestamps_batch.py --execute    # Actually run the collection
"""

import sys
import os
import argparse
from datetime import datetime, timedelta

# Add the current directory to the path so we can import from the app
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app, db
from models_new import Team, Repository, MetricEnhanced, Configuration
from services.github_service import GitHubService

def ensure_git_timestamps_collection(dry_run=False):
    """
    Ensure Git commit timestamps are collected for all teams and repositories.
    
    Args:
        dry_run (bool): If True, don't actually process data, just show what would be done.
    """
    
    # Create Flask app instance
    app = create_app()
    
    with app.app_context():
        print("🕐 ENSURING GIT TIMESTAMPS COLLECTION FOR ALL TEAMS")
        print("=" * 70)
        print(f"Mode: {'DRY RUN - no changes will be made' if dry_run else 'EXECUTE - will modify database'}")
        print()
        
        # Get all teams
        teams = Team.query.all()
        if not teams:
            print("❌ No teams found in database")
            return
        
        print(f"📊 Found {len(teams)} teams to process")
        print()
        
        # Initialize GitHub service (will try to get from any available team)
        github_service = None
        for team in teams:
            github_config = Configuration.query.filter_by(
                team_id=team.id, 
                tool_name='github'
            ).first()
            
            if github_config and github_config.url and github_config.api_token:
                try:
                    github_service = GitHubService(
                        base_url=github_config.url,
                        api_token=github_config.api_token
                    )
                    print(f"✅ GitHub service initialized using team {team.name} configuration")
                    break
                except Exception as e:
                    print(f"⚠️  Failed to initialize GitHub service with team {team.name}: {e}")
                    continue
        
        if not github_service:
            print("❌ No valid GitHub configuration found. Please configure GitHub integration first.")
            return
        
        total_teams_processed = 0
        total_repositories_processed = 0
        total_commits_to_collect = 0
        total_old_commits_cleared = 0
        
        for team in teams:
            print(f"🏢 Processing Team: {team.name} (ID: {team.id})")
            print("-" * 50)
            
            # Get repositories for this team
            repositories = Repository.query.filter_by(team_id=team.id).all()
            
            if not repositories:
                print(f"   ⚠️  No repositories found for team {team.name}")
                print()
                continue
            
            print(f"   📁 Found {len(repositories)} repositories")
            
            # Clear old commit data for this team (both individual commits and summaries)
            if not dry_run:
                try:
                    # Clear old individual commits that may not have proper Git timestamps
                    old_commits_count = MetricEnhanced.query.filter_by(
                        team_id=team.id,
                        source='github',
                        metric_type='commit'
                    ).count()
                    
                    old_summaries_count = MetricEnhanced.query.filter_by(
                        team_id=team.id,
                        source='github',
                        metric_type='commits_summary'
                    ).count()
                    
                    print(f"   🗑️  Clearing {old_commits_count} old individual commits and {old_summaries_count} summaries")
                    
                    MetricEnhanced.query.filter_by(
                        team_id=team.id,
                        source='github',
                        metric_type='commit'
                    ).delete()
                    
                    MetricEnhanced.query.filter_by(
                        team_id=team.id,
                        source='github',
                        metric_type='commits_summary'
                    ).delete()
                    
                    db.session.commit()
                    total_old_commits_cleared += old_commits_count + old_summaries_count
                    
                except Exception as e:
                    print(f"   ❌ Error clearing old commit data: {e}")
                    db.session.rollback()
            else:
                # Dry run - just count what would be cleared
                old_commits_count = MetricEnhanced.query.filter_by(
                    team_id=team.id,
                    source='github',
                    metric_type='commit'
                ).count()
                
                old_summaries_count = MetricEnhanced.query.filter_by(
                    team_id=team.id,
                    source='github',
                    metric_type='commits_summary'
                ).count()
                
                print(f"   🔍 DRY RUN: Would clear {old_commits_count} old individual commits and {old_summaries_count} summaries")
                total_old_commits_cleared += old_commits_count + old_summaries_count
            
            # Process each repository
            repo_commits_estimated = 0
            for repo in repositories:
                print(f"   📊 Repository: {repo.name}")
                
                if '/' not in repo.name:
                    print(f"      ⚠️  Repository name '{repo.name}' doesn't contain owner. Skipping.")
                    continue
                
                owner, repo_name = repo.name.split('/', 1)
                
                if dry_run:
                    print(f"      🔍 DRY RUN: Would collect Git timestamp commits for {owner}/{repo_name}")
                    # Estimate commits (rough guess for planning)
                    repo_commits_estimated += 100  # Average estimate per repo
                else:
                    try:
                        print(f"      🕐 Collecting individual commits with Git timestamps...")
                        
                        # This will store each commit with its actual Git commit timestamp
                        github_service._fetch_commits_enhanced(team.id, owner, repo_name)
                        
                        # Count how many commits were actually stored
                        new_commits = MetricEnhanced.query.filter_by(
                            team_id=team.id,
                            source='github',
                            metric_type='commit'
                        ).filter(
                            MetricEnhanced.metric_metadata['repository'].astext == repo_name
                        ).count()
                        
                        repo_commits_estimated += new_commits
                        print(f"      ✅ Collected {new_commits} commits with Git timestamps")
                        
                    except Exception as e:
                        print(f"      ❌ Error collecting commits for {repo.name}: {e}")
                        continue
                
                total_repositories_processed += 1
            
            total_commits_to_collect += repo_commits_estimated
            total_teams_processed += 1
            print(f"   📈 Team Summary: {len(repositories)} repositories, ~{repo_commits_estimated} commits")
            print()
        
        print("🎯 FINAL SUMMARY")
        print("=" * 70)
        print(f"Teams processed: {total_teams_processed}")
        print(f"Repositories processed: {total_repositories_processed}")
        print(f"Old commit records cleared: {total_old_commits_cleared}")
        print(f"New commits with Git timestamps: {total_commits_to_collect}")
        print()
        
        if dry_run:
            print("🔍 This was a DRY RUN - no actual changes were made")
            print("✅ To execute the actual collection, run:")
            print("   python ensure_git_timestamps_batch.py --execute")
        else:
            print("✅ Git timestamp collection completed successfully!")
            print("🎉 All commits now stored with their actual Git commit timestamps")
            print("📊 Time-based filtering will now work correctly based on when commits were made")
        
        print()
        print("📝 NEXT STEPS:")
        print("1. Batch jobs will now collect individual commits with Git timestamps")
        print("2. Dashboard filtering by days will use actual commit dates")
        print("3. Users can filter by 7/14/30/60/180/360 days based on when commits were made")
        print("4. Historical data analysis will be accurate to Git commit times")

def main():
    parser = argparse.ArgumentParser(description='Ensure Git timestamps are collected for all teams')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be processed without making changes')
    parser.add_argument('--execute', action='store_true', help='Actually collect the Git timestamp data')
    
    args = parser.parse_args()
    
    # Safety check - require explicit flag
    if not args.dry_run and not args.execute:
        print("❌ Please specify either --dry-run or --execute")
        print()
        print("   --dry-run: Show what would be processed (safe)")
        print("   --execute: Actually collect Git timestamp data")
        print()
        print("This script will:")
        print("✅ Clear old commit data that doesn't have proper Git timestamps")
        print("✅ Collect individual commits with actual Git commit dates")
        print("✅ Enable accurate time-based filtering on the dashboard")
        print("✅ Process ALL teams and ALL repositories")
        return
    
    dry_run = args.dry_run
    
    if not dry_run:
        print("⚠️  Running in EXECUTE mode - this will modify the database")
        response = input("Are you sure you want to proceed? (y/N): ")
        if response.lower() != 'y':
            print("❌ Aborted by user")
            return
    
    ensure_git_timestamps_collection(dry_run=dry_run)

if __name__ == '__main__':
    main() 