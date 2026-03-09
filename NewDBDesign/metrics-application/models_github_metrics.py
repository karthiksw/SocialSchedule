from datetime import datetime
from database_new import db
from sqlalchemy.dialects.postgresql import JSONB, ARRAY

class GitHubOrganization(db.Model):
    __tablename__ = 'github_organizations'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    url = db.Column(db.String(255), nullable=False)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    team = db.relationship('Team', backref='github_organizations', lazy=True)
    repositories = db.relationship('GitHubRepository', backref='organization', lazy=True)

class GitHubRepository(db.Model):
    __tablename__ = 'github_repositories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(255), nullable=False)
    url = db.Column(db.String(255), nullable=False)
    organization_id = db.Column(db.Integer, db.ForeignKey('github_organizations.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_fetched_at = db.Column(db.DateTime, nullable=True)
    
    # Repository metadata
    default_branch = db.Column(db.String(100))
    language = db.Column(db.String(100))
    size = db.Column(db.Integer)
    stars_count = db.Column(db.Integer)
    forks_count = db.Column(db.Integer)
    
    # Relationships
    pull_requests = db.relationship('GitHubPullRequest', backref='repository', lazy=True)
    commits = db.relationship('GitHubCommit', backref='repository', lazy=True)
    contributors = db.relationship('GitHubContributor', backref='repository', lazy=True)
    file_changes = db.relationship('GitHubFileChange', backref='repository', lazy=True)

class GitHubPullRequest(db.Model):
    __tablename__ = 'github_pull_requests'
    
    id = db.Column(db.Integer, primary_key=True)
    pr_number = db.Column(db.Integer, nullable=False)
    repository_id = db.Column(db.Integer, db.ForeignKey('github_repositories.id'), nullable=False)
    title = db.Column(db.String(500), nullable=False)
    author = db.Column(db.String(255), nullable=False)
    state = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False)
    updated_at = db.Column(db.DateTime, nullable=False)
    closed_at = db.Column(db.DateTime)
    merged_at = db.Column(db.DateTime)
    
    # PR metrics
    additions = db.Column(db.Integer)
    deletions = db.Column(db.Integer)
    changed_files = db.Column(db.Integer)
    review_count = db.Column(db.Integer)
    review_time_hours = db.Column(db.Float)
    size_category = db.Column(db.String(50))  # Small, Medium, Large
    
    # Relationships
    reviews = db.relationship('GitHubPRReview', backref='pull_request', lazy=True)
    commits = db.relationship('GitHubCommit', backref='pull_request', lazy=True)

class GitHubPRReview(db.Model):
    __tablename__ = 'github_pr_reviews'
    
    id = db.Column(db.Integer, primary_key=True)
    pr_id = db.Column(db.Integer, db.ForeignKey('github_pull_requests.id'), nullable=False)
    reviewer = db.Column(db.String(255), nullable=False)
    state = db.Column(db.String(50), nullable=False)  # APPROVED, CHANGES_REQUESTED, COMMENTED
    submitted_at = db.Column(db.DateTime, nullable=False)
    body = db.Column(db.Text)

class GitHubCommit(db.Model):
    __tablename__ = 'github_commits'
    
    id = db.Column(db.Integer, primary_key=True)
    sha = db.Column(db.String(40), nullable=False, unique=True)
    repository_id = db.Column(db.Integer, db.ForeignKey('github_repositories.id'), nullable=False)
    pr_id = db.Column(db.Integer, db.ForeignKey('github_pull_requests.id'))
    author = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)
    committed_at = db.Column(db.DateTime, nullable=False)
    
    # Commit metrics
    additions = db.Column(db.Integer)
    deletions = db.Column(db.Integer)
    changed_files = db.Column(db.Integer)
    
    # Relationships
    file_changes = db.relationship('GitHubFileChange', backref='commit', lazy=True)

class GitHubFileChange(db.Model):
    __tablename__ = 'github_file_changes'
    
    id = db.Column(db.Integer, primary_key=True)
    repository_id = db.Column(db.Integer, db.ForeignKey('github_repositories.id'), nullable=False)
    commit_id = db.Column(db.Integer, db.ForeignKey('github_commits.id'), nullable=False)
    filename = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(50), nullable=False)  # added, modified, removed
    additions = db.Column(db.Integer)
    deletions = db.Column(db.Integer)
    changes = db.Column(db.Integer)
    language = db.Column(db.String(100))
    complexity = db.Column(db.Float)

class GitHubContributor(db.Model):
    __tablename__ = 'github_contributors'
    
    id = db.Column(db.Integer, primary_key=True)
    repository_id = db.Column(db.Integer, db.ForeignKey('github_repositories.id'), nullable=False)
    username = db.Column(db.String(255), nullable=False)
    contributions = db.Column(db.Integer, default=0)
    last_contribution = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    
    # Contributor metrics
    total_commits = db.Column(db.Integer, default=0)
    total_prs = db.Column(db.Integer, default=0)
    total_reviews = db.Column(db.Integer, default=0)
    total_additions = db.Column(db.Integer, default=0)
    total_deletions = db.Column(db.Integer, default=0)

class GitHubMetricsSnapshot(db.Model):
    __tablename__ = 'github_metrics_snapshots'
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    repository_id = db.Column(db.Integer, db.ForeignKey('github_repositories.id'), nullable=False)
    snapshot_date = db.Column(db.DateTime, nullable=False)
    
    # PR metrics
    total_prs = db.Column(db.Integer, default=0)
    approved_prs = db.Column(db.Integer)
    rejected_prs = db.Column(db.Integer)
    developer_prs = db.Column(db.Integer)
    avg_review_time = db.Column(db.Float)
    avg_reviewers = db.Column(db.Float)
    small_prs = db.Column(db.Integer)
    medium_prs = db.Column(db.Integer)
    large_prs = db.Column(db.Integer)
    prs_with_review = db.Column(db.Integer)
    prs_without_review = db.Column(db.Integer)
    
    # Commit metrics
    total_commits = db.Column(db.Integer, default=0)
    developer_commits = db.Column(db.Integer)
    total_additions = db.Column(db.Integer)
    total_deletions = db.Column(db.Integer)
    
    # Contributor metrics
    total_contributors = db.Column(db.Integer, default=0)
    active_contributors = db.Column(db.Integer)
    
    # Code quality metrics
    total_lines = db.Column(db.Integer)
    languages = db.Column(ARRAY(db.String))
    complexity_score = db.Column(db.Float)
    tracked_files = db.Column(db.Integer)
    large_files = db.Column(db.Integer)
    
    # Indexes for efficient querying
    __table_args__ = (
        db.Index('idx_repo_snapshot_date', 'repository_id', 'snapshot_date'),
    )

    team = db.relationship('Team', backref='github_metrics_snapshots', lazy=True)
    repository = db.relationship('GitHubRepository', backref='github_metrics_snapshots', lazy=True) 