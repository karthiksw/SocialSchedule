# Production Deployment Guide

## 🚀 Files for Production Deployment

### Core Application Files
```
├── app.py                          # Main Flask application entry point
├── routes.py                       # Web routes and API endpoints
├── config.py                       # Application configuration
├── database_new.py                 # Database connection and setup
├── models_new.py                   # SQLAlchemy database models
├── pyproject.toml                  # Python project configuration
├── requirements.txt                # Python dependencies
├── uv.lock                        # Dependency lock file
├── dependencies.txt               # Alternative dependency list
└── README.md                      # Project documentation
```

### Service Layer
```
services/
├── postgresql_metrics_service.py  # PostgreSQL data operations
├── github_service.py              # GitHub API integration
├── jira_service.py                # Jira API integration  
├── sonar_service.py               # SonarCube API integration
├── centralized_data_service.py    # Centralized data collection
├── batch_scheduler.py             # Background job scheduler
├── ai_service.py                  # AI/ML insights service
└── simple_github_service.py       # Simplified GitHub service
```

### Web Interface
```
templates/
├── base.html                      # Base template layout
├── index.html                     # Home page
├── metrics.html                   # Main metrics dashboard
├── main_dashboard_content.html    # Dashboard content partial
├── teams.html                     # Team management
├── team_form.html                 # Team creation/editing
├── configurations.html            # Tool configurations
├── repositories.html              # Repository management
├── batch_jobs.html                # Batch job monitoring
├── snapshots.html                 # Data snapshots
└── insights.html                  # AI insights dashboard
```

### Static Assets
```
static/
├── css/                           # Stylesheets
└── js/                           # JavaScript files
```

### Configuration
```
├── env.example                    # Environment variables template
└── generated-icon.png            # Application icon
```

## 📁 Directory Structure for Production
```
SocialSchedulePro/
├── app.py
├── routes.py
├── config.py
├── database_new.py
├── models_new.py
├── requirements.txt
├── pyproject.toml
├── uv.lock
├── env.example
├── README.md
├── generated-icon.png
├── services/
│   ├── postgresql_metrics_service.py
│   ├── github_service.py
│   ├── jira_service.py
│   ├── sonar_service.py
│   ├── centralized_data_service.py
│   ├── batch_scheduler.py
│   ├── ai_service.py
│   └── simple_github_service.py
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── metrics.html
│   ├── main_dashboard_content.html
│   ├── teams.html
│   ├── team_form.html
│   ├── configurations.html
│   ├── repositories.html
│   ├── batch_jobs.html
│   ├── snapshots.html
│   └── insights.html
└── static/
    ├── css/
    └── js/
```

## 🚫 Files NOT for Production (Temporary/Development)

### Testing Files
- `test_*.py` - All test scripts
- `debug_*.py` - Debug scripts
- `check_*.py` - Data checking scripts
- `verify_*.py` - Verification scripts
- `inspect_*.py` - Inspection scripts
- `diagnose_*.py` - Diagnostic scripts

### Development Utilities
- `create_test_data.py` - Test data creation
- `add_test_metrics_data.py` - Test metrics
- `add_demo_project_repository.py` - Demo data
- `clear_database.py` - Database cleanup
- `setup_dev.py` - Development setup
- `minimal_test_app.py` - Minimal test app
- `app_debug.py` - Debug version of app
- `simple_test.py` - Simple tests

### Documentation (Development)
- `*.md` files (except README.md) - Development docs
- `*.html` files in root - Test HTML files

### Configuration Files (Old/Backup)
- `config_old.py` - Old configuration
- `.replit` - Replit configuration

### Build/Cache Directories
- `__pycache__/` - Python cache
- `.venv/` - Virtual environment
- `instance/` - Flask instance folder
- `attached_assets/` - Temporary assets

## 🔧 Production Deployment Steps

1. **Environment Setup**
   ```bash
   cp env.example .env
   # Edit .env with production values
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   # OR
   uv sync
   ```

3. **Database Setup**
   ```bash
   python -c "from database_new import create_app, db; app = create_app(); app.app_context().push(); db.create_all()"
   ```

4. **Run Application**
   ```bash
   python app.py
   # OR with gunicorn for production
   gunicorn -w 4 -b 0.0.0.0:5000 app:app
   ```

## 📋 Production Checklist

- [ ] All core application files included
- [ ] Environment variables configured
- [ ] Database connection tested
- [ ] Static files served correctly
- [ ] All API endpoints functional
- [ ] Background jobs working
- [ ] Security settings applied
- [ ] Performance optimization enabled
- [ ] Logging configured
- [ ] Error handling verified

## 🔐 Security Notes

- Ensure `.env` file is not committed (included in .gitignore)
- Use strong database passwords in production
- Configure proper CORS settings
- Enable HTTPS in production
- Set Flask app in production mode (`FLASK_ENV=production`)
- Use proper authentication for admin features

## 📊 Performance Considerations

- Configure database connection pooling
- Enable caching for frequent queries
- Optimize static file serving
- Set up proper monitoring
- Configure log rotation
- Use production WSGI server (gunicorn/uwsgi) 