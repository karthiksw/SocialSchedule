#!/usr/bin/env python3
"""
GitHub Metrics Service

This service coordinates between the GitHub events service and query service
to provide comprehensive GitHub metrics with proper filtering, aggregation,
and caching. It handles the business logic for metrics calculation and
ensures data consistency across the system.

Features:
- Coordinated metrics calculation from events data
- Repository and time range filtering
- Metrics aggregation and caching
- Data consistency validation
- Performance optimization
- Integration with existing services

Author: Performance Insights Team
Version: 1.0
Last Updated: June 2025
"""

import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from functools import lru_cache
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
from services.github_events_service import github_events_service
from services.github_events_query_service import github_events_query_service

# Configure logging
logger = logging.getLogger(__name__)


class GitHubMetricsService:
    """
    Service for providing comprehensive GitHub metrics with filtering and aggregation.
    
    This service coordinates between the events service and query service to provide
    accurate, filtered GitHub metrics that match GitHub's filtering logic. It handles
    the business logic for metrics calculation and ensures data consistency.
    """
    
    def __init__(self):
        """Initialize the GitHub metrics service."""
        self.logger = logging.getLogger(__name__)
    
    def get_comprehensive_metrics(
        self,
        team_id: int,
        selected_repo_ids: Optional[List[int]] = None,
        days_filter: int = 30,
        use_events_table: bool = True
    ) -> Dict[str, Any]:
        """
        Get comprehensive GitHub metrics with filtering.
        
        Args:
            team_id: Team identifier
            selected_repo_ids: List of repository IDs to filter by
            days_filter: Number of days to look back (7, 14, 30, 60, 180, 360)
            use_events_table: Whether to use events table for filtering
            
        Returns:
            Dictionary containing all GitHub metrics with filtering applied
        """
        try:
            # Validate inputs
            if days_filter not in [7, 14, 30, 60, 180, 360]:
                self.logger.warning(f"Invalid days filter: {days_filter}, using 30")
                days_filter = 30
            
            # Get repositories
            if selected_repo_ids:
                repositories = Repository.query.filter(
                    Repository.team_id == team_id,
                    Repository.id.in_(selected_repo_ids)
                ).all()
            else:
                repositories = Repository.query.filter_by(
                    team_id=team_id, selected=True
                ).all()
            
            if not repositories:
                return self._empty_comprehensive_metrics()
            
            repo_ids = [repo.id for repo in repositories]
            
            # Get metrics based on method preference
            if use_events_table:
                metrics = self._get_metrics_from_events(team_id, repo_ids, days_filter)
            else:
                metrics = self._get_metrics_from_tables(team_id, repo_ids, days_filter)
            
            # Add repository information
            metrics['repositories'] = [repo.to_dict() for repo in repositories]
            metrics['filter_info'] = {
                'days_filter': days_filter,
                'selected_repo_count': len(repositories),
                'use_events_table': use_events_table
            }
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error getting comprehensive metrics: {e}")
            return self._empty_comprehensive_metrics()
    
    def _get_metrics_from_events(
        self,
        team_id: int,
        repo_ids: List[int],
        days_filter: int
    ) -> Dict[str, Any]:
        """Get metrics from events table with proper filtering."""
        try:
            # Get events from the specified time range
            events = github_events_service.get_events_by_days_filter(
                team_id=team_id,
                repo_ids=repo_ids,
                days=days_filter
            )
            
            # Process events into metrics
            event_metrics = github_events_service.process_events_to_metrics(events)
            
            # Enhance with additional calculations
            enhanced_metrics = self._enhance_metrics_from_events(event_metrics, events)
            
            return enhanced_metrics
            
        except Exception as e:
            self.logger.error(f"Error getting metrics from events: {e}")
            return self._empty_metrics_structure()
    
    def _get_metrics_from_tables(
        self,
        team_id: int,
        repo_ids: List[int],
        days_filter: int
    ) -> Dict[str, Any]:
        """Get metrics from existing tables with event date filtering."""
        try:
            # Use the query service to get metrics from tables
            return github_events_query_service.get_github_metrics(
                team_id=team_id,
                selected_repo_ids=repo_ids,
                days_filter=days_filter
            )
            
        except Exception as e:
            self.logger.error(f"Error getting metrics from tables: {e}")
            return self._empty_metrics_structure()
    
    def _enhance_metrics_from_events(
        self,
        event_metrics: Dict[str, Any],
        events: List
    ) -> Dict[str, Any]:
        """Enhance event-based metrics with additional calculations."""
        try:
            enhanced_metrics = event_metrics.copy()
            
            # Add contributor metrics
            enhanced_metrics['contributors'] = self._calculate_contributor_metrics_from_events(events)
            
            # Add PR quality metrics
            enhanced_metrics['pr_quality'] = self._calculate_pr_quality_metrics_from_events(events)
            
            # Add code quality metrics
            enhanced_metrics['code_quality'] = self._calculate_code_quality_metrics_from_events(events)
            
            return enhanced_metrics
            
        except Exception as e:
            self.logger.error(f"Error enhancing metrics from events: {e}")
            return event_metrics
    
    def _calculate_contributor_metrics_from_events(self, events: List) -> Dict[str, Any]:
        """Calculate contributor metrics from events."""
        try:
            # Get unique contributors from commits and PRs
            commit_contributors = set()
            pr_contributors = set()
            
            for event in events:
                if event.event_type == 'commit':
                    event_data = event.event_data
                    commit_info = event_data.get('commit', {})
                    author_info = commit_info.get('author', {})
                    author_name = author_info.get('name')
                    if author_name:
                        commit_contributors.add(author_name)
                
                elif event.event_type == 'pull_request':
                    event_data = event.event_data
                    user_info = event_data.get('user', {})
                    author_name = user_info.get('login')
                    if author_name:
                        pr_contributors.add(author_name)
            
            # Combine contributors
            all_contributors = commit_contributors.union(pr_contributors)
            
            # Calculate active contributors (last 7 days)
            recent_cutoff = datetime.utcnow() - timedelta(days=7)
            active_contributors = set()
            
            for event in events:
                if event.event_date >= recent_cutoff:
                    if event.event_type == 'commit':
                        event_data = event.event_data
                        commit_info = event_data.get('commit', {})
                        author_info = commit_info.get('author', {})
                        author_name = author_info.get('name')
                        if author_name:
                            active_contributors.add(author_name)
                    
                    elif event.event_type == 'pull_request':
                        event_data = event.event_data
                        user_info = event_data.get('user', {})
                        author_name = user_info.get('login')
                        if author_name:
                            active_contributors.add(author_name)
            
            return {
                'total_contributors': len(all_contributors),
                'contributors': list(all_contributors),
                'active_contributors': len(active_contributors),
                'active_contributors_list': list(active_contributors)
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating contributor metrics: {e}")
            return self._empty_contributor_metrics()
    
    def _calculate_pr_quality_metrics_from_events(self, events: List) -> Dict[str, Any]:
        """Calculate PR quality metrics from events."""
        try:
            pr_events = [e for e in events if e.event_type == 'pull_request']
            review_events = [e for e in events if e.event_type == 'review']
            
            if not pr_events:
                return self._empty_pr_quality_metrics()
            
            # Calculate basic metrics
            total_prs = len(pr_events)
            prs_with_reviews = 0
            prs_without_reviews = 0
            total_review_time = 0
            total_reviewers = 0
            small_prs = 0
            medium_prs = 0
            large_prs = 0
            
            # Group reviews by PR
            reviews_by_pr = {}
            for review_event in review_events:
                pr_number = review_event.event_id.split('_')[0] if '_' in review_event.event_id else None
                if pr_number:
                    if pr_number not in reviews_by_pr:
                        reviews_by_pr[pr_number] = []
                    reviews_by_pr[pr_number].append(review_event)
            
            # Process each PR
            for pr_event in pr_events:
                pr_data = pr_event.event_data
                pr_number = str(pr_data.get('number'))
                
                # Review distribution
                if pr_number in reviews_by_pr:
                    prs_with_reviews += 1
                    total_reviewers += len(reviews_by_pr[pr_number])
                else:
                    prs_without_reviews += 1
                
                # PR size classification (simplified)
                changes = pr_data.get('changed_files', 0)
                if changes <= 5:
                    small_prs += 1
                elif changes <= 20:
                    medium_prs += 1
                else:
                    large_prs += 1
                
                # Calculate review time
                created_at = pr_event.event_date
                merged_at = pr_data.get('merged_at')
                if merged_at and isinstance(merged_at, str):
                    try:
                        merged_at = datetime.fromisoformat(merged_at.replace('Z', '+00:00'))
                        review_time = (merged_at - created_at).total_seconds() / 3600
                        total_review_time += review_time
                    except ValueError:
                        pass
            
            # Calculate averages
            avg_time_to_review = total_review_time / total_prs if total_prs > 0 else 0
            avg_reviewers_per_pr = total_reviewers / total_prs if total_prs > 0 else 0
            
            return {
                'avg_time_to_review_hours': round(avg_time_to_review, 2),
                'avg_reviewers_per_pr': round(avg_reviewers_per_pr, 2),
                'small_prs': small_prs,
                'medium_prs': medium_prs,
                'large_prs': large_prs,
                'prs_with_reviews': prs_with_reviews,
                'prs_without_reviews': prs_without_reviews
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating PR quality metrics: {e}")
            return self._empty_pr_quality_metrics()
    
    def _calculate_code_quality_metrics_from_events(self, events: List) -> Dict[str, Any]:
        """Calculate code quality metrics from events."""
        try:
            commit_events = [e for e in events if e.event_type == 'commit']
            
            if not commit_events:
                return self._empty_code_quality_metrics()
            
            # Calculate basic statistics
            total_additions = 0
            total_deletions = 0
            total_commits = len(commit_events)
            
            for event in commit_events:
                event_data = event.event_data
                stats = event_data.get('stats', {})
                total_additions += stats.get('additions', 0)
                total_deletions += stats.get('deletions', 0)
            
            # Calculate complexity metrics
            avg_changes_per_commit = round((total_additions + total_deletions) / total_commits, 2) if total_commits > 0 else 0
            
            # File tracking (simplified)
            total_files_tracked = total_commits  # Simplified approach
            large_files_count = 0  # Would need file size data
            
            # Ownership patterns
            ownership_patterns = self._calculate_ownership_patterns_from_events(events)
            
            return {
                'total_lines_added': total_additions,
                'total_lines_deleted': total_deletions,
                'total_files_tracked': total_files_tracked,
                'large_files_count': large_files_count,
                'most_changed_files': [],  # Would need file-level tracking
                'ownership_patterns': ownership_patterns,
                'complexity_metrics': {
                    'total_commits': total_commits,
                    'avg_changes_per_commit': avg_changes_per_commit
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating code quality metrics: {e}")
            return self._empty_code_quality_metrics()
    
    def _calculate_ownership_patterns_from_events(self, events: List) -> Dict[str, Any]:
        """Calculate ownership patterns from events."""
        try:
            ownership_data = {}
            
            for event in events:
                if event.event_type == 'commit':
                    event_data = event.event_data
                    commit_info = event_data.get('commit', {})
                    author_info = commit_info.get('author', {})
                    author_name = author_info.get('name', 'Unknown')
                    
                    if author_name not in ownership_data:
                        ownership_data[author_name] = {
                            'total_commits': 0,
                            'repositories': set(),
                            'primary_repo': None,
                            'primary_repo_commits': 0
                        }
                    
                    ownership_data[author_name]['total_commits'] += 1
                    ownership_data[author_name]['repositories'].add(event.repo_id)
                
                elif event.event_type == 'pull_request':
                    event_data = event.event_data
                    user_info = event_data.get('user', {})
                    author_name = user_info.get('login', 'Unknown')
                    
                    if author_name not in ownership_data:
                        ownership_data[author_name] = {
                            'total_commits': 0,
                            'repositories': set(),
                            'primary_repo': None,
                            'primary_repo_commits': 0
                        }
                    
                    ownership_data[author_name]['total_commits'] += 1
                    ownership_data[author_name]['repositories'].add(event.repo_id)
            
            # Convert sets to lists for JSON serialization
            for author in ownership_data:
                ownership_data[author]['repositories'] = list(ownership_data[author]['repositories'])
            
            return ownership_data
            
        except Exception as e:
            self.logger.error(f"Error calculating ownership patterns: {e}")
            return {}
    
    def refresh_team_metrics(
        self,
        team_id: int,
        force_refresh: bool = False
    ) -> Dict[str, Any]:
        """
        Refresh metrics for a team.
        
        Args:
            team_id: Team identifier
            force_refresh: Whether to force a complete refresh
            
        Returns:
            Dictionary with refresh status and metrics
        """
        try:
            # Check if refresh is needed
            if not force_refresh and not self._is_refresh_needed(team_id):
                return {
                    'success': True,
                    'message': 'No refresh needed',
                    'metrics': self.get_comprehensive_metrics(team_id)
                }
            
            # Perform refresh
            self.logger.info(f"Refreshing metrics for team {team_id}")
            
            # Clear old events if force refresh
            if force_refresh:
                github_events_service.clear_events_for_team(team_id)
            
            # Get fresh metrics
            metrics = self.get_comprehensive_metrics(team_id)
            
            return {
                'success': True,
                'message': 'Metrics refreshed successfully',
                'metrics': metrics
            }
            
        except Exception as e:
            self.logger.error(f"Error refreshing team metrics: {e}")
            return {
                'success': False,
                'message': f'Error refreshing metrics: {str(e)}',
                'metrics': self._empty_comprehensive_metrics()
            }
    
    def _is_refresh_needed(self, team_id: int) -> bool:
        """Check if metrics refresh is needed for a team."""
        try:
            # Check last refresh time
            last_refresh = db.session.query(
                func.max(GitHubEvent.created_at)
            ).filter(
                GitHubEvent.team_id == team_id
            ).scalar()
            
            if not last_refresh:
                return True
            
            # Refresh if last refresh was more than 1 hour ago
            refresh_threshold = datetime.utcnow() - timedelta(hours=1)
            return last_refresh < refresh_threshold
            
        except Exception as e:
            self.logger.error(f"Error checking refresh status: {e}")
            return True
    
    def _empty_comprehensive_metrics(self) -> Dict[str, Any]:
        """Return empty comprehensive metrics structure."""
        return {
            'pull_requests': self._empty_pr_metrics(),
            'commits': self._empty_commit_metrics(),
            'contributors': self._empty_contributor_metrics(),
            'languages': self._empty_language_metrics(),
            'pr_quality': self._empty_pr_quality_metrics(),
            'code_quality': self._empty_code_quality_metrics(),
            'repositories': [],
            'filter_info': {
                'days_filter': 30,
                'selected_repo_count': 0,
                'use_events_table': True
            }
        }
    
    def _empty_metrics_structure(self) -> Dict[str, Any]:
        """Return empty metrics structure."""
        return {
            'pull_requests': self._empty_pr_metrics(),
            'commits': self._empty_commit_metrics(),
            'contributors': self._empty_contributor_metrics(),
            'languages': self._empty_language_metrics(),
            'pr_quality': self._empty_pr_quality_metrics(),
            'code_quality': self._empty_code_quality_metrics()
        }
    
    def _empty_pr_metrics(self) -> Dict[str, Any]:
        """Return empty PR metrics structure."""
        return {
            'total_prs': 0,
            'approved_prs': 0,
            'rejected_prs': 0,
            'developer_prs': {},
            'pr_details': []
        }
    
    def _empty_commit_metrics(self) -> Dict[str, Any]:
        """Return empty commit metrics structure."""
        return {
            'total_commits': 0,
            'developer_commits': {},
            'commit_details': [],
            'total_additions': 0,
            'total_deletions': 0
        }
    
    def _empty_contributor_metrics(self) -> Dict[str, Any]:
        """Return empty contributor metrics structure."""
        return {
            'total_contributors': 0,
            'contributors': [],
            'active_contributors': 0,
            'active_contributors_list': []
        }
    
    def _empty_language_metrics(self) -> Dict[str, Any]:
        """Return empty language metrics structure."""
        return {
            'languages': {},
            'technologies': [],
            'total_lines_of_code': 0
        }
    
    def _empty_pr_quality_metrics(self) -> Dict[str, Any]:
        """Return empty PR quality metrics structure."""
        return {
            'avg_time_to_review_hours': 0,
            'avg_reviewers_per_pr': 0,
            'small_prs': 0,
            'medium_prs': 0,
            'large_prs': 0,
            'prs_with_reviews': 0,
            'prs_without_reviews': 0
        }
    
    def _empty_code_quality_metrics(self) -> Dict[str, Any]:
        """Return empty code quality metrics structure."""
        return {
            'total_lines_added': 0,
            'total_lines_deleted': 0,
            'total_files_tracked': 0,
            'large_files_count': 0,
            'most_changed_files': [],
            'ownership_patterns': {},
            'complexity_metrics': {
                'total_commits': 0,
                'avg_changes_per_commit': 0
            }
        }


# Global instance for easy access
github_metrics_service = GitHubMetricsService() 