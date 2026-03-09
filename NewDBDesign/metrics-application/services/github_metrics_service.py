from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy import and_, or_, func
from models_github_metrics import (
    GitHubOrganization, GitHubRepository, GitHubPullRequest,
    GitHubPRReview, GitHubCommit, GitHubFileChange,
    GitHubContributor, GitHubMetricsSnapshot
)
from database_new import db

class GitHubMetricsService:
    def __init__(self, organization_id: int):
        self.organization_id = organization_id
        
    def get_repository_metrics(
        self,
        repository_ids: List[int],
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, Any]:
        """Get comprehensive metrics for selected repositories within date range"""
        
        metrics = {
            'pull_requests': self._get_pr_metrics(repository_ids, start_date, end_date),
            'commits': self._get_commit_metrics(repository_ids, start_date, end_date),
            'contributors': self._get_contributor_metrics(repository_ids, start_date, end_date),
            'code_quality': self._get_code_quality_metrics(repository_ids, start_date, end_date)
        }
        
        return metrics
    
    def _get_pr_metrics(
        self,
        repository_ids: List[int],
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, Any]:
        """Get PR metrics with detailed filtering"""
        
        prs = GitHubPullRequest.query.filter(
            GitHubPullRequest.repository_id.in_(repository_ids),
            GitHubPullRequest.created_at.between(start_date, end_date)
        ).all()
        
        return {
            'total_prs': len(prs),
            'approved_prs': sum(1 for pr in prs if pr.state == 'merged'),
            'rejected_prs': sum(1 for pr in prs if pr.state == 'closed' and not pr.merged_at),
            'developer_prs': len(set(pr.author for pr in prs)),
            'pr_details': [
                {
                    'title': pr.title,
                    'author': pr.author,
                    'state': pr.state,
                    'created_date': pr.created_at.isoformat(),
                    'changes': {
                        'additions': pr.additions,
                        'deletions': pr.deletions,
                        'changed_files': pr.changed_files
                    }
                }
                for pr in prs
            ],
            'review_metrics': self._calculate_review_metrics(prs),
            'size_distribution': self._calculate_pr_size_distribution(prs)
        }
    
    def _get_commit_metrics(
        self,
        repository_ids: List[int],
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, Any]:
        """Get commit metrics with detailed filtering"""
        
        commits = GitHubCommit.query.filter(
            GitHubCommit.repository_id.in_(repository_ids),
            GitHubCommit.committed_at.between(start_date, end_date)
        ).all()
        
        return {
            'total_commits': len(commits),
            'developer_commits': len(set(commit.author for commit in commits)),
            'commit_details': [
                {
                    'sha': commit.sha,
                    'author': commit.author,
                    'message': commit.message,
                    'date': commit.committed_at.isoformat(),
                    'changes': {
                        'additions': commit.additions,
                        'deletions': commit.deletions,
                        'changed_files': commit.changed_files
                    }
                }
                for commit in commits
            ]
        }
    
    def _get_contributor_metrics(
        self,
        repository_ids: List[int],
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, Any]:
        """Get contributor metrics with activity filtering"""
        
        contributors = GitHubContributor.query.filter(
            GitHubContributor.repository_id.in_(repository_ids),
            GitHubContributor.last_contribution.between(start_date, end_date)
        ).all()
        
        return {
            'total_contributors': len(contributors),
            'active_contributors': sum(1 for c in contributors if c.is_active),
            'contributors': [
                {
                    'username': c.username,
                    'contributions': c.contributions,
                    'last_contribution': c.last_contribution.isoformat(),
                    'metrics': {
                        'commits': c.total_commits,
                        'prs': c.total_prs,
                        'reviews': c.total_reviews,
                        'additions': c.total_additions,
                        'deletions': c.total_deletions
                    }
                }
                for c in contributors
            ]
        }
    
    def _get_code_quality_metrics(
        self,
        repository_ids: List[int],
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, Any]:
        """Get code quality metrics with file change analysis"""
        
        file_changes = GitHubFileChange.query.filter(
            GitHubFileChange.repository_id.in_(repository_ids),
            GitHubFileChange.commit_id.in_(
                db.session.query(GitHubCommit.id).filter(
                    GitHubCommit.committed_at.between(start_date, end_date)
                )
            )
        ).all()
        
        return {
            'total_lines': sum(fc.additions - fc.deletions for fc in file_changes),
            'languages': list(set(fc.language for fc in file_changes if fc.language)),
            'complexity_metrics': self._calculate_complexity_metrics(file_changes),
            'file_metrics': self._calculate_file_metrics(file_changes)
        }
    
    def _calculate_review_metrics(self, prs: List[GitHubPullRequest]) -> Dict[str, Any]:
        """Calculate PR review metrics"""
        review_times = []
        reviewer_counts = []
        
        for pr in prs:
            if pr.merged_at and pr.review_count > 0:
                review_time = (pr.merged_at - pr.created_at).total_seconds() / 3600
                review_times.append(review_time)
                reviewer_counts.append(pr.review_count)
        
        return {
            'avg_review_time': sum(review_times) / len(review_times) if review_times else 0,
            'avg_reviewers': sum(reviewer_counts) / len(reviewer_counts) if reviewer_counts else 0
        }
    
    def _calculate_pr_size_distribution(self, prs: List[GitHubPullRequest]) -> Dict[str, int]:
        """Calculate PR size distribution"""
        return {
            'small': sum(1 for pr in prs if pr.size_category == 'small'),
            'medium': sum(1 for pr in prs if pr.size_category == 'medium'),
            'large': sum(1 for pr in prs if pr.size_category == 'large')
        }
    
    def _calculate_complexity_metrics(self, file_changes: List[GitHubFileChange]) -> Dict[str, Any]:
        """Calculate code complexity metrics"""
        return {
            'avg_complexity': sum(fc.complexity for fc in file_changes) / len(file_changes) if file_changes else 0,
            'max_complexity': max((fc.complexity for fc in file_changes), default=0),
            'complex_files': sum(1 for fc in file_changes if fc.complexity > 10)
        }
    
    def _calculate_file_metrics(self, file_changes: List[GitHubFileChange]) -> Dict[str, Any]:
        """Calculate file-level metrics"""
        return {
            'total_files': len(set(fc.filename for fc in file_changes)),
            'large_files': sum(1 for fc in file_changes if fc.changes > 1000),
            'most_changed_files': sorted(
                [
                    {'filename': filename, 'changes': sum(fc.changes for fc in file_changes if fc.filename == filename)}
                    for filename in set(fc.filename for fc in file_changes)
                ],
                key=lambda x: x['changes'],
                reverse=True
            )[:10]
        }
    
    def create_metrics_snapshot(self, repository_id: int) -> None:
        """Create a snapshot of current metrics for a repository"""
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=30)  # Last 30 days
        
        metrics = self.get_repository_metrics([repository_id], start_date, end_date)
        
        snapshot = GitHubMetricsSnapshot(
            repository_id=repository_id,
            snapshot_date=end_date,
            **self._flatten_metrics(metrics)
        )
        
        db.session.add(snapshot)
        db.session.commit()
    
    def _flatten_metrics(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Flatten nested metrics for snapshot storage"""
        flattened = {}
        
        # PR metrics
        pr_metrics = metrics['pull_requests']
        flattened.update({
            'total_prs': pr_metrics['total_prs'],
            'approved_prs': pr_metrics['approved_prs'],
            'rejected_prs': pr_metrics['rejected_prs'],
            'developer_prs': pr_metrics['developer_prs'],
            'avg_review_time': pr_metrics['review_metrics']['avg_review_time'],
            'avg_reviewers': pr_metrics['review_metrics']['avg_reviewers'],
            'small_prs': pr_metrics['size_distribution']['small'],
            'medium_prs': pr_metrics['size_distribution']['medium'],
            'large_prs': pr_metrics['size_distribution']['large']
        })
        
        # Commit metrics
        commit_metrics = metrics['commits']
        flattened.update({
            'total_commits': commit_metrics['total_commits'],
            'developer_commits': commit_metrics['developer_commits']
        })
        
        # Contributor metrics
        contributor_metrics = metrics['contributors']
        flattened.update({
            'total_contributors': contributor_metrics['total_contributors'],
            'active_contributors': contributor_metrics['active_contributors']
        })
        
        # Code quality metrics
        quality_metrics = metrics['code_quality']
        flattened.update({
            'total_lines': quality_metrics['total_lines'],
            'languages': quality_metrics['languages'],
            'complexity_score': quality_metrics['complexity_metrics']['avg_complexity'],
            'tracked_files': quality_metrics['file_metrics']['total_files'],
            'large_files': quality_metrics['file_metrics']['large_files']
        })
        
        return flattened 