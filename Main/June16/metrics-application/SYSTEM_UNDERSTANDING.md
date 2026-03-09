# Performance Insights Dashboard - System Understanding

## Table of Contents
1. [System Overview](#system-overview)
2. [Architecture](#architecture)
3. [Core Components](#core-components)
4. [Data Models](#data-models)
5. [Service Layer](#service-layer)
6. [API Endpoints](#api-endpoints)
7. [Frontend Components](#frontend-components)
8. [Configuration](#configuration)
9. [Deployment](#deployment)
10. [Monitoring and Maintenance](#monitoring-and-maintenance)
11. [Development Guidelines](#development-guidelines)
12. [Troubleshooting](#troubleshooting)

---

## System Overview

The **Performance Insights Dashboard** is a comprehensive team performance analytics platform that integrates with popular development tools to provide actionable insights on software development teams. It helps engineering managers and team leads understand team performance, identify bottlenecks, and make data-driven decisions.

### Key Features
- **Multi-tool Integration**: GitHub, Jira, SonarCube
- **Team Performance Metrics**: Code quality, velocity, productivity
- **Time-series Analytics**: Historical trends and patterns
- **Cost Analysis**: Team cost tracking and project estimation
- **Automated Data Collection**: Scheduled batch jobs for data freshness
- **Interactive Dashboards**: Multiple views (Team, Individual, Repository, Sprint)
- **AI-powered Insights**: Automated analysis and recommendations

### Target Users
- **Engineering Managers**: Team performance overview and resource planning
- **Team Leads**: Individual developer insights and bottleneck identification
- **Product Managers**: Velocity tracking and sprint planning
- **DevOps Engineers**: Code quality and deployment metrics
- **C-level Executives**: High-level performance trends and ROI analysis

---

## Architecture

### High-Level Architecture
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend       │    │   External      │
│   (Flask/HTML)  │◄──►│   (Python)      │◄──►│   Services      │
├─────────────────┤    ├─────────────────┤    ├─────────────────┤
│ • Dashboards    │    │ • REST APIs     │    │ • GitHub API    │
│ • Charts        │    │ • Data Models   │    │ • Jira API      │
│ • Forms         │    │ • Services      │    │ • SonarCube API │
│ • Navigation    │    │ • Batch Jobs    │    │ • OpenAI API    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                       ┌─────────────────┐
                       │   PostgreSQL    │
                       │   Database      │
                       └─────────────────┘
```

### Technology Stack
- **Backend**: Python 3.12, Flask 2.3, SQLAlchemy 2.0
- **Database**: PostgreSQL 15+ with JSONB support
- **Frontend**: HTML5, Bootstrap 5, Chart.js, JavaScript ES6
- **External APIs**: GitHub REST API v3, Jira REST API, SonarQube API
- **AI Integration**: OpenAI GPT API for insights
- **Job Scheduling**: APScheduler for batch operations
- **Deployment**: Gunicorn, Docker-ready, Cloud-compatible

### Database Architecture
The system uses a **PostgreSQL-only architecture** (migrated from dual PostgreSQL+MongoDB):

```sql
-- Core organizational models
teams → team_members, configurations, repositories

-- Metrics storage (modern JSONB-based)
metrics_enhanced (team_id, source, metric_type, value::JSONB, timestamp)

-- Legacy metrics (deprecated)
metrics (team_id, source, metric_type, value::TEXT, timestamp)

-- System tracking
data_refreshes (team_id, source, last_updated, status)
batch_job_audit (team_id, job_type, start_time, end_time, status)
batch_job_config (key, value, description)
```

### Key Design Decisions
1. **PostgreSQL-only**: Simplified from dual database for easier deployment
2. **JSONB Storage**: Flexible schema for diverse metric types
3. **Team-based Multi-tenancy**: Complete data isolation per team
4. **Service Layer Pattern**: Clean separation of concerns
5. **Configuration-driven**: Environment-based settings and feature flags

---

## Core Components

### 1. Flask Application (`app.py`)
The main application entry point that:
- Initializes Flask app and configuration
- Sets up database connections
- Registers route blueprints
- Configures session management
- Handles application lifecycle

```python
def create_app():
    """Application factory pattern for flexible deployment"""
    app = Flask(__name__)
    
    # Load configuration
    config = get_config()
    app.config.from_object(config)
    
    # Initialize database
    init_db(app)
    
    # Register blueprints
    from routes import main_bp
    app.register_blueprint(main_bp)
    
    return app
```

### 2. Database Layer (`database_new.py`, `models_new.py`)
**Database Configuration** (`database_new.py`):
- PostgreSQL connection management
- SQLAlchemy initialization
- Connection pooling and optimization
- Database utilities and maintenance

**Data Models** (`models_new.py`):
- SQLAlchemy ORM models
- Relationships and constraints
- Data validation and serialization
- Business logic methods

### 3. Configuration Management (`config.py`)
Environment-aware configuration system:
- **BaseConfig**: Common settings across environments
- **DevelopmentConfig**: Local development with debugging
- **TestingConfig**: Automated testing with in-memory database
- **ProductionConfig**: Production-optimized with security hardening

### 4. Route Handlers (`routes.py`)
Flask route definitions and request handling:
- Dashboard routes (`/`, `/metrics`, `/teams`)
- API endpoints (`/api/teams`, `/api/metrics`)
- Data refresh endpoints (`/refresh-data/<team_id>`)
- Team management routes
- Authentication and session management

---

## Data Models

### Core Models

#### 1. Team
```python
class Team(db.Model):
    """Core organizational unit for grouping members and metrics"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)
    
    # Relationships
    members = db.relationship('TeamMember', cascade='all, delete-orphan')
    configurations = db.relationship('Configuration', cascade='all, delete-orphan')
    repositories = db.relationship('Repository', cascade='all, delete-orphan')
    enhanced_metrics = db.relationship('MetricEnhanced', cascade='all, delete-orphan')
```

#### 2. TeamMember
```python
class TeamMember(db.Model):
    """Individual developers with skill and cost tracking"""
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'))
    name = db.Column(db.String(100), nullable=False)
    technology = db.Column(db.String(50), nullable=False)
    band = db.Column(db.String(20), nullable=False)  # Junior/Mid/Senior/Lead
    cost_per_hour = db.Column(db.Numeric(10, 2), nullable=False)
```

#### 3. Configuration
```python
class Configuration(db.Model):
    """Tool integration settings (GitHub, Jira, SonarCube)"""
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'))
    tool_name = db.Column(db.String(50), nullable=False)  # github/jira/sonar
    url = db.Column(db.String(500), nullable=False)
    api_token = db.Column(db.Text)
```

#### 4. MetricEnhanced (Primary Metrics Storage)
```python
class MetricEnhanced(db.Model):
    """Modern JSONB-based metrics with flexible schema"""
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'))
    source = db.Column(db.String(50), nullable=False)  # github/jira/sonar
    metric_type = db.Column(db.String(100), nullable=False)
    metric_name = db.Column(db.String(200), nullable=False)
    value = db.Column(db.JSON, nullable=False)  # JSONB storage
    metric_metadata = db.Column(db.JSON)  # Additional context
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
```

### Metrics Data Structure

#### GitHub Metrics
```json
{
  "source": "github",
  "metric_type": "commits",
  "value": {
    "total_commits": 150,
    "developer_commits": {
      "john_doe": 75,
      "jane_smith": 75
    },
    "commits_by_date": {
      "2025-06-01": 10,
      "2025-06-02": 15
    }
  },
  "metadata": {
    "repository": "frontend-app",
    "collection_method": "api",
    "api_version": "v3"
  }
}
```

#### Jira Metrics
```json
{
  "source": "jira",
  "metric_type": "story_points_completed",
  "value": {
    "total_points": 45,
    "by_developer": {
      "john_doe": {"points": 25, "stories": 5},
      "jane_smith": {"points": 20, "stories": 4}
    },
    "by_sprint": {
      "SPRINT-123": 45
    }
  }
}
```

---

## Service Layer

### 1. GitHub Service (`services/github_service.py`)
Handles GitHub API integration and data collection:

```python
class GitHubService:
    """GitHub API integration and metrics collection"""
    
    def __init__(self, config):
        self.base_url = config.url
        self.token = config.api_token
        self.timeout = 30
    
    def collect_repository_metrics(self, repo_url):
        """Collect comprehensive repository metrics"""
        metrics = {}
        
        # Collect different metric types
        metrics['commits'] = self._get_commits_metrics(repo_url)
        metrics['pull_requests'] = self._get_pr_metrics(repo_url)
        metrics['contributors'] = self._get_contributors_metrics(repo_url)
        metrics['languages'] = self._get_languages_metrics(repo_url)
        
        return metrics
    
    def _get_commits_metrics(self, repo_url):
        """Collect commit statistics and author data"""
        # GitHub API calls to collect commit data
        # Returns structured commit metrics
    
    def _get_pr_metrics(self, repo_url):
        """Collect pull request metrics and review data"""
        # GitHub API calls for PR data
        # Returns PR statistics and review metrics
```

### 2. PostgreSQL Metrics Service (`services/postgresql_metrics_service.py`)
Centralized metrics storage and retrieval:

```python
class PostgreSQLMetricsService:
    """PostgreSQL-based metrics storage with JSONB support"""
    
    def store_metric(self, team_id, source, metric_type, metric_name, value, metadata=None):
        """Store metric with JSONB value"""
        metric = MetricEnhanced(
            team_id=team_id,
            source=source,
            metric_type=metric_type,
            metric_name=metric_name,
            value=value,
            metric_metadata=metadata
        )
        db.session.add(metric)
        db.session.commit()
        return metric
    
    def get_team_metrics(self, team_id, source=None, days=30):
        """Retrieve metrics for team with filtering"""
        query = MetricEnhanced.query.filter_by(team_id=team_id)
        
        if source:
            query = query.filter_by(source=source)
        
        if days:
            cutoff = datetime.utcnow() - timedelta(days=days)
            query = query.filter(MetricEnhanced.timestamp >= cutoff)
        
        return query.order_by(MetricEnhanced.timestamp.desc()).all()
```

### 3. Batch Scheduler (`services/batch_scheduler.py`)
Automated data collection and maintenance:

```python
class BatchScheduler:
    """Automated batch job execution and scheduling"""
    
    def __init__(self):
        self.scheduler = APScheduler()
        self.github_service = GitHubService()
        self.metrics_service = PostgreSQLMetricsService()
    
    def schedule_metrics_collection(self):
        """Schedule regular metrics collection"""
        self.scheduler.add_job(
            func=self.collect_all_team_metrics,
            trigger="interval",
            hours=24,  # Run daily
            id='daily_metrics_collection'
        )
    
    def collect_all_team_metrics(self):
        """Collect metrics for all teams"""
        teams = Team.query.all()
        
        for team in teams:
            self._collect_team_metrics(team)
    
    def _collect_team_metrics(self, team):
        """Collect metrics for a specific team"""
        # Iterate through team configurations
        # Call appropriate service methods
        # Store results in database
        # Update refresh status
```

---

## API Endpoints

### Team Management APIs

#### GET /api/teams
```json
{
  "teams": [
    {
      "id": 1,
      "name": "Frontend Team",
      "member_count": 5,
      "repository_count": 3,
      "created_at": "2025-01-15T10:30:00Z"
    }
  ]
}
```

#### POST /api/teams
```json
{
  "name": "Backend Team",
  "description": "API and database development team"
}
```

### Metrics APIs

#### GET /api/metrics/<team_id>
Query Parameters:
- `source`: Filter by data source (github, jira, sonar)
- `metric_type`: Filter by metric type (commits, pull_requests, etc.)
- `days`: Number of days to retrieve (default: 30)
- `format`: Response format (json, csv)

Response:
```json
{
  "team_id": 1,
  "metrics": [
    {
      "id": 123,
      "source": "github",
      "metric_type": "commits",
      "metric_name": "frontend_app_commits",
      "value": {
        "total_commits": 150,
        "developer_commits": {...}
      },
      "timestamp": "2025-06-04T08:30:00Z"
    }
  ],
  "summary": {
    "total_metrics": 45,
    "date_range": {
      "start": "2025-05-05T00:00:00Z",
      "end": "2025-06-04T23:59:59Z"
    }
  }
}
```

### Data Refresh APIs

#### POST /refresh-data/<team_id>
Triggers manual data refresh for a team:
```json
{
  "sources": ["github", "jira"],  // Optional: specific sources
  "async": true  // Optional: background processing
}
```

Response:
```json
{
  "status": "success",
  "job_id": "refresh_team_1_20250604_083000",
  "message": "Data refresh initiated",
  "estimated_completion": "2025-06-04T08:35:00Z"
}
```

---

## Frontend Components

### Dashboard Views

#### 1. Main Dashboard (`templates/index.html`)
- Team selection and overview
- Key performance indicators (KPIs)
- Recent activity summary
- Quick action buttons

#### 2. Metrics Dashboard (`templates/metrics.html`)
Multi-view dashboard with:
- **Team View**: Aggregate team performance
- **Individual View**: Developer-specific metrics
- **Repository View**: Repository-wise breakdown
- **Sprint View**: Sprint-based analysis

#### 3. Team Management (`templates/teams.html`)
- Team creation and editing
- Member management
- Tool configuration
- Repository selection

### Interactive Components

#### Time Period Filter
```html
<select id="daysFilter">
  <option value="7">7 days</option>
  <option value="14">14 days</option>
  <option value="30" selected>30 days</option>
  <option value="60">60 days</option>
  <option value="180">180 days</option>
</select>
```

#### Data Refresh Controls
```javascript
function refreshData() {
    const selectedDays = document.getElementById('daysFilter').value;
    
    fetch(`/refresh-data/${teamId}?days=${selectedDays}`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'}
    })
    .then(response => {
        if (response.ok) {
            window.location.href = `/metrics?days=${selectedDays}`;
        }
    });
}
```

### Charts and Visualizations

#### Chart.js Integration
```javascript
// GitHub commits trend chart
const commitsChart = new Chart(ctx, {
    type: 'line',
    data: {
        labels: dates,
        datasets: [{
            label: 'Commits',
            data: commitCounts,
            borderColor: 'rgb(75, 192, 192)',
            tension: 0.1
        }]
    },
    options: {
        responsive: true,
        scales: {
            y: {
                beginAtZero: true
            }
        }
    }
});
```

---

## Configuration

### Environment Variables

#### Required
```bash
# Database connection
DATABASE_URL=postgresql://user:password@host:port/database

# Flask configuration
SESSION_SECRET=your-secret-key-here
FLASK_ENV=production  # or development
```

#### Optional
```bash
# External service timeouts
GITHUB_API_TIMEOUT=30
JIRA_API_TIMEOUT=30
SONAR_API_TIMEOUT=30

# Database pool settings
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20

# Feature flags
ENABLE_GITHUB=true
ENABLE_JIRA=true
ENABLE_SONAR=true
ENABLE_BATCH_JOBS=true
```

### Configuration Classes

#### Development
```python
class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = 'postgresql://localhost/performance_insights_dev'
    SESSION_COOKIE_SECURE = False  # Allow HTTP
```

#### Production
```python
class ProductionConfig(BaseConfig):
    DEBUG = False
    SESSION_COOKIE_SECURE = True  # HTTPS only
    WTF_CSRF_ENABLED = True
    # Enhanced security settings
```

---

## Deployment

### Local Development

#### Prerequisites
```bash
# Python 3.12+
python --version

# PostgreSQL 15+
psql --version

# Required Python packages
pip install -r requirements.txt
```

#### Setup Steps
1. **Clone Repository**
   ```bash
   git clone <repository-url>
   cd SocialSchedulePro
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Database**
   ```bash
   # Create PostgreSQL database
   createdb performance_insights_dev
   
   # Set environment variable
   export DATABASE_URL="postgresql://postgres@localhost/performance_insights_dev"
   ```

5. **Initialize Database**
   ```bash
   python -c "
   from app import create_app
   from database_new import db
   app = create_app()
   with app.app_context():
       db.create_all()
   "
   ```

6. **Run Application**
   ```bash
   python app.py
   # Application available at http://localhost:5000
   ```

### Production Deployment

#### Docker Deployment
```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
```

#### Environment Setup
```bash
# Production environment variables
export FLASK_ENV=production
export DATABASE_URL="postgresql://user:pass@db-host:5432/dbname"
export SESSION_SECRET="your-secure-secret-key"

# Optional optimizations
export DB_POOL_SIZE=15
export DB_MAX_OVERFLOW=30
```

#### Database Migration
```bash
# Backup existing data
pg_dump $DATABASE_URL > backup.sql

# Run schema updates
python -c "
from app import create_app
from database_new import db, create_tables
app = create_app()
with app.app_context():
    create_tables(app)
"
```

---

## Monitoring and Maintenance

### Health Checks

#### Database Health
```python
def check_database_health():
    """Check database connectivity and performance"""
    try:
        with app.app_context():
            result = db.session.execute(db.text("SELECT 1"))
            return {"status": "healthy", "response_time": "< 1ms"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}
```

#### Application Health
```python
@app.route('/health')
def health_check():
    """Comprehensive health check endpoint"""
    checks = {
        "database": check_database_health(),
        "external_services": check_external_services(),
        "disk_space": check_disk_space(),
        "memory_usage": get_memory_usage()
    }
    
    overall_status = "healthy" if all(
        check["status"] == "healthy" for check in checks.values()
    ) else "unhealthy"
    
    return jsonify({
        "status": overall_status,
        "timestamp": datetime.utcnow().isoformat(),
        "checks": checks
    })
```

### Performance Monitoring

#### Key Metrics to Monitor
1. **Response Time**: API endpoint response times
2. **Database Performance**: Query execution times
3. **External API Latency**: GitHub/Jira/SonarCube response times
4. **Memory Usage**: Application memory consumption
5. **Database Connections**: Connection pool utilization
6. **Error Rates**: Application and API error frequency

#### Monitoring Queries
```sql
-- Slow queries identification
SELECT query, mean_exec_time, calls
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 10;

-- Database size monitoring
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Active connections
SELECT count(*) as active_connections,
       max(age(now(), query_start)) as max_duration
FROM pg_stat_activity
WHERE state = 'active';
```

### Data Maintenance

#### Automated Cleanup
```python
def scheduled_cleanup():
    """Automated data cleanup job"""
    # Remove metrics older than retention period
    cutoff_date = datetime.utcnow() - timedelta(days=90)
    
    # Clean old metrics
    old_metrics = MetricEnhanced.query.filter(
        MetricEnhanced.timestamp < cutoff_date
    ).delete()
    
    # Clean completed batch job audits
    old_audits = BatchJobAudit.query.filter(
        BatchJobAudit.start_time < cutoff_date,
        BatchJobAudit.status.in_(['completed', 'failed'])
    ).delete()
    
    db.session.commit()
    
    logger.info(f"Cleanup completed: {old_metrics} metrics, {old_audits} audit records")
```

#### Database Optimization
```sql
-- Regular maintenance tasks
VACUUM ANALYZE metrics_enhanced;
REINDEX INDEX idx_metrics_enh_team_source_time;

-- Update table statistics
ANALYZE metrics_enhanced;
ANALYZE batch_job_audit;

-- Check index usage
SELECT 
    indexrelname,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes
ORDER BY idx_scan DESC;
```

---

## Development Guidelines

### Code Structure

#### Project Organization
```
SocialSchedulePro/
├── app.py                 # Application entry point
├── config.py             # Configuration management
├── database_new.py       # Database setup and utilities
├── models_new.py         # SQLAlchemy data models
├── routes.py             # Flask route definitions
├── requirements.txt      # Python dependencies
├── services/             # Business logic layer
│   ├── github_service.py
│   ├── jira_service.py
│   ├── sonar_service.py
│   ├── postgresql_metrics_service.py
│   ├── batch_scheduler.py
│   └── ai_service.py
├── templates/            # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── metrics.html
│   ├── teams.html
│   └── components/
├── static/               # CSS, JS, images
│   ├── css/
│   ├── js/
│   └── images/
└── tests/               # Test suite
    ├── test_models.py
    ├── test_services.py
    └── test_routes.py
```

#### Coding Standards

1. **Python Style**
   - Follow PEP 8 style guide
   - Use type hints for function parameters and returns
   - Write comprehensive docstrings for all classes and methods
   - Maximum line length: 88 characters (Black formatter)

2. **Documentation Requirements**
   ```python
   def collect_repository_metrics(self, repo_url: str) -> Dict[str, Any]:
       """
       Collect comprehensive metrics for a GitHub repository.
       
       Args:
           repo_url (str): Full URL of the GitHub repository
           
       Returns:
           Dict[str, Any]: Dictionary containing metrics by type
           
       Raises:
           GitHubAPIError: If API request fails
           ConfigurationError: If repository access is denied
           
       Example:
           metrics = service.collect_repository_metrics(
               "https://github.com/company/repo"
           )
           print(f"Total commits: {metrics['commits']['total']}")
       """
   ```

3. **Error Handling**
   ```python
   def fetch_external_data(self, url: str) -> Optional[Dict]:
       """Fetch data with comprehensive error handling"""
       try:
           response = requests.get(url, timeout=self.timeout)
           response.raise_for_status()
           return response.json()
           
       except requests.exceptions.Timeout:
           logger.error(f"Timeout fetching data from {url}")
           raise ServiceTimeoutError(f"Request to {url} timed out")
           
       except requests.exceptions.HTTPError as e:
           logger.error(f"HTTP error fetching {url}: {e}")
           raise ServiceHTTPError(f"HTTP {e.response.status_code}: {e}")
           
       except Exception as e:
           logger.error(f"Unexpected error fetching {url}: {e}")
           raise ServiceError(f"Failed to fetch data: {e}")
   ```

### Testing Guidelines

#### Unit Tests
```python
import unittest
from unittest.mock import Mock, patch
from services.github_service import GitHubService

class TestGitHubService(unittest.TestCase):
    def setUp(self):
        self.config = Mock()
        self.config.url = "https://api.github.com"
        self.config.api_token = "test_token"
        self.service = GitHubService(self.config)
    
    @patch('requests.get')
    def test_get_repository_info_success(self, mock_get):
        # Mock successful API response
        mock_response = Mock()
        mock_response.json.return_value = {
            "name": "test-repo",
            "full_name": "user/test-repo"
        }
        mock_get.return_value = mock_response
        
        # Test the method
        result = self.service.get_repository_info("user/test-repo")
        
        # Assertions
        self.assertEqual(result["name"], "test-repo")
        mock_get.assert_called_once()
```

#### Integration Tests
```python
class TestMetricsIntegration(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
    
    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_store_and_retrieve_metrics(self):
        # Create test team
        team = Team(name="Test Team")
        db.session.add(team)
        db.session.commit()
        
        # Store test metric
        service = PostgreSQLMetricsService()
        metric = service.store_metric(
            team_id=team.id,
            source="github",
            metric_type="commits",
            metric_name="test_commits",
            value={"total": 10}
        )
        
        # Retrieve and verify
        retrieved = service.get_team_metrics(team.id)
        self.assertEqual(len(retrieved), 1)
        self.assertEqual(retrieved[0].value["total"], 10)
```

### Database Migration Guidelines

#### Schema Changes
1. **Always use migrations** for schema changes
2. **Test migrations** on copy of production data
3. **Document changes** in migration comments
4. **Plan rollback strategy** for each migration

#### Migration Template
```python
"""
Migration: Add new column to metrics table
Date: 2025-06-04
Author: Developer Name

Description:
Add 'collection_source' column to track how metrics were collected
(api, webhook, manual, etc.)

Rollback Plan:
Drop column if needed: ALTER TABLE metrics DROP COLUMN collection_source;
"""

def upgrade():
    """Add collection_source column"""
    op.add_column('metrics_enhanced',
        sa.Column('collection_source', sa.String(20), 
                  server_default='api', nullable=False)
    )
    
    # Update existing records
    op.execute("UPDATE metrics_enhanced SET collection_source = 'api' WHERE collection_source IS NULL")

def downgrade():
    """Remove collection_source column"""
    op.drop_column('metrics_enhanced', 'collection_source')
```

---

## Troubleshooting

### Common Issues

#### 1. Database Connection Issues
**Symptoms**: Application fails to start, connection timeouts
```
ERROR: could not connect to server: Connection refused
```

**Solutions**:
```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Verify connection string
echo $DATABASE_URL

# Test connection manually
psql $DATABASE_URL -c "SELECT version();"

# Check firewall/network access
telnet db-host 5432
```

#### 2. External API Rate Limiting
**Symptoms**: HTTP 403/429 errors, incomplete data collection
```
ERROR: GitHub API rate limit exceeded
```

**Solutions**:
```python
# Implement exponential backoff
import time
import random

def api_request_with_retry(url, max_retries=3):
    for attempt in range(max_retries):
        try:
            response = requests.get(url)
            if response.status_code == 429:
                wait_time = 2 ** attempt + random.uniform(0, 1)
                time.sleep(wait_time)
                continue
            return response
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            time.sleep(2 ** attempt)
```

#### 3. Memory Issues
**Symptoms**: Application crashes, slow performance
```
ERROR: Out of memory
```

**Solutions**:
```python
# Implement pagination for large datasets
def get_metrics_paginated(team_id, page_size=1000):
    offset = 0
    while True:
        metrics = MetricEnhanced.query.filter_by(team_id=team_id)\
                    .offset(offset).limit(page_size).all()
        if not metrics:
            break
        yield metrics
        offset += page_size

# Use generators for large data processing
def process_large_dataset(data):
    for batch in get_metrics_paginated(team_id):
        yield process_batch(batch)
```

#### 4. JSONB Query Performance
**Symptoms**: Slow dashboard loading, timeout errors
```
ERROR: Query timeout
```

**Solutions**:
```sql
-- Add GIN indexes for JSONB queries
CREATE INDEX idx_metrics_value_gin ON metrics_enhanced USING GIN (value);

-- Optimize specific JSONB queries
CREATE INDEX idx_metrics_developer_commits 
ON metrics_enhanced USING GIN ((value->'developer_commits'));

-- Use JSONB operators efficiently
SELECT * FROM metrics_enhanced 
WHERE value @> '{"total_commits": 100}';  -- Contains
```

### Debugging Tools

#### Application Debugging
```python
# Enable debug mode
app.config['DEBUG'] = True

# Add logging for requests
import logging
logging.basicConfig(level=logging.DEBUG)

# Debug database queries
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'echo': True}
```

#### Database Debugging
```sql
-- Enable query logging
ALTER SYSTEM SET log_statement = 'all';
SELECT pg_reload_conf();

-- Monitor active queries
SELECT pid, now() - pg_stat_activity.query_start AS duration, query 
FROM pg_stat_activity 
WHERE (now() - pg_stat_activity.query_start) > interval '5 minutes';

-- Check locks
SELECT blocked_locks.pid AS blocked_pid,
       blocked_activity.usename AS blocked_user,
       blocking_locks.pid AS blocking_pid,
       blocking_activity.usename AS blocking_user,
       blocked_activity.query AS blocked_statement,
       blocking_activity.query AS current_statement_in_blocking_process
FROM pg_catalog.pg_locks blocked_locks
JOIN pg_catalog.pg_stat_activity blocked_activity ON blocked_activity.pid = blocked_locks.pid
JOIN pg_catalog.pg_locks blocking_locks ON blocking_locks.locktype = blocked_locks.locktype
JOIN pg_catalog.pg_stat_activity blocking_activity ON blocking_activity.pid = blocking_locks.pid
WHERE NOT blocked_locks.granted;
```

### Performance Optimization

#### Database Optimization
1. **Index optimization**: Add indexes for common query patterns
2. **Query optimization**: Use EXPLAIN ANALYZE for slow queries
3. **Connection pooling**: Optimize pool size for workload
4. **Partitioning**: Consider table partitioning for large datasets

#### Application Optimization
1. **Caching**: Implement Redis for frequently accessed data
2. **Async processing**: Use Celery for long-running tasks
3. **Load balancing**: Deploy multiple application instances
4. **CDN**: Use CDN for static assets

---

## Conclusion

This Performance Insights Dashboard provides a comprehensive solution for tracking and analyzing software development team performance. The PostgreSQL-only architecture simplifies deployment while maintaining the flexibility needed for diverse metric types through JSONB storage.

Key strengths of the system:
- **Scalable Architecture**: Clean separation of concerns with service layer pattern
- **Flexible Data Model**: JSONB storage accommodates various metric structures
- **Comprehensive Integration**: Supports major development tools (GitHub, Jira, SonarCube)
- **Production Ready**: Proper configuration management, monitoring, and error handling
- **Developer Friendly**: Well-documented codebase with clear development guidelines

For additional support or contributions, please refer to the project repository and follow the development guidelines outlined in this document.

---

**Document Version**: 2.0  
**Last Updated**: June 2025  
**Authors**: Performance Insights Team 

# System Database Model (Current)

## Entity-Relationship Diagram (Textual)

```
User (users)
  |--< Team (teams)
         |--< TeamMember (team_members)
         |--< Configuration (configurations)
         |--< Repository (repositories)
         |--< Metric (metrics)
         |--< DataRefresh (data_refreshes)
         |--< BatchJobAudit (batch_job_audit)
         |--< ... (Jira, GitHub, Sonar metrics tables)

Repository (repositories)
  |--< GitHubCommit (github_commits)
  |--< GitHubPullRequest (github_pull_requests)
  |--< GitHubLanguage (github_languages)
  |--< GitHubContributor (github_contributors)
  |--< GitHubTeamMemberActivity (github_team_member_activities)

GitHubPullRequest (github_pull_requests)
  |--< GitHubPullRequestReview (github_pr_reviews)
```

---

## Table Summaries

### users
| Column      | Type         | Notes                        |
|-------------|--------------|------------------------------|
| id          | Integer (PK) | Auto-increment, primary key  |
| email       | String       | Unique, not null             |
| name        | String       |                              |
| last_login  | DateTime     |                              |
| created_at  | DateTime     |                              |
| updated_at  | DateTime     |                              |

### teams
| Column      | Type         | Notes                        |
|-------------|--------------|------------------------------|
| id          | Integer (PK) | Auto-increment, primary key  |
| name        | String       | Unique, not null             |
| user_id     | Integer (FK) | Foreign key to users.id      |
| created_at  | DateTime     |                              |
| updated_at  | DateTime     |                              |

### team_members
| Column      | Type         | Notes                        |
|-------------|--------------|------------------------------|
| id          | Integer (PK) |                              |
| team_id     | Integer (FK) | Foreign key to teams.id      |
| name        | String       |                              |
| technology  | String       |                              |
| band        | String       |                              |
| cost_per_hour | Numeric    |                              |
| created_at  | DateTime     |                              |

### configurations
| Column      | Type         | Notes                        |
|-------------|--------------|------------------------------|
| id          | Integer (PK) |                              |
| team_id     | Integer (FK) | Foreign key to teams.id      |
| tool_name   | String       | 'github', 'jira', 'sonar'    |
| url         | String       |                              |
| api_token   | Text         |                              |
| username    | String       | (for Jira)                   |
| project_key | String       | (for Sonar)                  |
| created_at  | DateTime     |                              |
| updated_at  | DateTime     |                              |

### repositories
| Column      | Type         | Notes                        |
|-------------|--------------|------------------------------|
| id          | Integer (PK) |                              |
| team_id     | Integer (FK) | Foreign key to teams.id      |
| name        | String       |                              |
| url         | String       |                              |
| selected    | Boolean      |                              |
| created_at  | DateTime     |                              |

### metrics (legacy)
| Column      | Type         | Notes                        |
|-------------|--------------|------------------------------|
| id          | Integer (PK) |                              |
| team_id     | Integer (FK) | Foreign key to teams.id      |
| source      | String       | 'github', 'jira', 'sonar'    |
| metric_type | String       |                              |
| metric_name | String       |                              |
| value       | Text         | JSON-encoded metric data     |
| timestamp   | DateTime     |                              |

### data_refreshes
| Column      | Type         | Notes                        |
|-------------|--------------|------------------------------|
| id          | Integer (PK) |                              |
| team_id     | Integer (FK) | Foreign key to teams.id      |
| source      | String       |                              |
| last_updated| DateTime     |                              |
| status      | String       |                              |
| error_message | Text       |                              |
| records_processed | Integer |                              |

### batch_job_audit
| Column      | Type         | Notes                        |
|-------------|--------------|------------------------------|
| id          | Integer (PK) |                              |
| team_id     | Integer (FK) | Foreign key to teams.id      |
| job_type    | String       |                              |
| start_time  | DateTime     |                              |
| end_time    | DateTime     |                              |
| status      | String       |                              |
| records_processed | Integer |                              |
| error_message | Text       |                              |
| job_metadata | JSON        |                              |

### (Other tables)
- GitHub, Jira, Sonar metrics tables follow similar patterns, with foreign keys to teams or repositories as appropriate.

---

## Notes
- All major relationships are enforced with foreign keys.
- The `users` table is now the root for team ownership and entitlement.
- Each team is linked to a user via `user_id`.
- Configurations, repositories, and metrics are all linked to teams.
- This structure supports multi-user, multi-team, and multi-tool analytics securely and efficiently. 