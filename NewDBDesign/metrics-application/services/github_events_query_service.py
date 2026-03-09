#!/usr/bin/env python3
"""
GitHub Events Query Service
Filters and displays real GitHub event data based on team, repository, and date ranges
Shows actual events instead of cumulative values
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy import func, and_, or_
from database_new import db
from models_github_events import (
    GitHubCommit, GitHubPullRequest, GitHubContributor, 
    GitHubRepository, GitHubLanguage, GitHubEvent
)

class GitHubEventsQueryService:
    """
    Service to query real GitHub events with filtering capabilities.
    Returns actual event data, not aggregated/cumulative values.
    """
    
    def get_commits_by_filters(self, team_id: int, repository_name: str = None, 
                              days: int = 30, author_name: str = None) -> List[Dict]:
        """
        Get individual commits filtered by team, repository, date range, and author.
        Returns actual commit events, not aggregated totals.
        """
        print(f"🔍 Querying commits: team={team_id}, repo={repository_name}, days={days}, author={author_name}")
        
        # Build base query
        query = GitHubCommit.query.filter_by(team_id=team_id)
        
        # Filter by repository
        if repository_name:
            query = query.filter_by(repository_name=repository_name)
        
        # Filter by date range
        if days:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            query = query.filter(GitHubCommit.commit_date >= cutoff_date)
        
        # Filter by author
        if author_name:
            query = query.filter_by(author_name=author_name)
        
        # Execute query
        commits = query.order_by(GitHubCommit.commit_date.desc()).all()
        
        # Convert to dictionary format
        result = []
        for commit in commits:
            result.append({
                'id': commit.id,
                'repository_name': commit.repository_name,
                'commit_sha': commit.commit_sha,
                'commit_message': commit.commit_message,
                'author_name': commit.author_name,
                'author_email': commit.author_email,
                'commit_date': commit.commit_date.isoformat(),
                'additions': commit.additions,
                'deletions': commit.deletions,
                'total_changes': commit.total_changes,
                'files_changed': commit.files_changed,
                'collected_at': commit.collected_at.isoformat()
            })
        
        print(f"📝 Found {len(result)} individual commits")
        return result
    
    def get_pull_requests_by_filters(self, team_id: int, repository_name: str = None,
                                   days: int = 30, author_name: str = None, 
                                   state: str = None) -> List[Dict]:
        """
        Get individual pull requests filtered by team, repository, date range, author, and state.
        Returns actual PR events, not aggregated totals.
        """
        print(f"🔍 Querying PRs: team={team_id}, repo={repository_name}, days={days}, author={author_name}, state={state}")
        
        # Build base query
        query = GitHubPullRequest.query.filter_by(team_id=team_id)
        
        # Filter by repository
        if repository_name:
            query = query.filter_by(repository_name=repository_name)
        
        # Filter by date range (based on creation date)
        if days:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            query = query.filter(GitHubPullRequest.created_date >= cutoff_date)
        
        # Filter by author
        if author_name:
            query = query.filter_by(author_name=author_name)
        
        # Filter by state
        if state:
            query = query.filter_by(state=state)
        
        # Execute query
        prs = query.order_by(GitHubPullRequest.created_date.desc()).all()
        
        # Convert to dictionary format
        result = []
        for pr in prs:
            result.append({
                'id': pr.id,
                'repository_name': pr.repository_name,
                'pr_number': pr.pr_number,
                'pr_title': pr.pr_title,
                'author_name': pr.author_name,
                'state': pr.state,
                'created_date': pr.created_date.isoformat(),
                'updated_date': pr.updated_date.isoformat() if pr.updated_date else None,
                'closed_date': pr.closed_date.isoformat() if pr.closed_date else None,
                'merged_date': pr.merged_date.isoformat() if pr.merged_date else None,
                'additions': pr.additions,
                'deletions': pr.deletions,
                'changed_files': pr.changed_files,
                'commits_count': pr.commits_count,
                'review_comments': pr.review_comments,
                'comments': pr.comments,
                'collected_at': pr.collected_at.isoformat()
            })
        
        print(f"🔀 Found {len(result)} individual pull requests")
        return result
    
    def get_contributor_activity(self, team_id: int, repository_name: str = None,
                               days: int = 30) -> List[Dict]:
        """
        Get contributor activity within specified period.
        Shows actual activity data, not cumulative totals.
        """
        print(f"🔍 Querying contributor activity: team={team_id}, repo={repository_name}, days={days}")
        
        # Build base query
        query = GitHubContributor.query.filter_by(team_id=team_id)
        
        # Filter by repository
        if repository_name:
            query = query.filter_by(repository_name=repository_name)
        
        # Filter by activity period
        if days:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            query = query.filter(GitHubContributor.activity_start >= cutoff_date)
        
        # Execute query
        contributors = query.order_by(GitHubContributor.activity_start.desc()).all()
        
        # Convert to dictionary format
        result = []
        for contributor in contributors:
            result.append({
                'id': contributor.id,
                'repository_name': contributor.repository_name,
                'contributor_name': contributor.contributor_name,
                'commits_count': contributor.commits_count,
                'prs_count': contributor.prs_count,
                'lines_added': contributor.lines_added,
                'lines_deleted': contributor.lines_deleted,
                'activity_start': contributor.activity_start.isoformat(),
                'activity_end': contributor.activity_end.isoformat(),
                'collected_at': contributor.collected_at.isoformat()
            })
        
        print(f"👥 Found {len(result)} contributor activity records")
        return result
    
    def get_repository_events_summary(self, team_id: int, repository_name: str = None,
                                    days: int = 30) -> Dict[str, Any]:
        """
        Get summary of all events for repositories.
        Shows real event counts, not cumulative values.
        """
        print(f"🔍 Getting events summary: team={team_id}, repo={repository_name}, days={days}")
        
        # Date filter
        cutoff_date = datetime.utcnow() - timedelta(days=days) if days else None
        
        # Build repository filter
        repo_filter = {'repository_name': repository_name} if repository_name else {}
        
        # Query individual event counts
        summary = {
            'period_days': days,
            'repository_filter': repository_name,
            'events': {},
            'repositories': [],
            'contributors': [],
            'timeline': []
        }
        
        # Count commits
        commits_query = GitHubCommit.query.filter_by(team_id=team_id, **repo_filter)
        if cutoff_date:
            commits_query = commits_query.filter(GitHubCommit.commit_date >= cutoff_date)
        
        commits_count = commits_query.count()
        commits = commits_query.order_by(GitHubCommit.commit_date.desc()).limit(10).all()
        
        summary['events']['commits'] = {
            'count': commits_count,
            'recent_events': [
                {
                    'date': c.commit_date.date().isoformat(),
                    'repository': c.repository_name,
                    'author': c.author_name,
                    'message': c.commit_message[:100] + '...' if len(c.commit_message) > 100 else c.commit_message,
                    'changes': c.total_changes
                }
                for c in commits
            ]
        }
        
        # Count pull requests
        prs_query = GitHubPullRequest.query.filter_by(team_id=team_id, **repo_filter)
        if cutoff_date:
            prs_query = prs_query.filter(GitHubPullRequest.created_date >= cutoff_date)
        
        prs_count = prs_query.count()
        prs = prs_query.order_by(GitHubPullRequest.created_date.desc()).limit(10).all()
        
        summary['events']['pull_requests'] = {
            'count': prs_count,
            'recent_events': [
                {
                    'date': pr.created_date.date().isoformat(),
                    'repository': pr.repository_name,
                    'author': pr.author_name,
                    'title': pr.pr_title,
                    'state': pr.state,
                    'number': pr.pr_number
                }
                for pr in prs
            ]
        }
        
        # Get unique repositories
        if repository_name:
            summary['repositories'] = [repository_name]
        else:
            repos_query = db.session.query(GitHubCommit.repository_name.distinct()).filter_by(team_id=team_id)
            if cutoff_date:
                repos_query = repos_query.filter(GitHubCommit.commit_date >= cutoff_date)
            summary['repositories'] = [r[0] for r in repos_query.all()]
        
        # Get unique contributors
        contributors_query = db.session.query(GitHubCommit.author_name.distinct()).filter_by(team_id=team_id, **repo_filter)
        if cutoff_date:
            contributors_query = contributors_query.filter(GitHubCommit.commit_date >= cutoff_date)
        summary['contributors'] = [c[0] for c in contributors_query.all() if c[0]]
        
        # Get timeline of events (last 7 days)
        timeline_days = min(days, 7) if days else 7
        timeline_start = datetime.utcnow() - timedelta(days=timeline_days)
        
        # Query events by day
        daily_commits = db.session.query(
            func.date(GitHubCommit.commit_date).label('date'),
            func.count(GitHubCommit.id).label('count')
        ).filter(
            GitHubCommit.team_id == team_id,
            GitHubCommit.commit_date >= timeline_start
        )
        
        if repository_name:
            daily_commits = daily_commits.filter_by(repository_name=repository_name)
        
        daily_commits = daily_commits.group_by(func.date(GitHubCommit.commit_date)).all()
        
        timeline_data = {}
        for date, count in daily_commits:
            timeline_data[date.isoformat()] = {'commits': count, 'prs': 0}
        
        # Add PR data to timeline
        daily_prs = db.session.query(
            func.date(GitHubPullRequest.created_date).label('date'),
            func.count(GitHubPullRequest.id).label('count')
        ).filter(
            GitHubPullRequest.team_id == team_id,
            GitHubPullRequest.created_date >= timeline_start
        )
        
        if repository_name:
            daily_prs = daily_prs.filter_by(repository_name=repository_name)
        
        daily_prs = daily_prs.group_by(func.date(GitHubPullRequest.created_date)).all()
        
        for date, count in daily_prs:
            date_str = date.isoformat()
            if date_str in timeline_data:
                timeline_data[date_str]['prs'] = count
            else:
                timeline_data[date_str] = {'commits': 0, 'prs': count}
        
        summary['timeline'] = [
            {'date': date, 'commits': data['commits'], 'prs': data['prs']}
            for date, data in sorted(timeline_data.items())
        ]
        
        print(f"📊 Events summary: {commits_count} commits, {prs_count} PRs, {len(summary['repositories'])} repos, {len(summary['contributors'])} contributors")
        return summary
    
    def get_commits_by_date_range(self, team_id: int, start_date: datetime, 
                                 end_date: datetime, repository_name: str = None) -> List[Dict]:
        """
        Get commits within specific date range.
        Shows actual commits that happened in that period.
        """
        query = GitHubCommit.query.filter(
            GitHubCommit.team_id == team_id,
            GitHubCommit.commit_date.between(start_date, end_date)
        )
        
        if repository_name:
            query = query.filter_by(repository_name=repository_name)
        
        commits = query.order_by(GitHubCommit.commit_date.desc()).all()
        
        return [
            {
                'repository': c.repository_name,
                'author': c.author_name,
                'date': c.commit_date.date().isoformat(),
                'message': c.commit_message,
                'changes': c.total_changes
            }
            for c in commits
        ]
    
    def get_commits_this_week_vs_last_week(self, team_id: int, 
                                         repository_name: str = None) -> Dict[str, Any]:
        """
        Compare commits from this week vs last week.
        Shows actual event comparison, not cumulative totals.
        """
        now = datetime.utcnow()
        
        # This week (last 7 days)
        this_week_start = now - timedelta(days=7)
        this_week_commits = self.get_commits_by_date_range(
            team_id, this_week_start, now, repository_name
        )
        
        # Last week (8-14 days ago)
        last_week_start = now - timedelta(days=14)
        last_week_end = now - timedelta(days=7)
        last_week_commits = self.get_commits_by_date_range(
            team_id, last_week_start, last_week_end, repository_name
        )
        
        # Calculate comparison
        this_week_count = len(this_week_commits)
        last_week_count = len(last_week_commits)
        
        change_percent = 0
        if last_week_count > 0:
            change_percent = ((this_week_count - last_week_count) / last_week_count) * 100
        
        return {
            'this_week': {
                'count': this_week_count,
                'commits': this_week_commits
            },
            'last_week': {
                'count': last_week_count,
                'commits': last_week_commits
            },
            'comparison': {
                'change_count': this_week_count - last_week_count,
                'change_percent': round(change_percent, 1),
                'trend': 'up' if change_percent > 0 else 'down' if change_percent < 0 else 'same'
            }
        }
    
    def get_developer_activity_timeline(self, team_id: int, developer_name: str,
                                      days: int = 30, repository_name: str = None) -> Dict[str, Any]:
        """
        Get individual developer's activity timeline.
        Shows actual events by the developer, not aggregated stats.
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Get developer's commits
        commits_query = GitHubCommit.query.filter(
            GitHubCommit.team_id == team_id,
            GitHubCommit.author_name == developer_name,
            GitHubCommit.commit_date >= cutoff_date
        )
        
        if repository_name:
            commits_query = commits_query.filter_by(repository_name=repository_name)
        
        commits = commits_query.order_by(GitHubCommit.commit_date.desc()).all()
        
        # Get developer's PRs
        prs_query = GitHubPullRequest.query.filter(
            GitHubPullRequest.team_id == team_id,
            GitHubPullRequest.author_name == developer_name,
            GitHubPullRequest.created_date >= cutoff_date
        )
        
        if repository_name:
            prs_query = prs_query.filter_by(repository_name=repository_name)
        
        prs = prs_query.order_by(GitHubPullRequest.created_date.desc()).all()
        
        return {
            'developer': developer_name,
            'period_days': days,
            'repository': repository_name,
            'commits': [
                {
                    'date': c.commit_date.date().isoformat(),
                    'repository': c.repository_name,
                    'message': c.commit_message,
                    'changes': c.total_changes
                }
                for c in commits
            ],
            'pull_requests': [
                {
                    'date': pr.created_date.date().isoformat(),
                    'repository': pr.repository_name,
                    'title': pr.pr_title,
                    'state': pr.state,
                    'number': pr.pr_number
                }
                for pr in prs
            ],
            'summary': {
                'total_commits': len(commits),
                'total_prs': len(prs),
                'total_lines_added': sum(c.additions for c in commits),
                'total_lines_deleted': sum(c.deletions for c in commits),
                'repositories_worked_on': len(set(c.repository_name for c in commits))
            }
        }

# Create global instance
github_events_query_service = GitHubEventsQueryService() 