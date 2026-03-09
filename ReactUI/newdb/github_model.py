"""
Database Models for Performance Insights Dashboard

This module defines the SQLAlchemy database models for the Performance Insights Dashboard,
a comprehensive team performance analytics platform that integrates with GitHub, Jira, 
and SonarCube to provide actionable insights on software development teams.

Architecture:
- PostgreSQL-only architecture (migrated from dual PostgreSQL+MongoDB)
- Supports time-series metrics storage with JSONB for flexible data structures
- Team-based multi-tenancy with role-based access control
- Audit trail for batch operations and data refresh tracking

Models:
- Team: Core organizational unit for grouping members and metrics
- TeamMember: Individual developers with cost and skill tracking
- Configuration: Tool integration settings (GitHub, Jira, SonarCube)
- Repository: Code repository tracking and selection
- Metric: Legacy metrics storage (deprecated in favor of MetricEnhanced)
- MetricEnhanced: Modern JSONB-based metrics with advanced querying
- DataRefresh: Tracks data synchronization status across tools
- BatchJobAudit: Audit trail for automated batch operations
- BatchJobConfig: Configuration for scheduled batch jobs

Author: Performance Insights Team
Version: 2.0 (PostgreSQL-only)
Last Updated: June 2025
"""

from datetime import datetime
from database_new import db

class Team(db.Model):
    """
    Core organizational model representing a development team.
    
    Teams are the primary organizational unit in the system, serving as containers
    for team members, repositories, configurations, and metrics. Each team operates
    as an isolated tenant with its own data and settings.
    
    Attributes:
        id (int): Primary key, auto-incrementing team identifier
        name (str): Human-readable team name, must be unique across system
        created_at (datetime): Timestamp when team was created
        updated_at (datetime): Timestamp of last modification
        
    Relationships:
        members (List[TeamMember]): Team members with cascading delete
        configurations (List[Configuration]): Tool integration settings
        repositories (List[Repository]): Associated code repositories
        metrics (List[Metric]): Legacy metrics (deprecated)
        enhanced_metrics (List[MetricEnhanced]): Modern JSONB metrics
        data_refreshes (List[DataRefresh]): Data sync status tracking
        batch_audits (List[BatchJobAudit]): Batch operation audit logs
        
    Business Rules:
        - Team names must be unique system-wide
        - Deleting a team cascades to all related data
        - Teams can have 0-N members, repositories, and configurations
        - At least one configuration required for data collection
        
    Usage:
        team = Team(name="Frontend Team")
        db.session.add(team)
        db.session.commit()
    """
    __tablename__ = 'teams'
    
    # Primary identifier
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique team identifier")
    
    # Core attributes
    name = db.Column(db.String(100), nullable=False, unique=True,
                     comment="Team name, must be unique across system")
    
    # Audit timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                          comment="Team creation timestamp")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, 
                          onupdate=datetime.utcnow, nullable=False,
                          comment="Last modification timestamp")
    
    # Relationships with cascade delete for data isolation
    members = db.relationship('TeamMember', backref='team', lazy=True, 
                             cascade='all, delete-orphan',
                             doc="Team members with skills and cost data")
    
    configurations = db.relationship('Configuration', backref='team', lazy=True,
                                   cascade='all, delete-orphan',
                                   doc="Tool integration configurations")
    
    repositories = db.relationship('Repository', backref='team', lazy=True,
                                 cascade='all, delete-orphan',
                                 doc="Associated code repositories")
    
    metrics = db.relationship('Metric', backref='team', lazy=True,
                            cascade='all, delete-orphan',
                            doc="Legacy metrics storage (deprecated)")
    
    enhanced_metrics = db.relationship('MetricEnhanced', backref='team', lazy=True,
                                     cascade='all, delete-orphan',
                                     doc="Modern JSONB-based metrics")
    
    data_refreshes = db.relationship('DataRefresh', backref='team', lazy=True,
                                   cascade='all, delete-orphan',
                                   doc="Data synchronization status tracking")
    
    batch_audits = db.relationship('BatchJobAudit', backref='team', lazy=True,
                                 cascade='all, delete-orphan',
                                 doc="Batch operation audit trail")
    
    def __repr__(self):
        """String representation for debugging and logging."""
        return f'<Team {self.id}: {self.name}>'
    
    def to_dict(self):
        """
        Convert team to dictionary for API responses.
        
        Returns:
            dict: Team data with metadata and relationship counts
        """
        return {
            'id': self.id,
            'name': self.name,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'member_count': len(self.members),
            'repository_count': len(self.repositories),
            'configuration_count': len(self.configurations)
        }

class TeamMember(db.Model):
    """
    Individual team member model with skill and cost tracking.
    
    Represents developers within a team, storing their technical skills,
    experience level (band), and cost information for project estimation
    and resource planning.
    
    Attributes:
        id (int): Primary key, unique member identifier
        team_id (int): Foreign key to parent team
        name (str): Developer's full name
        technology (str): Primary technology/skill (e.g., "Java", "React")
        band (str): Experience level (e.g., "Junior", "Senior", "Lead")
        cost_per_hour (decimal): Hourly cost for project estimation
        created_at (datetime): Member addition timestamp
        
    Business Rules:
        - Members belong to exactly one team
        - Names don't need to be unique (different teams can have same names)
        - Technology and band are free-text for flexibility
        - Cost per hour used for project cost estimation
        
    Usage:
        member = TeamMember(
            team_id=1,
            name="John Doe", 
            technology="Python",
            band="Senior",
            cost_per_hour=75.00
        )
    """
    __tablename__ = 'team_members'
    
    # Primary identifier and foreign key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique member identifier")
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False,
                       comment="Reference to parent team")
    
    # Member profile information
    name = db.Column(db.String(100), nullable=False,
                    comment="Developer's full name")
    technology = db.Column(db.String(50), nullable=False,
                          comment="Primary technology/programming language")
    band = db.Column(db.String(20), nullable=False,
                    comment="Experience level (Junior/Mid/Senior/Lead)")
    cost_per_hour = db.Column(db.Numeric(10, 2), nullable=False,
                             comment="Hourly rate for cost estimation")
    
    # Audit timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                          comment="Member addition timestamp")
    
    def __repr__(self):
        """String representation for debugging."""
        return f'<TeamMember {self.id}: {self.name} ({self.technology})>'
    
    def to_dict(self):
        """
        Convert member to dictionary for API responses.
        
        Returns:
            dict: Member data with cost and skill information
        """
        return {
            'id': self.id,
            'team_id': self.team_id,
            'name': self.name,
            'technology': self.technology,
            'band': self.band,
            'cost_per_hour': float(self.cost_per_hour) if self.cost_per_hour else 0.0,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Configuration(db.Model):
    """
    Tool integration configuration model.
    
    Stores connection settings and credentials for external tools like
    GitHub, Jira, and SonarCube. Each team can have multiple tool 
    configurations for comprehensive data collection.
    
    Attributes:
        id (int): Primary key, unique configuration identifier
        team_id (int): Foreign key to parent team
        tool_name (str): Tool identifier ('github', 'jira', 'sonar')
        url (str): Tool base URL or API endpoint
        api_token (str): Authentication token or API key
        created_at (datetime): Configuration creation timestamp
        updated_at (datetime): Last modification timestamp
        
    Security:
        - API tokens stored in plain text (consider encryption for production)
        - Access restricted to team members only
        - Tokens should have minimal required permissions
        
    Supported Tools:
        - github: GitHub Enterprise or GitHub.com
        - jira: Atlassian Jira Cloud or Server
        - sonar: SonarQube or SonarCloud
        
    Usage:
        config = Configuration(
            team_id=1,
            tool_name='github',
            url='https://api.github.com',
            api_token='ghp_xxx...'
        )
    """
    __tablename__ = 'configurations'
    
    # Primary identifier and foreign key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique configuration identifier")
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False,
                       comment="Reference to parent team")
    
    # Tool identification and connection details
    tool_name = db.Column(db.String(50), nullable=False,
                         comment="Tool identifier (github/jira/sonar)")
    url = db.Column(db.String(500), nullable=False,
                   comment="Tool base URL or API endpoint")
    username = db.Column(db.String(100))
    api_token = db.Column(db.Text,
                         comment="Authentication token or API key")
    project_key = db.Column(db.String(100))
    # Audit timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                          comment="Configuration creation timestamp")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, 
                          onupdate=datetime.utcnow, nullable=False,
                          comment="Last modification timestamp")
    
    def __repr__(self):
        """String representation for debugging (masks token)."""
        token_preview = f"{self.api_token[:10]}..." if self.api_token else "None"
        return f'<Configuration {self.id}: {self.tool_name} - {token_preview}>'
    
    def to_dict(self, include_token=False):
        """
        Convert configuration to dictionary for API responses.
        
        Args:
            include_token (bool): Whether to include API token (security risk)
            
        Returns:
            dict: Configuration data with optional token masking
        """
        data = {
            'id': self.id,
            'team_id': self.team_id,
            'tool_name': self.tool_name,
            'url': self.url,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_token:
            data['api_token'] = self.api_token
        else:
            # Mask token for security
            data['api_token'] = f"{self.api_token[:10]}..." if self.api_token else None
            
        return data

class Repository(db.Model):
    """
    Code repository tracking model.
    
    Tracks code repositories associated with teams, including selection
    status for metrics collection. Supports various repository platforms
    through URL-based identification.
    
    Attributes:
        id (int): Primary key, unique repository identifier
        team_id (int): Foreign key to parent team
        name (str): Repository name (e.g., "my-app")
        url (str): Full repository URL
        selected (bool): Whether to include in metrics collection
        created_at (datetime): Repository addition timestamp
        
    Business Rules:
        - Repositories belong to exactly one team
        - URL should be accessible with team's configured credentials
        - Only selected repositories are included in metrics collection
        - Name extracted from URL or manually entered
        
    Metrics Collection:
        - GitHub: Pull requests, commits, contributors, code statistics
        - Repository must be accessible with configured API token
        - Selection status controls inclusion in batch jobs
        
    Usage:
        repo = Repository(
            team_id=1,
            name="frontend-app",
            url="https://github.com/company/frontend-app",
            selected=True
        )
    """
    __tablename__ = 'repositories'
    
    # Primary identifier and foreign key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique repository identifier")
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id', ondelete='CASCADE'), nullable=False,
                       comment="Reference to parent team")
    
    # Repository identification
    name = db.Column(db.String(100), nullable=False,
                    comment="Repository name")
    url = db.Column(db.String(500), nullable=False,
                   comment="Full repository URL")
    
    # Selection control for metrics collection
    selected = db.Column(db.Boolean, default=False, nullable=False,
                        comment="Include in metrics collection")
    
    # Audit timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                          comment="Repository addition timestamp")
    
    # Relationships with cascade delete
    pull_requests = db.relationship('GitHubPullRequest', backref='repository', cascade='all, delete-orphan')
    commits = db.relationship('GitHubCommit', backref='repository', cascade='all, delete-orphan')
    languages = db.relationship('GitHubLanguage', backref='repository', cascade='all, delete-orphan')
    team_member_activities = db.relationship('GitHubTeamMemberActivity', backref='repository', cascade='all, delete-orphan')
    
    def __repr__(self):
        """String representation for debugging."""
        status = "✓" if self.selected else "✗"
        return f'<Repository {self.id}: {self.name} {status}>'
    
    def to_dict(self):
        """
        Convert repository to dictionary for API responses.
        
        Returns:
            dict: Repository data with selection status
        """
        return {
            'id': self.id,
            'team_id': self.team_id,
            'name': self.name,
            'url': self.url,
            'selected': self.selected,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Metric(db.Model):
    """
    Legacy metrics storage model (DEPRECATED).
    
    Original metrics storage using individual columns for each data point.
    Replaced by MetricEnhanced model with JSONB for better flexibility
    and performance. Maintained for backward compatibility.
    
    Attributes:
        id (int): Primary key, unique metric identifier
        team_id (int): Foreign key to parent team
        source (str): Data source ('github', 'jira', 'sonar')
        metric_type (str): Type of metric (e.g., 'commits', 'pull_requests')
        metric_name (str): Specific metric name (e.g., 'repo1_commits')
        value (str): JSON-encoded metric value
        timestamp (datetime): Metric collection timestamp
        
    Migration Notes:
        - New code should use MetricEnhanced model
        - This model exists for backward compatibility
        - Data migration to MetricEnhanced recommended
        - Will be removed in future version
        
    Usage (DEPRECATED):
        # Use MetricEnhanced instead
        metric = Metric(
            team_id=1,
            source='github',
            metric_type='commits',
            metric_name='repo1_commits',
            value='{"total": 150, "by_author": {...}}'
        )
    """
    __tablename__ = 'metrics'
    
    # Primary identifier and foreign key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique metric identifier")
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False,
                       comment="Reference to parent team")
    
    # Metric classification
    source = db.Column(db.String(50), nullable=False,
                      comment="Data source (github/jira/sonar)")
    metric_type = db.Column(db.String(100), nullable=False,
                           comment="Type of metric being stored")
    metric_name = db.Column(db.String(200), nullable=False,
                           comment="Specific metric identifier")
    
    # Data storage (JSON string - inefficient)
    value = db.Column(db.Text,
                     comment="JSON-encoded metric data")
    
    # Audit timestamp
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                         comment="Metric collection timestamp")

    def __repr__(self):
        """String representation for debugging."""
        return f'<Metric {self.id}: {self.source}.{self.metric_type}>'

class MetricEnhanced(db.Model):
    """
    Modern JSONB-based metrics storage model.
    
    Advanced metrics storage using PostgreSQL JSONB for flexible schema,
    efficient querying, and better performance. Supports complex time-series
    data with rich metadata and advanced analytics.
    
    Attributes:
        id (int): Primary key, unique metric identifier
        team_id (int): Foreign key to parent team
        source (str): Data source tool identifier
        metric_type (str): Category of metric
        metric_name (str): Specific metric identifier
        value (dict): JSONB data with actual metric values
        metric_metadata (dict): JSONB metadata (tags, context, etc.)
        timestamp (datetime): Metric collection timestamp
        created_at (datetime): Record creation timestamp
        
    JSONB Advantages:
        - Efficient storage and indexing
        - Complex queries with JSON operators
        - Schema flexibility without performance penalty
        - Native PostgreSQL support
        
    Indexing:
        - B-tree indexes on team_id, source, metric_type
        - GIN index on value JSONB for complex queries
        - Composite indexes for common query patterns
        
    Usage:
        metric = MetricEnhanced(
            team_id=1,
            source='github',
            metric_type='commits',
            metric_name='repo1_commits',
            value={
                'total_commits': 150,
                'by_author': {'john': 75, 'jane': 75},
                'by_date': {...}
            },
            metric_metadata={
                'repository': 'repo1',
                'collection_method': 'api',
                'api_version': 'v3'
            }
        )
    """
    __tablename__ = 'metrics_enhanced'
    
    # Primary identifier and foreign key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique metric identifier")
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False,
                       comment="Reference to parent team")
    
    # Metric classification
    source = db.Column(db.String(50), nullable=False,
                      comment="Data source tool (github/jira/sonar)")
    metric_type = db.Column(db.String(100), nullable=False,
                           comment="Category of metric (commits/issues/coverage)")
    metric_name = db.Column(db.String(200), nullable=False,
                           comment="Specific metric identifier")
    
    # JSONB data storage for maximum flexibility
    value = db.Column(db.JSON, nullable=False,
                     comment="JSONB metric data with efficient querying")
    metric_metadata = db.Column(db.JSON,
                               comment="JSONB metadata (tags, context, collection info)")
    
    # Audit timestamps
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                         comment="Metric collection/update timestamp")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                          comment="Record creation timestamp")
    
    def __repr__(self):
        """String representation for debugging."""
        return f'<MetricEnhanced {self.id}: {self.source}.{self.metric_type}>'
    
    def to_dict(self):
        """
        Convert metric to dictionary for API responses.
        
        Returns:
            dict: Complete metric data including JSONB fields
        """
        return {
            'id': self.id,
            'team_id': self.team_id,
            'source': self.source,
            'metric_type': self.metric_type,
            'metric_name': self.metric_name,
            'value': self.value,
            'metadata': self.metric_metadata,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class DataRefresh(db.Model):
    """
    Data synchronization status tracking model.
    
    Tracks the last successful data refresh from each external tool,
    enabling status monitoring, refresh scheduling, and data freshness
    validation across the platform.
    
    Attributes:
        id (int): Primary key, unique refresh record identifier
        team_id (int): Foreign key to parent team
        source (str): Tool that was refreshed
        last_updated (datetime): Timestamp of last successful refresh
        status (str): Current refresh status
        error_message (str): Error details if refresh failed
        records_processed (int): Number of records updated
        
    Status Values:
        - 'success': Refresh completed successfully
        - 'in_progress': Refresh currently running
        - 'failed': Refresh failed with errors
        - 'pending': Refresh scheduled but not started
        
    Business Rules:
        - One record per team per source tool
        - Updated after each successful data collection
        - Used to determine when refresh is needed
        - Error messages help with troubleshooting
        
    Usage:
        refresh = DataRefresh(
            team_id=1,
            source='github',
            last_updated=datetime.utcnow(),
            status='success',
            records_processed=25
        )
    """
    __tablename__ = 'data_refreshes'
    
    # Primary identifier and foreign key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique refresh record identifier")
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False,
                       comment="Reference to parent team")
    
    # Refresh identification and status
    source = db.Column(db.String(50), nullable=False,
                      comment="Tool that was refreshed")
    last_updated = db.Column(db.DateTime, nullable=False,
                           comment="Timestamp of last successful refresh")
    status = db.Column(db.String(20), default='pending', nullable=False,
                      comment="Current refresh status")
    
    # Error tracking and metrics
    error_message = db.Column(db.Text,
                             comment="Error details if refresh failed")
    records_processed = db.Column(db.Integer, default=0,
                                 comment="Number of records updated in last refresh")
    
    def __repr__(self):
        """String representation for debugging."""
        return f'<DataRefresh {self.id}: {self.source} - {self.status}>'
    
    def to_dict(self):
        """
        Convert refresh status to dictionary for API responses.
        
        Returns:
            dict: Refresh status with timing and error information
        """
        return {
            'id': self.id,
            'team_id': self.team_id,
            'source': self.source,
            'last_updated': self.last_updated.isoformat() if self.last_updated else None,
            'status': self.status,
            'error_message': self.error_message,
            'records_processed': self.records_processed
        }

class BatchJobAudit(db.Model):
    """
    Batch operation audit trail model.
    
    Provides comprehensive logging and audit trail for automated batch
    operations like scheduled data collection, cleanup jobs, and
    maintenance tasks. Essential for monitoring and troubleshooting.
    
    Attributes:
        id (int): Primary key, unique audit record identifier
        team_id (int): Foreign key to parent team (nullable for system jobs)
        job_type (str): Type of batch operation
        start_time (datetime): Job start timestamp
        end_time (datetime): Job completion timestamp
        status (str): Final job status
        records_processed (int): Number of records affected
        error_message (str): Detailed error information
        job_metadata (dict): JSONB additional job context
        
    Job Types:
        - 'metrics_fetch': Regular data collection from tools
        - 'cleanup': Data cleanup and maintenance
        - 'migration': Data migration operations
        - 'backup': Backup operations
        - 'sync': Data synchronization tasks
        
    Status Values:
        - 'running': Job currently executing
        - 'completed': Job finished successfully
        - 'failed': Job failed with errors
        - 'cancelled': Job was cancelled
        - 'timeout': Job exceeded time limit
        
    Usage:
        audit = BatchJobAudit(
            team_id=1,
            job_type='metrics_fetch',
            start_time=datetime.utcnow(),
            status='running'
        )
    """
    __tablename__ = 'batch_job_audit'
    
    # Primary identifier and optional foreign key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique audit record identifier")
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'),
                       comment="Reference to parent team (null for system jobs)")
    
    # Job identification and timing
    job_type = db.Column(db.String(50), nullable=False,
                        comment="Type of batch operation")
    start_time = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                          comment="Job start timestamp")
    end_time = db.Column(db.DateTime,
                        comment="Job completion timestamp")
    
    # Job outcome and metrics
    status = db.Column(db.String(20), default='running', nullable=False,
                      comment="Final job status")
    records_processed = db.Column(db.Integer, default=0,
                                 comment="Number of records affected")
    error_message = db.Column(db.Text,
                             comment="Detailed error information")
    
    # Additional context as JSONB
    job_metadata = db.Column(db.JSON,
                            comment="JSONB additional job context and parameters")
    
    def __repr__(self):
        """String representation for debugging."""
        duration = ""
        if self.end_time and self.start_time:
            duration = f" ({(self.end_time - self.start_time).total_seconds()}s)"
        return f'<BatchJobAudit {self.id}: {self.job_type} - {self.status}{duration}>'
    
    def to_dict(self):
        """
        Convert audit record to dictionary for API responses.
        
        Returns:
            dict: Complete audit information with timing and metrics
        """
        duration = None
        if self.end_time and self.start_time:
            duration = (self.end_time - self.start_time).total_seconds()
            
        return {
            'id': self.id,
            'team_id': self.team_id,
            'job_type': self.job_type,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'duration_seconds': duration,
            'status': self.status,
            'records_processed': self.records_processed,
            'error_message': self.error_message,
            'metadata': self.job_metadata
        }

class BatchJobConfig(db.Model):
    """
    Batch job configuration model.
    
    Stores system-wide configuration for automated batch operations,
    including scheduling parameters, timeouts, and feature flags.
    Enables runtime configuration changes without code deployment.
    
    Attributes:
        id (int): Primary key, unique configuration identifier
        key (str): Configuration parameter name
        value (str): Configuration parameter value
        description (str): Human-readable parameter description
        created_at (datetime): Configuration creation timestamp
        updated_at (datetime): Last modification timestamp
        
    Common Configuration Keys:
        - 'metrics_fetch_interval_hours': How often to collect metrics
        - 'metrics_fetch_enabled': Enable/disable automatic collection
        - 'cleanup_retention_days': How long to keep old data
        - 'batch_timeout_minutes': Maximum job execution time
        - 'concurrent_jobs_limit': Maximum parallel jobs
        
    Usage:
        config = BatchJobConfig(
            key='metrics_fetch_interval_hours',
            value='24',
            description='Hours between automatic metrics collection'
        )
        
    Query Examples:
        # Get specific config
        interval = BatchJobConfig.query.filter_by(
            key='metrics_fetch_interval_hours'
        ).first()
        
        # Get all enabled features
        enabled_features = BatchJobConfig.query.filter(
            BatchJobConfig.key.like('%_enabled'),
            BatchJobConfig.value == 'true'
        ).all()
    """
    __tablename__ = 'batch_job_config'
    
    # Primary identifier
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique configuration identifier")
    
    # Configuration key-value pair
    key = db.Column(db.String(100), nullable=False, unique=True,
                   comment="Configuration parameter name")
    value = db.Column(db.Text, nullable=False,
                     comment="Configuration parameter value")
    description = db.Column(db.Text,
                           comment="Human-readable parameter description")
    
    # Audit timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                          comment="Configuration creation timestamp")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, 
                          onupdate=datetime.utcnow, nullable=False,
                          comment="Last modification timestamp")

    def __repr__(self):
        """String representation for debugging."""
        return f'<BatchJobConfig {self.key}: {self.value}>'
    
    def to_dict(self):
        """
        Convert configuration to dictionary for API responses.
        
        Returns:
            dict: Configuration data with timestamps
        """
        return {
            'id': self.id,
            'key': self.key,
            'value': self.value,
            'description': self.description,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def get_value(cls, key, default=None):
        """
        Get configuration value by key with optional default.
        
        Args:
            key (str): Configuration parameter name
            default: Default value if key not found
            
        Returns:
            str: Configuration value or default
        """
        config = cls.query.filter_by(key=key).first()
        return config.value if config else default
    
    @classmethod
    def set_value(cls, key, value, description=None):
        """
        Set or update configuration value.
        
        Args:
            key (str): Configuration parameter name
            value (str): New parameter value
            description (str): Optional parameter description
            
        Returns:
            BatchJobConfig: Updated configuration record
        """
        config = cls.query.filter_by(key=key).first()
        if config:
            config.value = value
            config.updated_at = datetime.utcnow()
            if description:
                config.description = description
        else:
            config = cls(key=key, value=value, description=description)
            db.session.add(config)
        
        db.session.commit()
        return config

# =============================
# GitHub-Specific Metrics Models
# =============================

class GitHubCommit(db.Model):
    """
    Stores individual commit events from GitHub repositories.
    """
    __tablename__ = 'github_commits'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    repo_id = db.Column(db.Integer, db.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False)
    sha = db.Column(db.String(100), nullable=False)
    author_name = db.Column(db.String(255))
    author_email = db.Column(db.String(255))
    commit_date = db.Column(db.DateTime, nullable=False)
    message = db.Column(db.Text)
    additions = db.Column(db.Integer)
    deletions = db.Column(db.Integer)
    total_changes = db.Column(db.Integer)
    batch_id = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    __table_args__ = (
        db.UniqueConstraint('repo_id', 'sha', name='uq_github_commit_repo_sha'),
        db.Index('ix_github_commit_repo_date', 'repo_id', 'commit_date'),
        db.Index('ix_github_commit_author', 'author_name'),
    )

class GitHubPullRequest(db.Model):
    """
    Stores pull request events from GitHub repositories.
    """
    __tablename__ = 'github_pull_requests'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    repo_id = db.Column(db.Integer, db.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False)
    pr_number = db.Column(db.Integer, nullable=False)
    title = db.Column(db.Text)
    state = db.Column(db.String(50))
    created_at = db.Column(db.DateTime)
    updated_at = db.Column(db.DateTime)
    closed_at = db.Column(db.DateTime)
    merged_at = db.Column(db.DateTime)
    author_name = db.Column(db.String(255))
    batch_id = db.Column(db.String(100), nullable=False)
    record_created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    record_updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationship with cascade delete
    reviews = db.relationship('GitHubPullRequestReview', backref='pull_request', cascade='all, delete-orphan')
    
    __table_args__ = (
        db.UniqueConstraint('repo_id', 'pr_number', name='uq_github_pr_repo_number'),
        db.Index('ix_github_pr_repo_state', 'repo_id', 'state'),
        db.Index('ix_github_pr_dates', 'created_at', 'updated_at', 'closed_at', 'merged_at'),
    )

class GitHubPullRequestReview(db.Model):
    """
    Stores reviews for pull requests from GitHub.
    """
    __tablename__ = 'github_pr_reviews'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    pr_id = db.Column(db.Integer, db.ForeignKey('github_pull_requests.id', ondelete='CASCADE'), nullable=False)
    reviewer_name = db.Column(db.String(255))
    state = db.Column(db.String(50))
    submitted_at = db.Column(db.DateTime)
    batch_id = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    __table_args__ = (
        db.UniqueConstraint('pr_id', 'reviewer_name', 'submitted_at', name='uq_github_review_pr_reviewer_time'),
        db.Index('ix_github_review_pr', 'pr_id', 'submitted_at'),
    )

class GitHubLanguage(db.Model):
    """
    Stores language usage statistics for GitHub repositories.
    """
    __tablename__ = 'github_languages'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    repo_id = db.Column(db.Integer, db.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False)
    language_name = db.Column(db.String(100), nullable=False)
    bytes_of_code = db.Column(db.BigInteger)
    percentage = db.Column(db.Numeric(5,2))
    batch_id = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    __table_args__ = (
        db.UniqueConstraint('repo_id', 'language_name', 'batch_id', name='uq_github_language_repo_lang_batch'),
        db.Index('ix_github_language_repo', 'repo_id'),
    )

class GitHubTeamMemberActivity(db.Model):
    """
    Stores team member activity in GitHub repositories.
    """
    __tablename__ = 'github_team_member_activities'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id', ondelete='CASCADE'), nullable=False)
    repo_id = db.Column(db.Integer, db.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False)
    member_name = db.Column(db.String(255), nullable=False)
    activity_type = db.Column(db.String(50), nullable=False)
    activity_date = db.Column(db.DateTime, nullable=False)
    batch_id = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    __table_args__ = (
        db.UniqueConstraint('team_id', 'repo_id', 'member_name', 'activity_type', 'activity_date', 'batch_id',
                           name='uq_github_activity_team_repo_member_type_date_batch'),
        db.Index('ix_github_activity_team_member', 'team_id', 'member_name'),
        db.Index('ix_github_activity_repo', 'repo_id'),
    )

# =============================
# GitHub Events Model
# =============================

class GitHubEvent(db.Model):
    """
    GitHub Events table for storing event-based data with proper event dates.
    
    This table stores GitHub events with their actual event dates, enabling
    accurate filtering and metrics calculation based on when events actually
    occurred rather than when they were collected.
    
    Attributes:
        id (int): Primary key, unique event identifier
        team_id (int): Foreign key to parent team
        repo_id (int): Foreign key to repository
        event_type (str): Type of event ('commit', 'pull_request', 'review', 'language')
        event_id (str): GitHub ID (SHA, PR number, etc.)
        event_date (datetime): When the event actually occurred
        event_data (dict): Full event data as JSON
        batch_id (str): Batch identifier for tracking
        created_at (datetime): Record creation timestamp
        updated_at (datetime): Last modification timestamp
        
    Event Types:
        - 'commit': Git commit events
        - 'pull_request': Pull request events
        - 'review': PR review events
        - 'language': Repository language statistics
        
    Business Rules:
        - Events belong to exactly one team and repository
        - Event dates represent when events actually occurred
        - Event data stored as JSON for flexibility
        - Batch ID used for tracking data collection runs
        
    Usage:
        event = GitHubEvent(
            team_id=1,
            repo_id=1,
            event_type='commit',
            event_id='abc123',
            event_date=datetime.utcnow(),
            event_data={'sha': 'abc123', 'message': 'Fix bug'},
            batch_id='manual_20250101'
        )
    """
    __tablename__ = 'github_events'
    
    # Primary identifier and foreign keys
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique event identifier")
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id', ondelete='CASCADE'), nullable=False,
                       comment="Reference to parent team")
    repo_id = db.Column(db.Integer, db.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False,
                       comment="Reference to repository")
    
    # Event identification and data
    event_type = db.Column(db.String(50), nullable=False,
                          comment="Type of event (commit/pull_request/review/language)")
    event_id = db.Column(db.String(100), nullable=False,
                        comment="GitHub ID (SHA, PR number, etc.)")
    event_date = db.Column(db.DateTime, nullable=False,
                          comment="When the event actually occurred")
    event_data = db.Column(db.JSON, nullable=False,
                          comment="Full event data as JSON")
    batch_id = db.Column(db.String(100), nullable=False,
                        comment="Batch identifier for tracking")
    
    # Audit timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                          comment="Record creation timestamp")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False,
                          comment="Last modification timestamp")
    
    # Database constraints and indexes
    __table_args__ = (
        db.Index('idx_github_events_team_repo_date', 'team_id', 'repo_id', 'event_date'),
        db.Index('idx_github_events_type_date', 'event_type', 'event_date'),
        db.Index('idx_github_events_batch', 'batch_id'),
        db.UniqueConstraint('repo_id', 'event_type', 'event_id', 'batch_id', 
                           name='uq_github_event_repo_type_id_batch'),
    )
    
    def __repr__(self):
        """String representation for debugging."""
        return f'<GitHubEvent {self.id}: {self.event_type} on {self.event_date}>'
    
    def to_dict(self):
        """
        Convert event to dictionary for API responses.
        
        Returns:
            dict: Event data with metadata
        """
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