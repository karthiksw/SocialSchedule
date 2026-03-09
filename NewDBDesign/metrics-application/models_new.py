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
        description (str): Team description
        created_at (datetime): Timestamp when team was created
        updated_at (datetime): Timestamp of last modification
        
    Relationships:
        members (List[TeamMember]): Team members with cascading delete
        configurations (List[Configuration]): Tool integration settings
        repositories (List[Repository]): Associated code repositories
        metrics (List[Metric]): Legacy metrics (deprecated)
        enhanced_metrics (List[MetricEnhanced]): Modern JSONB metrics
        data_refreshes (List[DataRefresh]): Data sync status tracking
        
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
    name = db.Column(db.String(255), nullable=False, unique=True,
                     comment="Team name, must be unique across system")
    description = db.Column(db.Text, comment="Team description")
    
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
            'description': self.description,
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
        email (str): Developer's email
        role (str): Developer's role in the team
        created_at (datetime): Member addition timestamp
        updated_at (datetime): Member modification timestamp
        
    Business Rules:
        - Members belong to exactly one team
        - Names don't need to be unique (different teams can have same names)
        - Email is required for communication
        - Role is free-text for flexibility
        - Cost per hour used for project cost estimation
        
    Usage:
        member = TeamMember(
            team_id=1,
            name="John Doe", 
            email="john.doe@example.com",
            role="Developer"
        )
    """
    __tablename__ = 'team_members'
    
    # Primary identifier and foreign key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique member identifier")
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False,
                       comment="Reference to parent team")
    
    # Member profile information
    name = db.Column(db.String(255), nullable=False,
                    comment="Developer's full name")
    email = db.Column(db.String(255), nullable=False,
                     comment="Developer's email")
    role = db.Column(db.String(100), comment="Developer's role in the team")
    
    # Audit timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                          comment="Member addition timestamp")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, 
                          onupdate=datetime.utcnow, nullable=False,
                          comment="Member modification timestamp")
    
    def __repr__(self):
        """String representation for debugging."""
        return f'<TeamMember {self.id}: {self.name} ({self.role})>'
    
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
            'email': self.email,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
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
        config_data (dict): JSON-encoded configuration data
        is_active (bool): Whether the configuration is active
        created_at (datetime): Configuration creation timestamp
        updated_at (datetime): Last modification timestamp
        
    Security:
        - Configuration data stored in plain text (consider encryption for production)
        - Access restricted to team members only
        - Configuration data should be minimal and secure
        
    Supported Tools:
        - github: GitHub Enterprise or GitHub.com
        - jira: Atlassian Jira Cloud or Server
        - sonar: SonarQube or SonarCloud
        
    Usage:
        config = Configuration(
            team_id=1,
            tool_name='github',
            config_data={
                'url': 'https://api.github.com',
                'api_token': 'ghp_xxx...'
            },
            is_active=True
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
    
    
    # Active status
    is_active = db.Column(db.Boolean, default=True,
                          comment="Whether the configuration is active")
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
        """String representation for debugging (masks sensitive data)."""
        return f'<Configuration {self.id}: {self.tool_name}>'
    
    def to_dict(self, include_sensitive_data=False):
        """
        Convert configuration to dictionary for API responses.
        
        Args:
            include_sensitive_data (bool): Whether to include sensitive data
            
        Returns:
            dict: Configuration data with optional sensitive data masking
        """
        data = {
            'id': self.id,
            'team_id': self.team_id,
            'tool_name': self.tool_name,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'is_active': self.is_active
        }
        
        if include_sensitive_data:
            data['config_data'] = self.config_data
        else:
            # Mask sensitive data
            data['config_data'] = f"{self.config_data[:10]}..." if self.config_data else None
            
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
        tool_name (str): Repository platform identifier (e.g., 'github', 'gitlab')
        selected (bool): Whether to include in metrics collection
        created_at (datetime): Repository addition timestamp
        updated_at (datetime): Repository modification timestamp
        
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
            tool_name='github',
            selected=True
        )
    """
    __tablename__ = 'repositories'
    
    # Primary identifier and foreign key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique repository identifier")
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False,
                       comment="Reference to parent team")
    
    # Repository identification
    name = db.Column(db.String(255), nullable=False,
                    comment="Repository name")
    url = db.Column(db.String(255), nullable=False,
                   comment="Full repository URL")
    
    # Tool type
        
    # Selection control for metrics collection
    selected = db.Column(db.Boolean, default=False, nullable=False,
                        comment="Include in metrics collection")
    
    # Audit timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                          comment="Repository addition timestamp")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, 
                          onupdate=datetime.utcnow, nullable=False,
                          comment="Repository modification timestamp")
    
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
            'tool_name': self.tool_name,
            'selected': self.selected,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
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
        repository_id (int): Foreign key to repository
        source (str): Source of the metric (e.g., 'github', 'jira', 'sonar')
        metric_type (str): Type of metric (e.g., 'commits', 'pull_requests')
        metric_name (str): Specific name of the metric
        value (str): JSON-encoded metric value
        timestamp (datetime): Metric collection timestamp
        created_at (datetime): Metric creation timestamp
        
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
    
    # Primary identifier and foreign keys
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique metric identifier")
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False,
                       comment="Reference to parent team")
    repository_id = db.Column(db.Integer, db.ForeignKey('repositories.id'), nullable=False,
                           comment="Reference to repository")
    
    # Metric classification
    source = db.Column(db.String(50), nullable=False,
                      comment="Source of the metric (github/jira/sonar)")
    metric_type = db.Column(db.String(50), nullable=False,
                           comment="Type of metric being stored")
    metric_name = db.Column(db.String(100), nullable=False,
                           comment="Specific name of the metric")
    
    # Data storage
    value = db.Column(db.Text, nullable=False,
                     comment="JSON-encoded metric value")
    
    # Audit timestamp
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                         comment="Metric collection timestamp")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                          comment="Metric creation timestamp")

    def __repr__(self):
        """String representation for debugging."""
        return f'<Metric {self.id}: {self.team_id}.{self.metric_type}>'

class MetricEnhanced(db.Model):
    """
    Modern JSONB-based metrics storage model.
    
    Advanced metrics storage using PostgreSQL JSONB for flexible schema,
    efficient querying, and better performance. Supports complex time-series
    data with rich metadata and advanced analytics.
    
    Attributes:
        id (int): Primary key, unique metric identifier
        team_id (int): Foreign key to parent team
        repository_id (int): Foreign key to repository
        metric_type (str): Category of metric
        metric_value (float): Metric value
        metric_details (dict): JSONB metadata (tags, context, etc.)
        timestamp (datetime): Metric collection timestamp
        created_at (datetime): Record creation timestamp
        
    JSONB Advantages:
        - Efficient storage and indexing
        - Complex queries with JSON operators
        - Schema flexibility without performance penalty
        - Native PostgreSQL support
        
    Indexing:
        - B-tree indexes on team_id, repository_id, metric_type
        - GIN index on metric_details JSONB for complex queries
        - Composite indexes for common query patterns
        
    Usage:
        metric = MetricEnhanced(
            team_id=1,
            repository_id=1,
            metric_type='commits',
            metric_value=150.0,
            metric_details={
                'repository': 'repo1',
                'collection_method': 'api',
                'api_version': 'v3'
            },
            timestamp=datetime.utcnow()
        )
    """
    __tablename__ = 'metrics_enhanced'
    
    # Primary identifier and foreign keys
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique metric identifier")
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False,
                       comment="Reference to parent team")
    repository_id = db.Column(db.Integer, db.ForeignKey('repositories.id'), nullable=False,
                           comment="Reference to repository")
    
    # Metric classification
    metric_type = db.Column(db.String(50), nullable=False,
                           comment="Category of metric (commits/issues/coverage)")
    
    # Data storage
    metric_value = db.Column(db.Float, nullable=False,
                            comment="Metric value")
    metric_details = db.Column(db.JSON,
                               comment="JSONB metadata (tags, context, collection info)")
    
    # Audit timestamp
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                         comment="Metric collection timestamp")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                          comment="Record creation timestamp")
    
    def __repr__(self):
        """String representation for debugging."""
        return f'<MetricEnhanced {self.id}: {self.team_id}.{self.metric_type}>'
    
    def to_dict(self):
        """
        Convert metric to dictionary for API responses.
        
        Returns:
            dict: Complete metric data including JSONB fields
        """
        return {
            'id': self.id,
            'team_id': self.team_id,
            'repository_id': self.repository_id,
            'metric_type': self.metric_type,
            'metric_value': self.metric_value,
            'metadata': self.metric_details,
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
        refresh_type (str): Type of refresh (e.g., 'github', 'jira', 'sonar')
        status (str): Current refresh status
        started_at (datetime): Timestamp of refresh start
        completed_at (datetime): Timestamp of refresh completion
        error_message (str): Error details if refresh failed
        created_at (datetime): Refresh record creation timestamp
        
    Status Values:
        - 'success': Refresh completed successfully
        - 'in_progress': Refresh currently running
        - 'failed': Refresh failed with errors
        - 'pending': Refresh scheduled but not started
        
    Business Rules:
        - One record per team per refresh type
        - Updated after each successful data collection
        - Used to determine when refresh is needed
        - Error messages help with troubleshooting
        
    Usage:
        refresh = DataRefresh(
            team_id=1,
            refresh_type='github',
            status='success',
            started_at=datetime.utcnow(),
            completed_at=datetime.utcnow()
        )
    """
    __tablename__ = 'data_refreshes'
    
    # Primary identifier and foreign key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique refresh record identifier")
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False,
                       comment="Reference to parent team")
    
    # Refresh identification and status
    refresh_type = db.Column(db.String(50), nullable=False,
                            comment="Type of refresh (e.g., 'github', 'jira', 'sonar')")
    status = db.Column(db.String(50), default='pending', nullable=False,
                      comment="Current refresh status")
    
    # Timing
    started_at = db.Column(db.DateTime, nullable=False,
                           comment="Timestamp of refresh start")
    completed_at = db.Column(db.DateTime,
                           comment="Timestamp of refresh completion")
    
    # Error tracking
    error_message = db.Column(db.Text,
                             comment="Error details if refresh failed")
    
    # Audit timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False,
                          comment="Refresh record creation timestamp")
    
    def __repr__(self):
        """String representation for debugging."""
        return f'<DataRefresh {self.id}: {self.team_id} - {self.refresh_type} - {self.status}>'
    
    def to_dict(self):
        """
        Convert refresh status to dictionary for API responses.
        
        Returns:
            dict: Refresh status with timing and error information
        """
        return {
            'id': self.id,
            'team_id': self.team_id,
            'refresh_type': self.refresh_type,
            'status': self.status,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'error_message': self.error_message,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class BatchJobAudit(db.Model):
    """
    Batch operation audit trail model.
    
    Provides comprehensive logging and audit trail for automated batch
    operations like scheduled data collection, cleanup jobs, and
    maintenance tasks. Essential for monitoring and troubleshooting.
    
    Attributes:
        id (int): Primary key, unique audit record identifier
        job_type (str): Type of batch operation
        status (str): Final job status
        start_time (datetime): Job start timestamp
        end_time (datetime): Job completion timestamp
        duration_seconds (float): Job duration in seconds
        error_message (str): Detailed error information
        created_at (datetime): Audit record creation timestamp
        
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
            job_type='metrics_fetch',
            status='running'
        )
    """
    __tablename__ = 'batch_job_audit'
    
    # Primary identifier
    id = db.Column(db.Integer, primary_key=True, autoincrement=True,
                   comment="Unique audit record identifier")
    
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
        team_id (int): Foreign key to parent team
        tool_name (str): Tool identifier
        repository_id (int): Foreign key to repository
        key (str): Configuration parameter name
        value (str): Configuration parameter value
        description (str): Optional parameter description
        schedule (str): Cron expression for scheduling
        last_run (datetime): Timestamp of last job run
        next_run (datetime): Timestamp of next job run
        is_active (bool): Whether the job is active
        created_at (datetime): Configuration creation timestamp
        updated_at (datetime): Last modification timestamp
    """
    __tablename__ = 'batch_job_configs'
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    tool_name = db.Column(db.String(50), nullable=False)
    repository_id = db.Column(db.Integer, db.ForeignKey('repositories.id'))
    key = db.Column(db.String(100), nullable=False)
    value = db.Column(db.String(500))
    description = db.Column(db.String(500))
    schedule = db.Column(db.String(100))  # Cron expression
    last_run = db.Column(db.DateTime)
    next_run = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    team = db.relationship('Team', backref='batch_jobs')
    repository = db.relationship('Repository', backref='batch_jobs')

    def __repr__(self):
        """String representation for debugging."""
        return f'<BatchJobConfig {self.id}: {self.team_id}, {self.tool_name}, {self.key}>'
    
    def to_dict(self):
        """
        Convert configuration to dictionary for API responses.
        
        Returns:
            dict: Configuration data with timestamps
        """
        return {
            'id': self.id,
            'team_id': self.team_id,
            'tool_name': self.tool_name,
            'repository_id': self.repository_id,
            'key': self.key,
            'value': self.value,
            'description': self.description,
            'schedule': self.schedule,
            'last_run': self.last_run.isoformat() if self.last_run else None,
            'next_run': self.next_run.isoformat() if self.next_run else None,
            'is_active': self.is_active,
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
            config = cls(
                key=key,
                value=value,
                description=description,
                team_id=1,  # Default to team 1 for system-wide configs
                tool_name='system'  # Default tool name for system configs
            )
            db.session.add(config)
        
        db.session.commit()
        return config 