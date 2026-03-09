#!/usr/bin/env python3
"""
Demo: GitHub Events System
Demonstrates the new event-based database design for GitHub data
Shows real events instead of cumulative values
"""

import os
import sys
from datetime import datetime, timedelta
from flask import Flask
from database_new import init_db, db
from models_github_events import GitHubCommit, GitHubPullRequest, GitHubRepository
from services.github_events_service import GitHubEventsService
from services.github_events_query_service import github_events_query_service

def setup_demo():
    """Setup demo environment"""
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://teamuser:teampassword@localhost:5432/teams_db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    init_db(app)
    
    return app

def create_tables():
    """Create the new GitHub events tables"""
    print("🔨 Creating GitHub events database tables...")
    
    try:
        # Create all tables
        db.create_all()
        print("✅ GitHub events tables created successfully!")
        
        # Show created tables
        tables = [
            'github_commits',
            'github_pull_requests', 
            'github_contributors',
            'github_repositories',
            'github_languages',
            'github_events'
        ]
        
        print("\n📊 Created tables:")
        for table in tables:
            print(f"  • {table}")
        
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        return False
    
    return True

def demo_data_collection():
    """Demo: Collect real GitHub events"""
    print("\n" + "="*60)
    print("🚀 DEMO: GitHub Events Data Collection")
    print("="*60)
    
    # GitHub configuration
    base_url = "https://github.ibm.com"
    api_token = os.getenv('GITHUB_API_TOKEN', 'your_token_here')
    
    if api_token == 'your_token_here':
        print("⚠️  Please set GITHUB_API_TOKEN environment variable")
        return
    
    # Create service
    github_service = GitHubEventsService(base_url, api_token)
    
    # Demo repositories
    demo_repos = [
        {
            'team_id': 1,
            'name': 'metrics-application',
            'url': 'https://github.ibm.com/PML-Development/metrics-application'
        },
        {
            'team_id': 1, 
            'name': 'SocialSchedule',
            'url': 'https://github.ibm.com/PML-Development/SocialSchedule'
        }
    ]
    
    print(f"📡 Collecting events from {len(demo_repos)} repositories...")
    
    for repo in demo_repos:
        print(f"\n🔄 Processing: {repo['name']}")
        
        results = github_service.collect_repository_events(
            team_id=repo['team_id'],
            repository_name=repo['name'],
            repository_url=repo['url'],
            days=30  # Last 30 days
        )
        
        print(f"✅ Results for {repo['name']}:")
        print(f"   📝 Individual commits: {results['commits']}")
        print(f"   🔀 Individual PRs: {results['pull_requests']}")
        print(f"   💻 Languages: {results['languages']}")
        print(f"   👥 Contributors: {results['contributors']}")
        
        if results['errors']:
            print(f"   ⚠️  Errors: {len(results['errors'])}")
            for error in results['errors']:
                print(f"      • {error}")

def demo_event_filtering():
    """Demo: Filter and display real events"""
    print("\n" + "="*60)
    print("📊 DEMO: Event-Based Filtering")
    print("="*60)
    
    team_id = 1
    
    # 1. Show commits from last 7 days
    print("\n1️⃣ COMMITS FROM LAST 7 DAYS:")
    commits = github_events_query_service.get_commits_by_filters(
        team_id=team_id,
        days=7
    )
    
    print(f"Found {len(commits)} individual commits:")
    for commit in commits[:5]:  # Show first 5
        date = datetime.fromisoformat(commit['commit_date']).strftime('%Y-%m-%d %H:%M')
        print(f"  • {date} | {commit['repository_name']} | {commit['author_name']}")
        print(f"    {commit['commit_message'][:80]}...")
        print(f"    Changes: +{commit['additions']} -{commit['deletions']}")
        print()
    
    # 2. Show PRs from specific repository
    print("\n2️⃣ PULL REQUESTS FROM METRICS-APPLICATION:")
    prs = github_events_query_service.get_pull_requests_by_filters(
        team_id=team_id,
        repository_name='metrics-application',
        days=30
    )
    
    print(f"Found {len(prs)} individual pull requests:")
    for pr in prs[:3]:  # Show first 3
        date = datetime.fromisoformat(pr['created_date']).strftime('%Y-%m-%d')
        print(f"  • #{pr['pr_number']} | {date} | {pr['author_name']} | {pr['state']}")
        print(f"    {pr['pr_title']}")
        print(f"    Changes: +{pr['additions']} -{pr['deletions']} files: {pr['changed_files']}")
        print()
    
    # 3. Show this week vs last week comparison
    print("\n3️⃣ THIS WEEK VS LAST WEEK COMPARISON:")
    comparison = github_events_query_service.get_commits_this_week_vs_last_week(team_id)
    
    print(f"This week: {comparison['this_week']['count']} commits")
    print(f"Last week: {comparison['last_week']['count']} commits")
    print(f"Change: {comparison['comparison']['change_count']} commits ({comparison['comparison']['change_percent']}%)")
    print(f"Trend: {comparison['comparison']['trend']}")
    
    # 4. Show events summary
    print("\n4️⃣ EVENTS SUMMARY (LAST 14 DAYS):")
    summary = github_events_query_service.get_repository_events_summary(
        team_id=team_id,
        days=14
    )
    
    print(f"Total commits: {summary['events']['commits']['count']}")
    print(f"Total pull requests: {summary['events']['pull_requests']['count']}")
    print(f"Active repositories: {len(summary['repositories'])}")
    print(f"Active contributors: {len(summary['contributors'])}")
    
    print("\nRepositories:")
    for repo in summary['repositories']:
        print(f"  • {repo}")
    
    print("\nContributors:")
    for contributor in summary['contributors'][:5]:  # Show first 5
        print(f"  • {contributor}")
    
    # 5. Show developer activity timeline
    if summary['contributors']:
        developer = summary['contributors'][0]
        print(f"\n5️⃣ DEVELOPER ACTIVITY TIMELINE: {developer}")
        
        timeline = github_events_query_service.get_developer_activity_timeline(
            team_id=team_id,
            developer_name=developer,
            days=14
        )
        
        print(f"Total commits: {timeline['summary']['total_commits']}")
        print(f"Total PRs: {timeline['summary']['total_prs']}")
        print(f"Lines added: {timeline['summary']['total_lines_added']}")
        print(f"Repositories: {timeline['summary']['repositories_worked_on']}")
        
        print("\nRecent commits:")
        for commit in timeline['commits'][:3]:
            print(f"  • {commit['date']} | {commit['repository']} | {commit['changes']} changes")

def demo_repository_specific_filtering():
    """Demo: Repository-specific event filtering"""
    print("\n" + "="*60)
    print("🎯 DEMO: Repository-Specific Filtering")
    print("="*60)
    
    team_id = 1
    repository = 'metrics-application'
    
    print(f"📍 Filtering events for repository: {repository}")
    
    # Get commits for specific repo
    commits = github_events_query_service.get_commits_by_filters(
        team_id=team_id,
        repository_name=repository,
        days=14
    )
    
    print(f"\n📝 Commits in {repository} (last 14 days): {len(commits)}")
    
    # Group by author
    authors = {}
    for commit in commits:
        author = commit['author_name']
        if author not in authors:
            authors[author] = {
                'commits': 0,
                'additions': 0,
                'deletions': 0
            }
        authors[author]['commits'] += 1
        authors[author]['additions'] += commit['additions']
        authors[author]['deletions'] += commit['deletions']
    
    print(f"\n👥 Contributors to {repository}:")
    for author, stats in authors.items():
        print(f"  • {author}: {stats['commits']} commits, +{stats['additions']} -{stats['deletions']}")
    
    # Get PRs for specific repo
    prs = github_events_query_service.get_pull_requests_by_filters(
        team_id=team_id,
        repository_name=repository,
        days=14
    )
    
    print(f"\n🔀 Pull Requests in {repository} (last 14 days): {len(prs)}")
    
    # Group by state
    states = {}
    for pr in prs:
        state = pr['state']
        if state not in states:
            states[state] = 0
        states[state] += 1
    
    print(f"\n📊 PR States:")
    for state, count in states.items():
        print(f"  • {state}: {count}")

def demo_date_range_filtering():
    """Demo: Custom date range filtering"""
    print("\n" + "="*60)
    print("📅 DEMO: Custom Date Range Filtering")
    print("="*60)
    
    team_id = 1
    
    # Define date ranges
    now = datetime.utcnow()
    ranges = [
        ('Last 3 days', now - timedelta(days=3), now),
        ('Last week', now - timedelta(days=7), now),
        ('Last 2 weeks', now - timedelta(days=14), now),
        ('This month', now.replace(day=1), now)
    ]
    
    for period_name, start_date, end_date in ranges:
        commits = github_events_query_service.get_commits_by_date_range(
            team_id=team_id,
            start_date=start_date,
            end_date=end_date
        )
        
        print(f"\n📅 {period_name} ({start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}):")
        print(f"   Individual commits: {len(commits)}")
        
        if commits:
            # Show unique repositories and authors
            repos = set(c['repository'] for c in commits)
            authors = set(c['author'] for c in commits)
            print(f"   Repositories: {len(repos)}")
            print(f"   Contributors: {len(authors)}")
            
            # Show daily breakdown
            daily_counts = {}
            for commit in commits:
                date = commit['date']
                if date not in daily_counts:
                    daily_counts[date] = 0
                daily_counts[date] += 1
            
            print(f"   Daily breakdown:")
            for date in sorted(daily_counts.keys()):
                print(f"     {date}: {daily_counts[date]} commits")

def main():
    """Main demo function"""
    print("🎯 GitHub Events System Demo")
    print("="*60)
    
    # Setup
    app = setup_demo()
    
    with app.app_context():
        # Create tables
        if not create_tables():
            return
        
        # Check if we have data
        commits_count = GitHubCommit.query.count()
        prs_count = GitHubPullRequest.query.count()
        
        print(f"\n📊 Current data: {commits_count} commits, {prs_count} PRs")
        
        if commits_count == 0:
            print("\n⚠️  No data found. Running data collection...")
            demo_data_collection()
        
        # Run filtering demos
        demo_event_filtering()
        demo_repository_specific_filtering()
        demo_date_range_filtering()
        
        print("\n" + "="*60)
        print("✅ Demo completed successfully!")
        print("="*60)
        
        # Show key benefits
        print("\n🎯 KEY BENEFITS OF EVENT-BASED DESIGN:")
        print("  ✅ Real events from GitHub (not cumulative)")
        print("  ✅ Filter by exact date ranges")
        print("  ✅ Repository-specific metrics")
        print("  ✅ Individual commit/PR details")
        print("  ✅ Developer activity timelines")
        print("  ✅ Compare time periods accurately")
        print("  ✅ No duplicate aggregation issues")
        print("  ✅ Shows actual GitHub tool data")

if __name__ == '__main__':
    main() 