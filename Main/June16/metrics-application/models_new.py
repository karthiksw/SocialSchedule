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


class JiraBugClassification(db.Model):
    __tablename__ = 'jira_bug_classification'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    internal_bugs = db.Column(db.Integer, nullable=False)
    user_reported_bugs = db.Column(db.Integer, nullable=False)
    total_bugs = db.Column(db.Integer, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class JiraIssuesByType(db.Model):
    __tablename__ = 'jira_issues_by_type'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    issue_type = db.Column(db.String(50), nullable=False)
    completed = db.Column(db.Integer, nullable=False)
    open = db.Column(db.Integer, nullable=False)
    in_progress = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    sprint_type = db.Column(db.String(20), nullable=True)  # 'open', 'closed', or 'future'
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class JiraOpenClosedTrend(db.Model):
    __tablename__ = 'jira_open_closed_trend'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    month = db.Column(db.String(7), nullable=False)  # Format: YYYY-MM
    open_issues = db.Column(db.Integer, nullable=False)
    closed_issues = db.Column(db.Integer, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class JiraDeveloperDetails(db.Model):
    __tablename__ = 'jira_developer_details'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    developer_name = db.Column(db.String(100), nullable=False)
    sprint_name = db.Column(db.String(100), nullable=False)
    stories_completed = db.Column(db.Integer, nullable=True)
    stories_open = db.Column(db.Integer, nullable=True)
    story_points_completed = db.Column(db.Numeric, nullable=True)
    story_points_remaining = db.Column(db.Numeric, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class JiraIssueCycleTime(db.Model):
    __tablename__ = 'jira_issue_cycle_time'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    issue_type = db.Column(db.String(50), nullable=False)
    severity = db.Column(db.String(50), nullable=True)
    average_cycle_time = db.Column(db.Numeric, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class JiraSprintCompletionRate(db.Model):
    __tablename__ = 'jira_sprint_completion_rate'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    sprint_name = db.Column(db.String(100), nullable=False)
    total_issues = db.Column(db.Integer, nullable=False)
    completed_issues = db.Column(db.Integer, nullable=False)
    completion_rate = db.Column(db.Numeric, nullable=False)
    total_stories = db.Column(db.Integer, nullable=True)
    completed_stories = db.Column(db.Integer, nullable=True)
    total_defects = db.Column(db.Integer, nullable=True)
    completed_defects = db.Column(db.Integer, nullable=True)
    total_other_issues = db.Column(db.Integer, nullable=True)
    completed_other_issues = db.Column(db.Integer, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class JiraBurndown(db.Model):
    __tablename__ = 'jira_burndown'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    sprint_name = db.Column(db.String(100), nullable=False)
    total_points = db.Column(db.Numeric, nullable=False)
    completed_points = db.Column(db.Numeric, nullable=False)
    remaining_points = db.Column(db.Numeric, nullable=False)
    day = db.Column(db.Integer, nullable=False)  # Day number in the sprint
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class JiraVelocity(db.Model):
    __tablename__ = 'jira_velocity'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    sprint_name = db.Column(db.String(100), nullable=False)
    completed_story_points = db.Column(db.Numeric, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class JiraSprintProgress(db.Model):
    __tablename__ = 'jira_sprint_progress'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    sprint_name = db.Column(db.String(100), nullable=False)
    date = db.Column(db.Date, nullable=False)
    story_points_completed = db.Column(db.Numeric, nullable=False)
    stories_completed = db.Column(db.Integer, nullable=False)
    bugs_completed = db.Column(db.Integer, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class JiraCustomerSupportIssues(db.Model):
    __tablename__ = 'jira_customer_support_issues'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    sprint_name = db.Column(db.String(100), nullable=False)
    severity = db.Column(db.String(50), nullable=False)
    completed = db.Column(db.Integer, nullable=False)
    open = db.Column(db.Integer, nullable=False)
    in_progress = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class JiraReleaseDetails(db.Model):
    __tablename__ = 'jira_release_details'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    release_name = db.Column(db.String(100), nullable=False)
    stories_completed = db.Column(db.Integer, nullable=False)
    stories_open = db.Column(db.Integer, nullable=False)
    story_points_completed = db.Column(db.Numeric, nullable=False)
    story_points_remaining = db.Column(db.Numeric, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False) 
