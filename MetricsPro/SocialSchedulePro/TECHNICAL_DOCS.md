# 🏗️ SocialSchedule Pro - Technical Documentation

## 📊 Application Overview

SocialSchedule Pro is a Flask-based team performance analytics dashboard that provides comprehensive insights into software development workflows through GitHub, Jira, and SonarCube integrations.

## 🔧 Technical Architecture

### Backend Stack
- **Framework**: Flask 2.3.3 (Python web framework)
- **ORM**: SQLAlchemy 3.0.5 (Database abstraction)
- **Database**: PostgreSQL 12+ (Primary data store)
- **API Integration**: Requests library for external APIs
- **Session Management**: Flask sessions with secure cookies

### Frontend Stack
- **UI Framework**: Bootstrap 5.3 (Responsive CSS framework)
- **Icons**: Bootstrap Icons
- **Charts**: Chart.js (Interactive data visualizations)
- **JavaScript**: Vanilla JS (No heavy frameworks)
- **Styling**: Custom CSS with gradients and animations

### Database Schema

#### Core Tables
```sql
teams              # Team organization and metadata
├── id (PK)
├── name (unique)
├── created_at
└── updated_at

team_members       # Individual developers
├── id (PK)
├── team_id (FK)
├── name
├── technology
├── band (experience level)
└── cost_per_hour

configurations     # Tool integration settings
├── id (PK)
├── team_id (FK)
├── tool_name (github/jira/sonar)
├── url
└── api_token

repositories       # Code repositories
├── id (PK)
├── team_id (FK)
├── name
├── url
└── selected (boolean)

metrics_enhanced   # Modern JSONB metrics storage
├── id (PK)
├── team_id (FK)
├── source (github/jira/sonar)
├── metric_type
├── metric_name
├── value (JSONB)
├── metric_metadata (JSONB)
├── timestamp
└── created_at
```

## 🎯 Key Features Implementation

### 1. PR Quality Metrics
**Location**: `routes.py` lines 630-710
**Data Source**: GitHub API `/repos/{owner}/{repo}/pulls`
**Storage**: `metrics_enhanced` table with `metric_type='pull_requests_quality'`

**Metrics Collected**:
- Average time to first review
- Average reviewers per PR
- PR size distribution (small/medium/large)
- Review time distribution
- PRs with/without reviews

### 2. Code Quality & Complexity
**Location**: `routes.py` lines 713-800
**Data Source**: GitHub API multiple endpoints
**Storage**: `metrics_enhanced` table with `metric_type='code_quality'`

**Metrics Collected**:
- Code frequency (lines added/deleted over time)
- File change patterns (most frequently changed files)
- Large file detection (>1MB files and binary files)
- Code ownership (developer contributions)

### 3. Team Management
**Multi-tenancy**: Team-based data isolation
**Access Control**: Session-based team selection
**Data Scope**: All metrics filtered by `team_id`

## 🔌 API Integration Architecture

### GitHub Service (`services/github_service.py`)
```python
class GitHubService:
    def fetch_metrics(team_id):
        # Fetches 6 metric types per repository:
        # 1. commits
        # 2. pull_requests  
        # 3. pull_requests_quality
        # 4. code_quality
        # 5. contributors
        # 6. languages
```

**API Endpoints Used**:
- `/repos/{owner}/{repo}/commits` - Commit history
- `/repos/{owner}/{repo}/pulls` - Pull request data
- `/repos/{owner}/{repo}/pulls/{number}/reviews` - Review data
- `/repos/{owner}/{repo}/stats/contributors` - Contributor stats
- `/repos/{owner}/{repo}/languages` - Language distribution
- `/repos/{owner}/{repo}/contents` - File structure

### Data Flow
```
GitHub API → GitHubService → MetricEnhanced (PostgreSQL) → Routes → Templates → Dashboard
```

## 🎨 Frontend Architecture

### Template Structure
```
app/templates/
├── base.html                    # Base layout with navigation
├── main_dashboard_content.html  # Main metrics dashboard
├── teams.html                   # Team management
├── repositories.html            # Repository configuration
└── metrics.html                 # Primary metrics view
```

### CSS Architecture
**Custom Gradients**: Defined in `main_dashboard_content.html`
```css
.bg-gradient-primary   # Blue gradient for headers
.bg-gradient-success   # Green for positive metrics
.bg-gradient-danger    # Red for deletions/issues
.bg-gradient-warning   # Yellow for warnings
.bg-gradient-info      # Teal for information
```

**Responsive Design**: Bootstrap grid system with custom breakpoints
**Animations**: CSS transitions and hover effects
**Charts**: Chart.js integration with custom color schemes

## 📊 Data Processing Pipeline

### 1. Data Collection
```python
# Triggered via web interface or API
centralized_data_service.collect_team_data(team_id)
├── GitHub: 6 metric types × N repositories
├── Jira: Issues and sprint data  
└── SonarCube: Code quality metrics
```

### 2. Data Storage
```python
# All data stored in JSONB format for flexibility
MetricEnhanced(
    team_id=team_id,
    source='github',
    metric_type='code_quality',
    value={...},  # JSONB structure
    metric_metadata={...}
)
```

### 3. Data Aggregation
```python
# Routes aggregate data across repositories
def metrics():
    # 1. Fetch all metrics for team
    # 2. Filter by selected repositories
    # 3. Aggregate across metric types
    # 4. Calculate summary statistics
    # 5. Pass to template
```

## 🔧 Configuration Management

### Environment Variables
**Required**:
- `DB_*`: Database connection parameters
- `FLASK_*`: Application runtime settings

**Optional**:
- `GITHUB_TOKEN`: GitHub API authentication
- `JIRA_*`: Jira integration settings
- `SONAR_*`: SonarCube settings

### Runtime Configuration
**Database**: Connection pooling with SQLAlchemy
**Session**: Secure cookie-based sessions
**CSRF**: Protection enabled in production
**Rate Limiting**: Configurable API rate limits

## 🚀 Deployment Considerations

### Development Mode
```python
FLASK_ENV=development
FLASK_DEBUG=True
```
- Detailed error pages
- Auto-reload on code changes
- SQL query logging

### Production Mode
```python
FLASK_ENV=production
FLASK_DEBUG=False
```
- Error logging to files
- Optimized static file serving
- Security headers enabled

### Database Optimization
- **Indexes**: B-tree on team_id, source, metric_type
- **JSONB Indexes**: GIN indexes for complex queries
- **Connection Pooling**: SQLAlchemy pool management

## 📈 Performance Characteristics

### Database Performance
- **JSONB Queries**: Efficient filtering on nested data
- **Time-series Data**: Optimized for temporal queries
- **Multi-tenant**: Isolated by team_id with indexes

### API Performance
- **Rate Limiting**: Respects GitHub API limits
- **Caching**: Session-based caching for UI state
- **Async Processing**: Background data collection

### UI Performance
- **Lazy Loading**: Charts rendered on demand
- **Progressive Enhancement**: Works without JavaScript
- **Responsive**: Optimized for mobile devices

## 🛠️ Maintenance and Monitoring

### Logging
- **Application Logs**: Console output with levels
- **Database Logs**: PostgreSQL query logs
- **API Logs**: External API response tracking

### Health Checks
```python
# Built-in endpoints for monitoring
/test-connections    # Test external API connectivity
/api/metrics/{id}    # Validate data retrieval
```

### Data Management
- **Cleanup**: Configurable data retention policies
- **Backup**: PostgreSQL backup strategies
- **Migration**: SQLAlchemy migration support

## 🔍 Code Quality

### Python Standards
- **PEP 8**: Code formatting standards
- **Type Hints**: Gradual typing adoption
- **Documentation**: Comprehensive docstrings
- **Error Handling**: Try/catch with logging

### Security Practices
- **Input Validation**: All user inputs sanitized
- **SQL Injection**: SQLAlchemy ORM protection
- **XSS Protection**: Template auto-escaping
- **CSRF Tokens**: Form protection enabled

### Testing Strategy
- **Unit Tests**: Core business logic
- **Integration Tests**: API endpoints
- **Sample Data**: Realistic test datasets
- **Manual Testing**: UI workflow validation

## 📦 Package Dependencies

### Core Dependencies
```
Flask==2.3.3              # Web framework
Flask-SQLAlchemy==3.0.5    # ORM
psycopg2-binary==2.9.7     # PostgreSQL driver
python-dotenv==1.0.0       # Environment management
requests==2.31.0           # HTTP client
```

### Development Dependencies
```
pytest                     # Testing framework
black                      # Code formatting
flake8                     # Linting
```

This technical documentation provides comprehensive coverage of the application architecture, data flow, and implementation details for developers who need to understand, maintain, or extend the system. 