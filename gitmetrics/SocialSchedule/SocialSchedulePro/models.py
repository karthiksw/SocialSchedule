from datetime import datetime
from database import db

class Team(db.Model):
    __tablename__ = 'teams'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    members = db.relationship('TeamMember', backref='team', lazy=True, cascade='all, delete-orphan')
    repositories = db.relationship('Repository', backref='team', lazy=True, cascade='all, delete-orphan')
    configurations = db.relationship('Configuration', backref='team', lazy=True, cascade='all, delete-orphan')
    metrics = db.relationship('Metric', backref='team', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Team {self.name}>'

class TeamMember(db.Model):
    __tablename__ = 'team_members'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    technology = db.Column(db.String(50), nullable=False)
    band = db.Column(db.String(20), nullable=False)
    cost_per_hour = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<TeamMember {self.name}>'

class Configuration(db.Model):
    __tablename__ = 'configurations'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    tool_name = db.Column(db.String(50), nullable=False)  # github, jira, sonar
    url = db.Column(db.String(500), nullable=False)
    username = db.Column(db.String(100))  # Added username field
    api_token = db.Column(db.Text)
    project_key = db.Column(db.String(100))  # Added project key field for SonarQube
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Configuration {self.tool_name}>'

class Repository(db.Model):
    __tablename__ = 'repositories'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    selected = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Repository {self.name}>'

class Metric(db.Model):
    __tablename__ = 'metrics'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    source = db.Column(db.String(50), nullable=False)  # github, jira, sonar
    metric_type = db.Column(db.String(100), nullable=False)
    metric_name = db.Column(db.String(100), nullable=False)
    value = db.Column(db.Text)  # Store JSON data
    developer = db.Column(db.String(100))  # For developer-specific metrics
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Metric {self.metric_name}>'

class DataRefresh(db.Model):
    __tablename__ = 'data_refresh'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    source = db.Column(db.String(50), nullable=False)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='success')  # success, failed, in_progress
    
    def __repr__(self):
        return f'<DataRefresh {self.source}>'