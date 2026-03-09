# SocialSchedulePro - Project Structure

## Overview

SocialSchedulePro follows the standard Flask application factory pattern with proper separation of concerns. This structure provides better organization, testability, and maintainability.

## Directory Structure

```
SocialSchedulePro/
├── app/                          # Main application package
│   ├── __init__.py              # Flask app factory
│   │   ├── __init__.py
│   │   ├── models/                   # Data models and database
│   │   │   ├── __init__.py
│   │   │   ├── database.py          # Database configuration
│   │   │   └── models.py            # SQLAlchemy models
│   │   ├── views/                    # Routes and view functions
│   │   │   ├── __init__.py
│   │   │   └── routes.py            # Blueprint with all routes
│   │   ├── services/                 # Business logic services
│   │   │   ├── __init__.py
│   │   │   ├── github_service.py    # GitHub API integration
│   │   │   ├── jira_service.py      # Jira API integration
│   │   │   ├── sonar_service.py     # SonarCube integration
│   │   │   ├── postgresql_metrics_service.py # Database service
│   │   │   ├── centralized_data_service.py   # Data orchestration
│   │   │   ├── batch_scheduler.py   # Scheduled jobs
│   │   │   └── ai_service.py        # AI insights
│   │   ├── utils/                    # Utility functions
│   │   ├── static/                   # Static assets (CSS, JS, images)
│   │   │   ├── css/
│   │   │   └── js/
│   │   └── templates/                # Jinja2 templates
│   ├── tests/                        # Test files
│   ├── docs/                         # Documentation
│   ├── config.py                     # Configuration settings
│   ├── run.py                        # Application entry point
│   ├── requirements.txt              # Python dependencies
│   ├── pyproject.toml               # Project metadata
│   └── .env.example                 # Environment variables template
└── README.md                    # Project documentation
```

## Key Components

### Flask Application Factory (`app/__init__.py`)
- Implements the application factory pattern
- Configures database, blueprints, and error handlers
- Supports multiple environments (development, production, testing)

### Database Layer (`app/models/`)
- `database.py`: SQLAlchemy configuration and connection management
- `models.py`: All data models (Team, User, Metrics, etc.)
- PostgreSQL-only architecture with JSONB for flexible schemas

### Views Layer (`app/views/`)
- `routes.py`: All HTTP routes organized as Flask Blueprint
- Handles web interface and API endpoints
- Implements team-based filtering and dashboard functionality

### Services Layer (`app/services/`)
- Business logic separated from routes
- External API integrations (GitHub, Jira, SonarCube)
- Data processing and metrics calculation
- Scheduled batch operations

### Configuration (`config.py`)
- Environment-specific configurations
- Database connections
- External service settings
- Feature flags

## Running the Application

### Development Mode
```bash
python run.py
```

### With Environment Variables
```bash
FLASK_ENV=development python run.py
```

### Production Deployment
```bash
FLASK_ENV=production python run.py
```

## Import Patterns

### From Other Modules
```python
# Database
from app.models.database import db
from app.models.models import Team, User, Metric

# Services
from app.services.github_service import GitHubService
from app.services.postgresql_metrics_service import postgresql_metrics_service

# Views
from app.views.routes import main_bp
```

### In Tests
```python
from app import create_app
from app.models.database import db
from app.models.models import Team
```

## Benefits of This Structure

1. **Separation of Concerns**: Clear boundaries between models, views, and services
2. **Testability**: Easy to mock and test individual components
3. **Scalability**: New features can be added without affecting existing code
4. **Maintainability**: Related code is grouped together
5. **Standard Practice**: Follows Flask community best practices
6. **Deployment Flexibility**: Application factory enables different configurations

## Migration Notes

### Old vs New Imports
```python
# OLD (root level)
from database_new import db
from models_new import Team
from services.github_service import GitHubService

# NEW (app package)
from app.models.database import db
from app.models.models import Team
from app.services.github_service import GitHubService
```

### Entry Points
```python
# OLD
python app.py

# NEW
python run.py
```

## Environment Setup

1. Create virtual environment: `python -m venv .venv`
2. Activate: `.venv\Scripts\activate` (Windows) or `source .venv/bin/activate` (Linux/Mac)
3. Install dependencies: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and configure
5. Run: `python run.py`

This structure ensures the application is production-ready, maintainable, and follows industry best practices. 