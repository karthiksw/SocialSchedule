#!/usr/bin/env python3
"""
Backfill script to collect PR Quality Metrics and new Code Quality Metrics for existing teams and repositories.

This script will:
1. Find all teams with existing GitHub repositories
2. Re-process those repositories to collect enhanced PR quality metrics
3. Collect new code quality metrics (code quality, frequency, file patterns, ownership)
4. Store the new metrics in the database alongside existing data

Usage:
    python backfill_pr_quality_metrics.py
    python backfill_pr_quality_metrics.py --team-id 1  # Process specific team only
    python backfill_pr_quality_metrics.py --metrics-only code_quality,code_frequency  # Process specific metrics only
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

def backfill_enhanced_metrics(team_id=None, dry_run=False, metrics_only=None):
    """
    Backfill PR quality metrics and new code quality metrics for existing teams and repositories.
    
    Args:
        team_id (int, optional): Process only this team ID. If None, process all teams.
        dry_run (bool): If True, don't actually store data, just show what would be processed.
        metrics_only (list, optional): List of specific metrics to collect. If None, collect all.
                                     Options: ['pr_quality', 'code_quality', 'code_frequency', 
                                              'file_change_patterns', 'code_ownership']
    """
    
    # Create Flask app instance
    app = create_app()
    
    with app.app_context():
        print("🔄 Starting Enhanced Metrics Backfill Process")
        print("=" * 60)
        
        # Get teams to process
        if team_id:
            teams = Team.query.filter_by(id=team_id).all()
            if not teams:
                print(f"❌ Team with ID {team_id} not found")
                return
            print(f"📋 Processing specific team: {teams[0].name}")
        else:
            teams = Team.query.all()
            print(f"📋 Processing all teams: {len(teams)} teams found")
        
        if not teams:
            print("❌ No teams found to process")
            return
        
        # Initialize GitHub service
        try:
            # Get GitHub configuration from the first team's configurations
            github_config = Configuration.query.filter_by(
                tool_name='github'
            ).first()
            
            if not github_config:
                print("❌ No GitHub configuration found. Please configure GitHub integration first.")
                return
            
            github_service = GitHubService(
                base_url=github_config.url,
                api_token=github_config.api_token
            )
            print("✅ GitHub service initialized successfully")
        except Exception as e:
            print(f"❌ Failed to initialize GitHub service: {e}")
            return
        
        # Define available metrics (including commits with Git timestamps)
        available_metrics = {
            'commits': 'Individual Commits with Git Timestamps',  # NEW: Individual commits with actual Git timestamps
            'pr_quality': 'Enhanced PR Quality Metrics',
            'code_quality': 'Code Quality & Complexity',
            'code_frequency': 'Code Frequency (Lines Added/Deleted)',
            'file_change_patterns': 'File Change Patterns',
            'code_ownership': 'Code Ownership Distribution',
            'contributors': 'Contributors Data',
            'languages': 'Language Distribution'
        }
        
        # Determine which metrics to collect
        if metrics_only:
            metrics_to_collect = [m for m in metrics_only if m in available_metrics]
            if not metrics_to_collect:
                print(f"❌ No valid metrics specified. Available: {list(available_metrics.keys())}")
                return
            print(f"📊 Collecting specific metrics: {[available_metrics[m] for m in metrics_to_collect]}")
        else:
            # Default: collect ALL metrics including commits with Git timestamps
            metrics_to_collect = list(available_metrics.keys())
            print(f"📊 Collecting all enhanced metrics including individual commits with Git timestamps")
        
        total_processed = 0
        total_repositories = 0
        
        for team in teams:
            print(f"\n🏢 Processing Team: {team.name} (ID: {team.id})")
            print("-" * 40)
            
            # Clear existing metrics for this team to ensure fresh data with Git timestamps
            if not dry_run and 'commits' in metrics_to_collect:
                try:
                    from models_new import MetricEnhanced
                    # Clear old commit metrics to rebuild with Git timestamps
                    deleted_count = MetricEnhanced.query.filter_by(
                        team_id=team.id, 
                        source='github', 
                        metric_type='commit'
                    ).delete()
                    
                    deleted_summary_count = MetricEnhanced.query.filter_by(
                        team_id=team.id, 
                        source='github', 
                        metric_type='commits_summary'
                    ).delete()
                    
                    db.session.commit()
                    print(f"   🗑️  Cleared {deleted_count} old individual commits and {deleted_summary_count} summaries to rebuild with Git timestamps")
                except Exception as e:
                    print(f"   ⚠️  Error clearing old commit data: {e}")
            
            # Get repositories for this team
            repositories = Repository.query.filter_by(team_id=team.id).all()
            
            if not repositories:
                print(f"   ⚠️  No repositories found for team {team.name}")
                continue
            
            print(f"   📁 Found {len(repositories)} repositories")
            
            for repo in repositories:
                total_repositories += 1
                print(f"\n   📊 Processing Repository: {repo.name}")
                
                if dry_run:
                    print(f"      🔍 DRY RUN: Would process repository {repo.name} with Git timestamp commits")
                    continue
                
                try:
                    # Extract owner and repo name from the repository
                    if '/' in repo.name:
                        owner, repo_name = repo.name.split('/', 1)
                    else:
                        # Assume it's just the repo name and we need to get owner from config
                        print(f"      ⚠️  Repository name '{repo.name}' doesn't contain owner. Skipping.")
                        continue
                    
                    print(f"      🔄 Fetching enhanced metrics for {owner}/{repo_name}...")
                    
                    # Collect metrics based on selection
                    metrics_collected = 0
                    
                    # PRIORITY: Collect commits with Git timestamps first
                    if 'commits' in metrics_to_collect:
                        try:
                            print(f"         🕐 Collecting individual commits with Git timestamps...")
                            github_service._fetch_commits_enhanced(team.id, owner, repo_name)
                            metrics_collected += 1
                            print(f"         ✅ Commits with Git timestamps stored successfully")
                        except Exception as e:
                            print(f"         ❌ Error collecting commits with Git timestamps: {e}")
                    
                    if 'contributors' in metrics_to_collect:
                        try:
                            print(f"         👥 Collecting Contributors data...")
                            github_service._fetch_contributors_enhanced(team.id, owner, repo_name)
                            metrics_collected += 1
                        except Exception as e:
                            print(f"         ❌ Error collecting contributors data: {e}")
                    
                    if 'languages' in metrics_to_collect:
                        try:
                            print(f"         🔤 Collecting Language distribution...")
                            github_service._fetch_languages_enhanced(team.id, owner, repo_name)
                            metrics_collected += 1
                        except Exception as e:
                            print(f"         ❌ Error collecting language data: {e}")
                    
                    if 'pr_quality' in metrics_to_collect:
                        try:
                            print(f"         📈 Collecting PR Quality metrics...")
                            github_service._fetch_pull_requests_enhanced(team.id, owner, repo_name)
                            metrics_collected += 1
                        except Exception as e:
                            print(f"         ❌ Error collecting PR quality metrics: {e}")
                    
                    if 'code_quality' in metrics_to_collect:
                        try:
                            print(f"         🔧 Collecting Code Quality metrics...")
                            github_service._fetch_code_quality_metrics(team.id, owner, repo_name)
                            metrics_collected += 1
                        except Exception as e:
                            print(f"         ❌ Error collecting code quality metrics: {e}")
                    
                    if 'code_frequency' in metrics_to_collect:
                        try:
                            print(f"         📊 Collecting Code Frequency metrics...")
                            github_service._fetch_code_frequency_metrics(team.id, owner, repo_name)
                            metrics_collected += 1
                        except Exception as e:
                            print(f"         ❌ Error collecting code frequency metrics: {e}")
                    
                    if 'file_change_patterns' in metrics_to_collect:
                        try:
                            print(f"         📁 Collecting File Change Pattern metrics...")
                            github_service._fetch_file_change_patterns(team.id, owner, repo_name)
                            metrics_collected += 1
                        except Exception as e:
                            print(f"         ❌ Error collecting file change pattern metrics: {e}")
                    
                    if 'code_ownership' in metrics_to_collect:
                        try:
                            print(f"         👥 Collecting Code Ownership metrics...")
                            github_service._fetch_code_ownership_metrics(team.id, owner, repo_name)
                            metrics_collected += 1
                        except Exception as e:
                            print(f"         ❌ Error collecting code ownership metrics: {e}")
                    
                    total_processed += 1
                    print(f"      ✅ Successfully processed {owner}/{repo_name} - {metrics_collected} metric types collected")
                    print(f"      🕐 Git timestamp commits: {'✅ Collected' if 'commits' in metrics_to_collect else '⏭️  Skipped'}")
                    
                except Exception as e:
                    print(f"      ❌ Error processing repository {repo.name}: {e}")
                    continue
        
        print(f"\n{'🔍 DRY RUN COMPLETE' if dry_run else '✅ BACKFILL COMPLETE'}")
        print("=" * 60)
        print(f"📊 Summary:")
        print(f"   Teams processed: {len(teams)}")
        print(f"   Repositories found: {total_repositories}")
        print(f"   Repositories {'would be processed' if dry_run else 'successfully processed'}: {total_processed}")
        print(f"   Metrics collected: {', '.join([available_metrics[m] for m in metrics_to_collect])}")
        
        if not dry_run:
            print(f"\n💾 All data has been committed to the database.")
            print(f"🎉 You can now view the enhanced metrics in your dashboard!")
            print(f"📋 New metric types available:")
            for metric in metrics_to_collect:
                print(f"   - {available_metrics[metric]}")
        else:
            print(f"\n🔍 This was a dry run. Use --execute to actually process the data.")

def main():
    parser = argparse.ArgumentParser(description='Backfill Enhanced Metrics for existing repositories')
    parser.add_argument('--team-id', type=int, help='Process only this team ID')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be processed without actually doing it')
    parser.add_argument('--execute', action='store_true', help='Actually execute the backfill (required for non-dry-run)')
    parser.add_argument('--metrics-only', type=str, help='Comma-separated list of specific metrics to collect (commits,pr_quality,code_quality,code_frequency,file_change_patterns,code_ownership,contributors,languages)')
    
    args = parser.parse_args()
    
    # Safety check - require explicit --execute flag for actual processing
    if not args.dry_run and not args.execute:
        print("❌ For safety, you must use either --dry-run or --execute")
        print("   --dry-run: Show what would be processed")
        print("   --execute: Actually process the data")
        print("   --metrics-only: Specify which metrics to collect (optional)")
        print("\nAvailable metrics:")
        print("   - commits: Individual Commits with Git Timestamps (NEW - RECOMMENDED)")
        print("   - pr_quality: Enhanced PR Quality Metrics")
        print("   - code_quality: Code Quality & Complexity")
        print("   - code_frequency: Code Frequency (Lines Added/Deleted)")
        print("   - file_change_patterns: File Change Patterns")
        print("   - code_ownership: Code Ownership Distribution")
        print("   - contributors: Contributors Data")
        print("   - languages: Language Distribution")
        print("\n🎯 To collect commits with proper Git timestamps for all teams:")
        print("   python backfill_pr_quality_metrics.py --execute --metrics-only commits")
        print("\n🚀 To collect ALL metrics (including Git timestamp commits):")
        print("   python backfill_pr_quality_metrics.py --execute")
        return
    
    dry_run = args.dry_run or not args.execute
    
    # Parse metrics filter
    metrics_only = None
    if args.metrics_only:
        metrics_only = [m.strip() for m in args.metrics_only.split(',')]
        print(f"🎯 Filtering to specific metrics: {metrics_only}")
    
    if dry_run:
        print("🔍 Running in DRY RUN mode - no data will be modified")
    else:
        print("⚠️  Running in EXECUTE mode - data will be modified")
        response = input("Are you sure you want to proceed? (y/N): ")
        if response.lower() != 'y':
            print("❌ Aborted by user")
            return
    
    backfill_enhanced_metrics(team_id=args.team_id, dry_run=dry_run, metrics_only=metrics_only)

if __name__ == '__main__':
    main() 