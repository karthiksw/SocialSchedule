#!/usr/bin/env python3
"""
GitHub Events Database Design
Stores individual GitHub events (commits, PRs, etc.) instead of cumulative values
Enables real-time filtering by date, repository, and team
"""

from datetime import datetime
from database_new import db

class GitHubCommit(db.Model):
    """
    Individual commit events from GitHub
    Each row represents one actual commit
    """
    __tablename__ = 'github_commits'
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    repository_name = db.Column(db.String(200), nullable=False)
    repository_url = db.Column(db.String(500), nullable=False)
    
    # Commit details from GitHub API
    commit_sha = db.Column(db.String(40), nullable=False, unique=True)  # GitHub SHA
    commit_message = db.Column(db.Text)
    author_name = db.Column(db.String(200))
    author_email = db.Column(db.String(200))
    committer_name = db.Column(db.String(200))
    committer_email = db.Column(db.String(200))
    
    # Event date (when commit actually happened)
    commit_date = db.Column(db.DateTime, nullable=False)  # Actual commit timestamp
    
    # Code changes
    additions = db.Column(db.Integer, default=0)
    deletions = db.Column(db.Integer, default=0)
    total_changes = db.Column(db.Integer, default=0)
    files_changed = db.Column(db.Integer, default=0)
    
    # Collection metadata
    collected_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Indexes for fast filtering
    __table_args__ = (
        db.Index('idx_commits_team_date', 'team_id', 'commit_date'),
        db.Index('idx_commits_repo_date', 'repository_name', 'commit_date'),
        db.Index('idx_commits_author_date', 'author_name', 'commit_date'),
        db.Index('idx_commits_team_repo_date', 'team_id', 'repository_name', 'commit_date')
    )
    
    def __repr__(self):
        return f'<GitHubCommit {self.commit_sha[:8]}: {self.repository_name} by {self.author_name}>'

class GitHubPullRequest(db.Model):
    """
    Individual pull request events from GitHub
    Each row represents one actual PR
    """
    __tablename__ = 'github_pull_requests'
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    repository_name = db.Column(db.String(200), nullable=False)
    repository_url = db.Column(db.String(500), nullable=False)
    
    # PR details from GitHub API
    pr_number = db.Column(db.Integer, nullable=False)
    pr_title = db.Column(db.Text)
    pr_body = db.Column(db.Text)
    author_name = db.Column(db.String(200))
    state = db.Column(db.String(20))  # open, closed, merged
    
    # Event dates (when PR events actually happened)
    created_date = db.Column(db.DateTime, nullable=False)  # When PR was created
    updated_date = db.Column(db.DateTime)  # Last update
    closed_date = db.Column(db.DateTime)   # When closed/merged
    merged_date = db.Column(db.DateTime)   # When merged
    
    # PR metrics
    additions = db.Column(db.Integer, default=0)
    deletions = db.Column(db.Integer, default=0)
    changed_files = db.Column(db.Integer, default=0)
    commits_count = db.Column(db.Integer, default=0)
    review_comments = db.Column(db.Integer, default=0)
    comments = db.Column(db.Integer, default=0)
    
    # Collection metadata
    collected_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Ensure unique PRs per repo
    __table_args__ = (
        db.UniqueConstraint('repository_name', 'pr_number', name='uq_pr_repo_number'),
        db.Index('idx_prs_team_created', 'team_id', 'created_date'),
        db.Index('idx_prs_repo_created', 'repository_name', 'created_date'),
        db.Index('idx_prs_author_created', 'author_name', 'created_date'),
        db.Index('idx_prs_state_created', 'state', 'created_date')
    )
    
    def __repr__(self):
        return f'<GitHubPR #{self.pr_number}: {self.repository_name} by {self.author_name}>'

class GitHubContributor(db.Model):
    """
    Individual contributor activity events
    Each row represents contributor activity in a specific time period
    """
    __tablename__ = 'github_contributors'
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    repository_name = db.Column(db.String(200), nullable=False)
    
    # Contributor details
    contributor_name = db.Column(db.String(200), nullable=False)
    contributor_email = db.Column(db.String(200))
    
    # Activity metrics for this period
    commits_count = db.Column(db.Integer, default=0)
    prs_count = db.Column(db.Integer, default=0)
    issues_count = db.Column(db.Integer, default=0)
    lines_added = db.Column(db.Integer, default=0)
    lines_deleted = db.Column(db.Integer, default=0)
    
    # Activity period
    activity_start = db.Column(db.DateTime, nullable=False)
    activity_end = db.Column(db.DateTime, nullable=False)
    
    # Collection metadata
    collected_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_contributors_team_activity', 'team_id', 'activity_start'),
        db.Index('idx_contributors_repo_activity', 'repository_name', 'activity_start'),
        db.Index('idx_contributors_name_activity', 'contributor_name', 'activity_start')
    )

class GitHubRepository(db.Model):
    """
    Repository metadata and current state
    """
    __tablename__ = 'github_repositories'
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    
    # Repository identification
    repository_name = db.Column(db.String(200), nullable=False)
    repository_url = db.Column(db.String(500), nullable=False)
    full_name = db.Column(db.String(500))  # owner/repo
    description = db.Column(db.Text)
    
    # Repository metadata
    primary_language = db.Column(db.String(100))
    is_private = db.Column(db.Boolean, default=False)
    is_fork = db.Column(db.Boolean, default=False)
    default_branch = db.Column(db.String(100), default='main')
    
    # Current stats (latest snapshot)
    total_commits = db.Column(db.Integer, default=0)
    total_prs = db.Column(db.Integer, default=0)
    total_contributors = db.Column(db.Integer, default=0)
    total_lines_of_code = db.Column(db.Integer, default=0)
    
    # GitHub metadata
    github_created_at = db.Column(db.DateTime)
    github_updated_at = db.Column(db.DateTime)
    github_pushed_at = db.Column(db.DateTime)
    stars_count = db.Column(db.Integer, default=0)
    forks_count = db.Column(db.Integer, default=0)
    open_issues_count = db.Column(db.Integer, default=0)
    
    # Collection metadata
    last_synced = db.Column(db.DateTime, default=datetime.utcnow)
    sync_status = db.Column(db.String(50), default='active')  # active, error, disabled
    last_fetched_at = db.Column(db.DateTime, nullable=True)  # Last successful GitHub fetch for delta ingestion
    
    __table_args__ = (
        db.UniqueConstraint('team_id', 'repository_name', name='uq_team_repo'),
        db.Index('idx_repos_team_name', 'team_id', 'repository_name'),
        db.Index('idx_repos_sync_status', 'sync_status')
    )

class GitHubLanguage(db.Model):
    """
    Language statistics per repository over time
    Each row represents language usage snapshot
    """
    __tablename__ = 'github_languages'
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    repository_name = db.Column(db.String(200), nullable=False)
    
    # Language details
    language_name = db.Column(db.String(100), nullable=False)
    bytes_count = db.Column(db.Integer, nullable=False)
    percentage = db.Column(db.Float)  # Percentage of total code
    
    # Snapshot date
    snapshot_date = db.Column(db.DateTime, nullable=False)
    
    # Collection metadata
    collected_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_languages_team_snapshot', 'team_id', 'snapshot_date'),
        db.Index('idx_languages_repo_snapshot', 'repository_name', 'snapshot_date'),
        db.Index('idx_languages_name_snapshot', 'language_name', 'snapshot_date')
    )

class GitHubEvent(db.Model):
    """
    Generic GitHub events for future extensibility
    Can store any GitHub webhook events or API events
    """
    __tablename__ = 'github_events'
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    repository_name = db.Column(db.String(200), nullable=False)
    
    # Event details
    event_type = db.Column(db.String(100), nullable=False)  # push, pull_request, issue, etc.
    event_action = db.Column(db.String(100))  # opened, closed, synchronize, etc.
    event_data = db.Column(db.JSON)  # Full event payload
    
    # Event timing
    event_date = db.Column(db.DateTime, nullable=False)  # When event happened
    collected_at = db.Column(db.DateTime, default=datetime.utcnow)  # When we collected it
    
    __table_args__ = (
        db.Index('idx_events_team_date', 'team_id', 'event_date'),
        db.Index('idx_events_type_date', 'event_type', 'event_date'),
        db.Index('idx_events_repo_type_date', 'repository_name', 'event_type', 'event_date')
    )

# Example data structures for the new design

EXAMPLE_COMMIT_DATA = {
    "team_id": 1,
    "repository_name": "metrics-application",
    "repository_url": "https://github.ibm.com/PML-Development/metrics-application",
    "commit_sha": "abc123def456789",
    "commit_message": "Fix dashboard repository count issue",
    "author_name": "gilimaye",
    "author_email": "gilimaye@example.com",
    "commit_date": "2024-01-15T10:30:00Z",
    "additions": 15,
    "deletions": 3,
    "files_changed": 2
}

EXAMPLE_PR_DATA = {
    "team_id": 1,
    "repository_name": "metrics-application", 
    "pr_number": 42,
    "pr_title": "Implement event-based metrics collection",
    "author_name": "karsenth",
    "state": "open",
    "created_date": "2024-01-15T14:20:00Z",
    "additions": 250,
    "deletions": 50,
    "changed_files": 8
}

EXAMPLE_QUERIES = """
-- Get commits from last 7 days for specific repo
SELECT * FROM github_commits 
WHERE team_id = 1 
  AND repository_name = 'metrics-application'
  AND commit_date >= NOW() - INTERVAL '7 days'
ORDER BY commit_date DESC;

-- Get PRs opened this week
SELECT * FROM github_pull_requests
WHERE team_id = 1
  AND created_date >= DATE_TRUNC('week', NOW())
ORDER BY created_date DESC;

-- Get contributor activity for last month
SELECT contributor_name, SUM(commits_count) as total_commits
FROM github_contributors
WHERE team_id = 1
  AND activity_start >= NOW() - INTERVAL '30 days'
GROUP BY contributor_name
ORDER BY total_commits DESC;

-- Get events by repository and date range
SELECT event_type, COUNT(*) as event_count
FROM github_events
WHERE team_id = 1
  AND repository_name = 'metrics-application'
  AND event_date BETWEEN '2024-01-01' AND '2024-01-31'
GROUP BY event_type
ORDER BY event_count DESC;
""" 