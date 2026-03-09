#!/usr/bin/env python3
"""
GitHub Events Service

This service handles the collection, processing, and storage of GitHub events data.
It manages the GitHub events table and provides methods for storing and retrieving
event-based metrics with proper event date filtering.

Features:
- GitHub events data collection and storage
- Event date-based filtering
- Repository-specific event tracking
- Batch processing for large datasets
- Data consistency and validation
- Performance optimization

Author: Performance Insights Team
Version: 1.0
Last Updated: June 2025
"""

import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from sqlalchemy import func, and_, or_, desc, asc
from database_new import db
from github_model import (
    Repository,
    GitHubCommit,
    GitHubPullRequest,
    GitHubPullRequestReview,
    GitHubLanguage,
    GitHubTeamMemberActivity,
    Team
)

# Configure logging
logger = logging.getLogger(__name__)


class GitHubEvent(db.Model):
    """
    GitHub Events table for storing event-based data with proper event dates.
    
    This table stores GitHub events with their actual event dates, enabling
    accurate filtering and metrics calculation based on when events actually
    occurred rather than when they were collected.
    """
    __tablename__ = 'github_events'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id', ondelete='CASCADE'), nullable=False)
    repo_id = db.Column(db.Integer, db.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False)
    event_type = db.Column(db.String(50), nullable=False)  # 'commit', 'pull_request', 'review', 'language'
    event_id = db.Column(db.String(100), nullable=False)  # GitHub ID (SHA, PR number, etc.)
    event_date = db.Column(db.DateTime, nullable=False)  # When the event actually occurred
    event_data = db.Column(db.JSON, nullable=False)  # Full event data
    batch_id = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    __table_args__ = (
        db.Index('idx_github_events_team_repo_date', 'team_id', 'repo_id', 'event_date'),
        db.Index('idx_github_events_type_date', 'event_type', 'event_date'),
        db.Index('idx_github_events_batch', 'batch_id'),
    )
    
    def __repr__(self):
        return f'<GitHubEvent {self.id}: {self.event_type} on {self.event_date}>'
    
    def to_dict(self):
        """Convert event to dictionary."""
        return {
            'id': self.id,
            'team_id': self.team_id,
            'repo_id': self.repo_id,
            'event_type': self.event_type,
            'event_id': self.event_id,
            'event_date': self.event_date.isoformat() if self.event_date else None,
            'event_data': self.event_data,
            'batch_id': self.batch_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class GitHubEventsService:
    """
    Service for managing GitHub events data collection and storage.
    
    This service handles the collection of GitHub events from the API,
    stores them in the GitHub events table, and provides methods for
    retrieving and processing event-based metrics.
    """
    
    def __init__(self):
        """Initialize the GitHub events service."""
        self.logger = logging.getLogger(__name__)
    
    def store_commit_event(
        self,
        team_id: int,
        repo_id: int,
        commit_data: Dict[str, Any],
        batch_id: str
    ) -> bool:
        """Store a commit event in the events table."""
        try:
            # Extract event date from commit
            commit_info = commit_data.get('commit', {})
            author_info = commit_info.get('author', {})
            event_date = author_info.get('date')
            
            if not event_date:
                self.logger.warning(f"No event date found for commit {commit_data.get('sha')}")
                return False
            
            # Parse date if it's a string
            if isinstance(event_date, str):
                try:
                    event_date = datetime.fromisoformat(event_date.replace('Z', '+00:00'))
                except ValueError:
                    event_date = datetime.utcnow()
            
            # Create event record
            event = GitHubEvent(
                team_id=team_id,
                repo_id=repo_id,
                event_type='commit',
                event_id=commit_data.get('sha'),
                event_date=event_date,
                event_data=commit_data,
                batch_id=batch_id
            )
            
            db.session.add(event)
            return True
            
        except Exception as e:
            self.logger.error(f"Error storing commit event: {e}")
            return False
    
    def store_pull_request_event(
        self,
        team_id: int,
        repo_id: int,
        pr_data: Dict[str, Any],
        batch_id: str
    ) -> bool:
        """Store a pull request event in the events table."""
        try:
            # Extract event date from PR
            event_date = pr_data.get('created_at')
            
            if not event_date:
                self.logger.warning(f"No event date found for PR {pr_data.get('number')}")
                return False
            
            # Parse date if it's a string
            if isinstance(event_date, str):
                try:
                    event_date = datetime.fromisoformat(event_date.replace('Z', '+00:00'))
                except ValueError:
                    event_date = datetime.utcnow()
            
            # Create event record
            event = GitHubEvent(
                team_id=team_id,
                repo_id=repo_id,
                event_type='pull_request',
                event_id=str(pr_data.get('number')),
                event_date=event_date,
                event_data=pr_data,
                batch_id=batch_id
            )
            
            db.session.add(event)
            return True
            
        except Exception as e:
            self.logger.error(f"Error storing PR event: {e}")
            return False
    
    def store_review_event(
        self,
        team_id: int,
        repo_id: int,
        review_data: Dict[str, Any],
        pr_number: int,
        batch_id: str
    ) -> bool:
        """Store a review event in the events table."""
        try:
            # Extract event date from review
            event_date = review_data.get('submitted_at')
            
            if not event_date:
                self.logger.warning(f"No event date found for review {review_data.get('id')}")
                return False
            
            # Parse date if it's a string
            if isinstance(event_date, str):
                try:
                    event_date = datetime.fromisoformat(event_date.replace('Z', '+00:00'))
                except ValueError:
                    event_date = datetime.utcnow()
            
            # Create event record
            event = GitHubEvent(
                team_id=team_id,
                repo_id=repo_id,
                event_type='review',
                event_id=f"{pr_number}_{review_data.get('id')}",
                event_date=event_date,
                event_data=review_data,
                batch_id=batch_id
            )
            
            db.session.add(event)
            return True
            
        except Exception as e:
            self.logger.error(f"Error storing review event: {e}")
            return False
    
    def store_language_event(
        self,
        team_id: int,
        repo_id: int,
        language_data: Dict[str, Any],
        batch_id: str
    ) -> bool:
        """Store a language event in the events table."""
        try:
            # For languages, use current time as event date since they don't have specific dates
            event_date = datetime.utcnow()
            
            # Create event record
            event = GitHubEvent(
                team_id=team_id,
                repo_id=repo_id,
                event_type='language',
                event_id=f"{repo_id}_{language_data.get('language_name', 'unknown')}",
                event_date=event_date,
                event_data=language_data,
                batch_id=batch_id
            )
            
            db.session.add(event)
            return True
            
        except Exception as e:
            self.logger.error(f"Error storing language event: {e}")
            return False
    
    def get_events_by_date_range(
        self,
        team_id: int,
        repo_ids: Optional[List[int]] = None,
        event_types: Optional[List[str]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[GitHubEvent]:
        """Get events within a date range with filtering."""
        try:
            query = GitHubEvent.query.filter(GitHubEvent.team_id == team_id)
            
            if repo_ids:
                query = query.filter(GitHubEvent.repo_id.in_(repo_ids))
            
            if event_types:
                query = query.filter(GitHubEvent.event_type.in_(event_types))
            
            if start_date:
                query = query.filter(GitHubEvent.event_date >= start_date)
            
            if end_date:
                query = query.filter(GitHubEvent.event_date <= end_date)
            
            return query.order_by(desc(GitHubEvent.event_date)).all()
            
        except Exception as e:
            self.logger.error(f"Error getting events by date range: {e}")
            return []
    
    def get_events_by_days_filter(
        self,
        team_id: int,
        repo_ids: Optional[List[int]] = None,
        event_types: Optional[List[str]] = None,
        days: int = 30
    ) -> List[GitHubEvent]:
        """Get events from the last N days."""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            return self.get_events_by_date_range(
                team_id=team_id,
                repo_ids=repo_ids,
                event_types=event_types,
                start_date=cutoff_date
            )
            
        except Exception as e:
            self.logger.error(f"Error getting events by days filter: {e}")
            return []
    
    def process_events_to_metrics(
        self,
        events: List[GitHubEvent]
    ) -> Dict[str, Any]:
        """Process events into metrics format."""
        try:
            metrics = {
                'commits': self._process_commit_events(events),
                'pull_requests': self._process_pr_events(events),
                'reviews': self._process_review_events(events),
                'languages': self._process_language_events(events)
            }
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error processing events to metrics: {e}")
            return {}
    
    def _process_commit_events(self, events: List[GitHubEvent]) -> Dict[str, Any]:
        """Process commit events into metrics."""
        commit_events = [e for e in events if e.event_type == 'commit']
        
        if not commit_events:
            return {
                'total_commits': 0,
                'commit_details': [],
                'developer_commits': {},
                'total_additions': 0,
                'total_deletions': 0
            }
        
        total_commits = len(commit_events)
        developer_commits = {}
        commit_details = []
        total_additions = 0
        total_deletions = 0
        
        for event in commit_events:
            event_data = event.event_data
            commit_info = event_data.get('commit', {})
            author_info = commit_info.get('author', {})
            stats = event_data.get('stats', {})
            
            author_name = author_info.get('name', 'Unknown')
            additions = stats.get('additions', 0)
            deletions = stats.get('deletions', 0)
            
            # Count by developer
            developer_commits[author_name] = developer_commits.get(author_name, 0) + 1
            
            # Sum changes
            total_additions += additions
            total_deletions += deletions
            
            # Commit details
            commit_detail = {
                'sha': event_data.get('sha'),
                'author': author_name,
                'message': commit_info.get('message'),
                'date': event.event_date.isoformat(),
                'additions': additions,
                'deletions': deletions
            }
            commit_details.append(commit_detail)
        
        return {
            'total_commits': total_commits,
            'commit_details': commit_details,
            'developer_commits': developer_commits,
            'total_additions': total_additions,
            'total_deletions': total_deletions
        }
    
    def _process_pr_events(self, events: List[GitHubEvent]) -> Dict[str, Any]:
        """Process pull request events into metrics."""
        pr_events = [e for e in events if e.event_type == 'pull_request']
        
        if not pr_events:
            return {
                'total_prs': 0,
                'pr_details': [],
                'developer_prs': {},
                'approved_prs': 0,
                'rejected_prs': 0
            }
        
        total_prs = len(pr_events)
        developer_prs = {}
        pr_details = []
        approved_prs = 0
        rejected_prs = 0
        
        for event in pr_events:
            event_data = event.event_data
            author_name = event_data.get('user', {}).get('login', 'Unknown')
            state = event_data.get('state', 'open')
            merged = event_data.get('merged', False)
            
            # Count by developer
            developer_prs[author_name] = developer_prs.get(author_name, 0) + 1
            
            # Count by state
            if state == 'closed' and merged:
                approved_prs += 1
            elif state == 'closed' and not merged:
                rejected_prs += 1
            
            # PR details
            pr_detail = {
                'title': event_data.get('title'),
                'author': author_name,
                'state': state,
                'created_date': event.event_date.isoformat(),
                'changes': 0  # Would need to calculate from files changed
            }
            pr_details.append(pr_detail)
        
        return {
            'total_prs': total_prs,
            'pr_details': pr_details,
            'developer_prs': developer_prs,
            'approved_prs': approved_prs,
            'rejected_prs': rejected_prs
        }
    
    def _process_review_events(self, events: List[GitHubEvent]) -> Dict[str, Any]:
        """Process review events into metrics."""
        review_events = [e for e in events if e.event_type == 'review']
        
        if not review_events:
            return {
                'total_reviews': 0,
                'review_details': [],
                'approved_reviews': 0,
                'rejected_reviews': 0
            }
        
        total_reviews = len(review_events)
        review_details = []
        approved_reviews = 0
        rejected_reviews = 0
        
        for event in review_events:
            event_data = event.event_data
            reviewer_name = event_data.get('user', {}).get('login', 'Unknown')
            state = event_data.get('state', 'COMMENTED')
            
            # Count by state
            if state == 'APPROVED':
                approved_reviews += 1
            elif state == 'CHANGES_REQUESTED':
                rejected_reviews += 1
            
            # Review details
            review_detail = {
                'reviewer': reviewer_name,
                'state': state,
                'submitted_at': event.event_date.isoformat(),
                'pr_number': event.event_id.split('_')[0] if '_' in event.event_id else None
            }
            review_details.append(review_detail)
        
        return {
            'total_reviews': total_reviews,
            'review_details': review_details,
            'approved_reviews': approved_reviews,
            'rejected_reviews': rejected_reviews
        }
    
    def _process_language_events(self, events: List[GitHubEvent]) -> Dict[str, Any]:
        """Process language events into metrics."""
        language_events = [e for e in events if e.event_type == 'language']
        
        if not language_events:
            return {
                'languages': {},
                'technologies': [],
                'total_lines_of_code': 0
            }
        
        languages = {}
        total_lines = 0
        
        for event in language_events:
            event_data = event.event_data
            language_name = event_data.get('language_name')
            bytes_of_code = event_data.get('bytes_of_code', 0)
            
            if language_name:
                if language_name not in languages:
                    languages[language_name] = 0
                languages[language_name] += bytes_of_code
                total_lines += bytes_of_code
        
        technologies = list(languages.keys())
        
        return {
            'languages': languages,
            'technologies': technologies,
            'total_lines_of_code': total_lines
        }
    
    def clear_events_for_team(self, team_id: int, batch_id: Optional[str] = None) -> bool:
        """Clear events for a team, optionally by batch ID."""
        try:
            query = GitHubEvent.query.filter(GitHubEvent.team_id == team_id)
            
            if batch_id:
                query = query.filter(GitHubEvent.batch_id == batch_id)
            
            deleted_count = query.delete()
            db.session.commit()
            
            self.logger.info(f"Cleared {deleted_count} events for team {team_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error clearing events for team {team_id}: {e}")
            db.session.rollback()
            return False
    
    def get_event_statistics(self, team_id: int) -> Dict[str, Any]:
        """Get statistics about events for a team."""
        try:
            # Get event counts by type
            event_counts = db.session.query(
                GitHubEvent.event_type,
                func.count(GitHubEvent.id).label('count')
            ).filter(
                GitHubEvent.team_id == team_id
            ).group_by(
                GitHubEvent.event_type
            ).all()
            
            # Get date range
            date_range = db.session.query(
                func.min(GitHubEvent.event_date).label('earliest'),
                func.max(GitHubEvent.event_date).label('latest')
            ).filter(
                GitHubEvent.team_id == team_id
            ).first()
            
            return {
                'event_counts': {event_type: count for event_type, count in event_counts},
                'date_range': {
                    'earliest': date_range.earliest.isoformat() if date_range.earliest else None,
                    'latest': date_range.latest.isoformat() if date_range.latest else None
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error getting event statistics: {e}")
            return {}


# Global instance for easy access
github_events_service = GitHubEventsService() 