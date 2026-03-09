# Performance Insights Dashboard

A comprehensive dashboard for tracking and analyzing team performance metrics.

## Overview

This application provides a centralized platform for monitoring various performance metrics across teams and repositories. It integrates with popular tools like GitHub, Jira, and SonarQube to collect and analyze data.

## Current State

- The application uses PostgreSQL for data storage
- Database configuration is managed through environment variables in `.env` file
- The Metric model has been updated with additional fields:
  - `source`: Indicates the source of the metric (e.g., 'github', 'sonar')
  - `metric_name`: Name of the specific metric
  - `value`: Stores the metric value as a JSON string
  - `metric_metadata`: Additional metadata related to the metric

## Setup Instructions

1. **Environment Setup**
   - The application will automatically create a `.env` file with default settings if it doesn't exist
   - Default database configuration:
     ```
     DB_USER=postgres
     DB_PASSWORD=postgres
     DB_HOST=localhost
     DB_PORT=5432
     DB_NAME=perfinsight
     ```
   - Update these values in the `.env` file to match your PostgreSQL setup

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Database Setup**
   - The application will automatically:
     - Create the database if it doesn't exist
     - Set up required tables
     - Initialize necessary indexes
   - Run the setup script:
     ```bash
     python setup_dev.py
     ```

4. **Start the Application**
   ```bash
   python app.py
   ```
   The application will be available at http://localhost:5000

## Configuration

The application supports three environments:
- Development (default)
- Testing
- Production

Environment-specific settings can be configured in the `.env` file:

```
# Environment
FLASK_ENV=development  # Options: development, testing, production

# Database Configuration
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=perfinsight

# Application Configuration
SECRET_KEY=your_secret_key
DEBUG=True  # Set to False in production
```

## Troubleshooting

1. **Database Connection Issues**
   - Verify PostgreSQL is running
   - Check database credentials in `.env`
   - Ensure the database exists
   - Run `python setup_dev.py` to verify configuration

2. **Application Errors**
   - Check the application logs
   - Verify all environment variables are set correctly
   - Ensure all dependencies are installed

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🚀 Quick Start for Developers

### Prerequisites
- Python 3.8+ 
- PostgreSQL 12+ (running locally or accessible remotely)
- Git

### 1-Minute Setup

```bash
# Clone the repository
git clone <repository-url>
cd SocialSchedulePro

# Install dependencies
pip install -r requirements.txt

# Run the setup script
python setup_dev.py

# Start the application
python app.py
```

Open your browser to `http://localhost:5000` and you're ready to go! 🎉

### Manual Setup (if needed)

1. **Copy environment template:**
   ```bash
   cp env.example .env
   ```

2. **Configure database in .env:**
   ```bash
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=perfinsight
   DB_USER=postgres
   DB_PASSWORD=your_password
   ```

3. **Create database:**
   ```bash
   createdb perfinsight
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```

## 🏗️ Architecture

### Database (PostgreSQL-Only)
- **Teams & Members**: Team structure and cost tracking
- **Configurations**: Tool integrations (GitHub, Jira, SonarCube)
- **Repositories**: Project tracking and selection
- **Metrics**: Performance data storage with JSONB support
- **Enhanced Metrics**: High-performance time-series data

### Services
- **GitHub Service**: Repository analysis, commit tracking, PR metrics
- **Jira Service**: Sprint performance, issue tracking
- **SonarCube Service**: Code quality and technical debt
- **AI Service**: Automated insights and recommendations
- **Batch Scheduler**: Automated data collection

## 📊 Features

### Dashboard Views
- **Team Overview**: Real-time performance metrics
- **Code Analytics**: Lines of code, technology breakdown
- **Developer Performance**: Individual contribution tracking
- **Project Health**: Quality metrics and trends

### Integrations
- **GitHub**: Repository metrics, commit analysis, PR tracking
- **Jira**: Sprint burndown, issue resolution, velocity
- **SonarCube**: Code quality, technical debt, security issues

### Advanced Features
- **AI Insights**: Automated team performance analysis
- **Batch Processing**: Scheduled data collection and updates
- **Cost Analysis**: Team cost tracking and budget management
- **Custom Snapshots**: Configurable reporting periods

## 🔧 Configuration

### Environment Variables (.env file)

```bash
# Required
DB_HOST=localhost
DB_PORT=5432
DB_NAME=perfinsight
DB_USER=postgres
DB_PASSWORD=your_password

# Optional Integrations
GITHUB_TOKEN=your_github_token
JIRA_URL=https://your-company.atlassian.net
JIRA_TOKEN=your_jira_token
SONAR_URL=https://sonar.your-company.com
SONAR_TOKEN=your_sonar_token

# Feature Flags
ENABLE_GITHUB=true
ENABLE_JIRA=true
ENABLE_SONAR=true
ENABLE_BATCH_JOBS=true
```

### Application Settings

```bash
# Security
SESSION_SECRET=your-secret-key

# Performance
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
METRICS_RETENTION_DAYS=90

# Timeouts
GITHUB_API_TIMEOUT=30
JIRA_API_TIMEOUT=30
SONAR_API_TIMEOUT=30
```

## 🛠️ Development

### Project Structure
```
SocialSchedulePro/
├── app.py                 # Main application entry point
├── config.py              # Configuration management
├── database_new.py        # Database setup and connections
├── models_new.py          # SQLAlchemy models
├── routes.py              # Flask routes and endpoints
├── services/              # External API integrations
│   ├── github_service.py
│   ├── jira_service.py
│   ├── sonar_service.py
│   ├── ai_service.py
│   └── batch_scheduler.py
├── templates/             # HTML templates
├── static/                # CSS, JS, images
├── tests/                 # Test files
└── .env                   # Environment configuration
```

### Running Tests
```bash
# Test database connectivity
python test_data_fetch.py

# Test GitHub integration
python test_github_fetch.py

# Test configurations
python config.py
```

### Development Tools
- **Debug Mode**: Set `DEBUG=true` in .env
- **SQL Logging**: Set `DB_ECHO=true` in .env  
- **Test Data**: Use "Seed Test Data" button in dashboard
- **API Testing**: Built-in connection testing tools

## 🔒 Security

### Production Deployment
- Set `FLASK_ENV=production`
- Use strong `SESSION_SECRET`
- Enable HTTPS with `SESSION_COOKIE_SECURE=true`
- Use environment variables for all secrets
- Enable CSRF protection

### API Token Security
- Store tokens in environment variables only
- Never commit tokens to version control
- Use least-privilege access for service accounts
- Rotate tokens regularly

## 📈 Performance

### Database Optimization
- JSONB indexes for fast metrics queries
- Connection pooling for concurrent users
- Automatic query optimization
- Time-series data partitioning

### Caching Strategy
- Flask template caching
- Static asset compression
- Database query optimization
- API response caching

## 🚀 Deployment

### Production Checklist
1. Set `FLASK_ENV=production`
2. Configure production database
3. Set secure session secret
4. Enable HTTPS
5. Configure monitoring
6. Set up backup strategy

### Docker Deployment
```dockerfile
FROM python:3.12-slim
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
RUN python -m compileall .
CMD ["python", "app.py"]
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature-name`
3. Run setup: `python setup_dev.py`
4. Make changes and test thoroughly
5. Submit pull request

### Code Style
- Follow PEP 8 for Python code
- Use meaningful variable names
- Add docstrings for functions
- Include error handling
- Write tests for new features

## 📚 API Documentation

### REST Endpoints
- `GET /api/metrics/<team_id>` - Get team metrics
- `GET /api/metrics/summary/<team_id>` - Get metrics summary
- `POST /api/seed-test-data` - Create test data
- `POST /refresh-data/<team_id>` - Trigger data refresh

### Configuration API
- `POST /configurations/save` - Save tool configurations
- `POST /test-connections` - Test API connections
- `GET /teams` - List all teams

## 🐛 Troubleshooting

### Common Issues

**Database Connection Failed**
```bash
# Check PostgreSQL is running
systemctl status postgresql
# or
brew services list | grep postgresql

# Verify database exists
psql -l | grep perfinsight

# Test connection
python -c "from config import test_database_connection; print(test_database_connection())"
```

**Module Import Errors**
```bash
# Install dependencies
pip install -r requirements.txt

# Check Python path
python -c "import sys; print(sys.path)"
```

**API Token Issues**
- Verify tokens have correct permissions
- Check token expiration dates
- Test connections using built-in tools

### Debug Mode
Enable detailed logging:
```bash
export DEBUG=true
export DB_ECHO=true
python app.py
```

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🎯 Roadmap

- [ ] Real-time dashboard updates
- [ ] Advanced AI insights
- [ ] Multi-organization support
- [ ] Mobile responsive design
- [ ] Export capabilities
- [ ] Custom metric definitions

## 📞 Support

For issues and questions:
1. Check the troubleshooting section
2. Review configuration documentation
3. Run `python setup_dev.py` to verify setup
4. Create an issue on GitHub 

## Metrics Application

## Overview
This application is designed to collect, store, and visualize metrics from various sources (e.g., GitHub, Jira, Sonar). It uses a PostgreSQL database for storage and provides a web interface for viewing and analyzing metrics.

## Current State
- The application has been updated to include additional fields in the `Metric` model (e.g., `source`, `metric_name`, `value`, and `metric_metadata`).
- A migration has been generated to add these fields to the database schema. However, the migration is currently blocked because the `configurations` table contains rows with `NULL` values in the `config_data` column, which is being set to `NOT NULL`. These rows need to be updated with a default value (e.g., an empty JSON object `{}`) before the migration can be applied.

## Setup Instructions
1. Ensure PostgreSQL is installed and running.
2. Create a `.env` file in the root directory with the following variables:
   ```
   DB_USER=postgres
   DB_PASSWORD=your_password
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=perfinsight
   ```
3. Install the required Python packages:
   ```
   pip install -r requirements.txt
   ```
4. Run the database migrations:
   ```
   flask db upgrade
   ```
5. Start the application:
   ```
   flask run
   ```

## Troubleshooting
- If you encounter a `NotNullViolation` error during migration, update the `config_data` column in the `configurations` table to set `NULL` values to `{}`.
- For any other issues, please refer to the logs or open an issue in the repository.

## Contributing
Contributions are welcome! Please feel free to submit a Pull Request. 