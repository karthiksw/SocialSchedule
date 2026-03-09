# GitHub Events Implementation

## Overview

This implementation provides a comprehensive GitHub metrics filtering system based on event dates, repository selection, and time ranges. The system addresses the user's requirements for accurate GitHub metrics that match GitHub's filtering logic.

## Architecture

### New Services Created

1. **`github_events_query_service.py`** - Advanced querying service for GitHub metrics
2. **`github_events_service.py`** - Event collection and storage service  
3. **`github_metrics_service.py`** - Coordinated metrics service
4. **`GitHubEvent` model** - New database table for event-based data

### Updated Services

1. **`postgresql_metrics_service.py`** - Enhanced with new GitHub services integration
2. **`simple_github_service.py`** - Updated to use events system
3. **`routes.py`** - Updated with new endpoints and filtering

## Key Features

### 1. Event Date Filtering
- All metrics are filtered based on actual GitHub event dates
- Supports time ranges: 7, 14, 30, 60, 180, 360 days
- Accurate filtering that matches GitHub's logic

### 2. Repository Selection
- Filter metrics by selected repositories
- Hierarchical team → repositories structure
- Support for multiple repository selection

### 3. Comprehensive Metrics
- **Pull Requests**: total_prs, approved_prs, rejected_prs, developer_prs, pr_details
- **Commits**: total_commits, developer_commits, commit_details
- **Contributors**: total_contributors, contributors list, active contributors
- **Languages**: technologies list, total lines of code
- **PR Quality**: hours to review, avg reviewers, size distribution, review status
- **Code Quality**: lines added/deleted, files tracked, complexity metrics

### 4. Scalability & Performance
- Optimized database queries with proper indexing
- Event-based data storage for efficient filtering
- Batch processing support
- Caching capabilities

## Database Schema

### New Table: `github_events`

```sql
CREATE TABLE github_events (
    id SERIAL PRIMARY KEY,
    team_id INTEGER NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
    repo_id INTEGER NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    event_type VARCHAR(50) NOT NULL,
    event_id VARCHAR(100) NOT NULL,
    event_date TIMESTAMP NOT NULL,
    event_data JSONB NOT NULL,
    batch_id VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_github_events_team_repo_date ON github_events(team_id, repo_id, event_date);
CREATE INDEX idx_github_events_type_date ON github_events(event_type, event_date);
CREATE INDEX idx_github_events_batch ON github_events(batch_id);
```

## API Endpoints

### Updated Endpoints

1. **`POST /repositories/update`** - Now triggers data collection after repository selection
2. **`GET /metrics`** - Enhanced with repository and time range filtering

### New Endpoints

1. **`GET /api/github-events/statistics/<team_id>`** - Get events statistics
2. **`POST /api/github-events/clear/<team_id>`** - Clear events for a team

## Usage Examples

### 1. Filter Metrics by Repository and Time Range

```python
# Get metrics for specific repositories in last 30 days
metrics = postgresql_metrics_service.get_team_metrics(
    team_id=1,
    source="github",
    days=30,
    selected_repo_ids=[1, 2, 3],
    use_event_dates=True
)
```

### 2. Use Enhanced GitHub Metrics Service

```python
from services.github_metrics_service import github_metrics_service

# Get comprehensive metrics
comprehensive_metrics = github_metrics_service.get_comprehensive_metrics(
    team_id=1,
    selected_repo_ids=[1, 2, 3],
    days_filter=30,
    use_events_table=True
)
```

### 3. Query Events Directly

```python
from services.github_events_service import github_events_service

# Get events from last 7 days
events = github_events_service.get_events_by_days_filter(
    team_id=1,
    repo_ids=[1, 2, 3],
    event_types=['commit', 'pull_request'],
    days=7
)
```

## Setup Instructions

### 1. Create Database Tables

```bash
python setup_github_events.py
```

### 2. Verify Installation

```bash
# Check if tables were created
python -c "from database_new import db; from github_model import GitHubEvent; print('✅ GitHub events table ready')"
```

### 3. Test the System

1. Select repositories in the UI
2. Click "Save" - this will trigger data collection
3. Navigate to metrics page
4. Test different time range filters (7, 14, 30, 60, 180, 360 days)

## Data Flow

### 1. Repository Selection
```
User selects repositories → POST /repositories/update → 
Trigger data collection → Store in github_events table
```

### 2. Metrics Retrieval
```
User requests metrics → Filter by selected repos and time range → 
Query github_events table → Process into metrics format → 
Return filtered results
```

### 3. Event Storage
```
GitHub API → Parse events → Store in github_events table → 
Event date-based filtering → Accurate metrics
```

## Configuration

### Environment Variables

```bash
# GitHub API settings
GITHUB_API_TIMEOUT=30
ENABLE_GITHUB_INTEGRATION=True

# Database settings
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
```

### Feature Flags

The system includes feature flags for gradual rollout:

- `GITHUB_EVENTS_AVAILABLE` - Controls new services usage
- `use_events_table` - Toggle between old and new filtering
- `use_event_dates` - Enable event date filtering

## Monitoring & Debugging

### 1. Check Events Statistics

```python
from services.simple_github_service import SimpleGitHubService

service = SimpleGitHubService(base_url, api_token)
stats = service.get_events_statistics(team_id)
print(stats)
```

### 2. Monitor Database

```sql
-- Check event counts by type
SELECT event_type, COUNT(*) 
FROM github_events 
WHERE team_id = 1 
GROUP BY event_type;

-- Check recent events
SELECT event_type, event_date, event_id 
FROM github_events 
WHERE team_id = 1 
ORDER BY event_date DESC 
LIMIT 10;
```

### 3. Debug Logging

The services include comprehensive logging:

```python
import logging
logging.getLogger('services.github_events_service').setLevel(logging.DEBUG)
```

## Troubleshooting

### Common Issues

1. **No events stored**: Check GitHub API configuration and permissions
2. **Filtering not working**: Verify `use_event_dates=True` is set
3. **Performance issues**: Check database indexes and query optimization

### Rollback

If issues occur, you can rollback the migration:

```bash
python setup_github_events.py --rollback
```

## Performance Considerations

### 1. Database Optimization
- Proper indexing on frequently queried columns
- JSONB storage for flexible event data
- Partitioning for large datasets (future enhancement)

### 2. Caching Strategy
- Event data caching for frequently accessed metrics
- Repository selection caching
- Time range query optimization

### 3. Scalability
- Batch processing for large datasets
- Async data collection
- Horizontal scaling support

## Future Enhancements

1. **Real-time Events**: Webhook integration for live updates
2. **Advanced Analytics**: Machine learning insights
3. **Multi-repo Aggregation**: Cross-repository metrics
4. **Performance Dashboards**: Real-time monitoring
5. **API Rate Limiting**: Intelligent GitHub API usage

## Conclusion

This implementation provides a robust, scalable solution for GitHub metrics filtering that:

- ✅ Matches GitHub's filtering logic
- ✅ Supports repository selection
- ✅ Provides accurate event date filtering
- ✅ Scales for large organizations
- ✅ Maintains data consistency
- ✅ Offers comprehensive metrics

The system is designed to be production-ready with proper error handling, monitoring, and rollback capabilities. 