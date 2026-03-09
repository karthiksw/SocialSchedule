# GitHub Events System - Real Event Data Architecture

## Overview

The **GitHub Events System** is a new database design specifically for the GitHub tool that stores **individual events** (commits, pull requests, etc.) instead of cumulative values. This enables accurate filtering by date, repository, and team while showing **real data from the GitHub API**.

## Problem Solved

### Before (Current System)
- ❌ **Cumulative values**: Dashboard shows aggregated totals
- ❌ **Duplicate aggregation**: Each batch job adds to totals instead of updating
- ❌ **Broken filtering**: Cannot filter "commits from last week" accurately
- ❌ **Random data**: Dashboard shows incorrect numbers not matching GitHub

### After (New Events System)
- ✅ **Real events**: Each commit, PR, etc. stored as individual row
- ✅ **Accurate filtering**: Filter by exact date ranges ("last 7 days", "last week")
- ✅ **Repository-specific**: Filter events for specific repositories
- ✅ **Real GitHub data**: Shows actual events from GitHub API
- ✅ **No duplicates**: Each event stored once with its actual date

## Database Schema

### New Tables for GitHub Events

#### 1. `github_commits`
Stores individual commit events from GitHub.
```sql
CREATE TABLE github_commits (
    id SERIAL PRIMARY KEY,
    team_id INTEGER NOT NULL,
    repository_name VARCHAR(200) NOT NULL,
    repository_url VARCHAR(500) NOT NULL,
    
    -- Commit details from GitHub API
    commit_sha VARCHAR(40) UNIQUE NOT NULL,
    commit_message TEXT,
    author_name VARCHAR(200),
    author_email VARCHAR(200),
    committer_name VARCHAR(200),
    committer_email VARCHAR(200),
    
    -- Event date (when commit actually happened)
    commit_date TIMESTAMP NOT NULL,
    
    -- Code changes
    additions INTEGER DEFAULT 0,
    deletions INTEGER DEFAULT 0,
    total_changes INTEGER DEFAULT 0,
    files_changed INTEGER DEFAULT 0,
    
    -- Collection metadata
    collected_at TIMESTAMP DEFAULT NOW()
);
```

#### 2. `github_pull_requests`
Stores individual pull request events.
```sql
CREATE TABLE github_pull_requests (
    id SERIAL PRIMARY KEY,
    team_id INTEGER NOT NULL,
    repository_name VARCHAR(200) NOT NULL,
    
    -- PR details from GitHub API
    pr_number INTEGER NOT NULL,
    pr_title TEXT,
    author_name VARCHAR(200),
    state VARCHAR(20), -- open, closed, merged
    
    -- Event dates (when PR events actually happened)
    created_date TIMESTAMP NOT NULL,
    updated_date TIMESTAMP,
    closed_date TIMESTAMP,
    merged_date TIMESTAMP,
    
    -- PR metrics
    additions INTEGER DEFAULT 0,
    deletions INTEGER DEFAULT 0,
    changed_files INTEGER DEFAULT 0,
    commits_count INTEGER DEFAULT 0,
    
    collected_at TIMESTAMP DEFAULT NOW()
);
```

#### 3. `github_repositories`
Repository metadata and current state.
```sql
CREATE TABLE github_repositories (
    id SERIAL PRIMARY KEY,
    team_id INTEGER NOT NULL,
    repository_name VARCHAR(200) NOT NULL,
    repository_url VARCHAR(500) NOT NULL,
    
    -- Repository metadata
    description TEXT,
    primary_language VARCHAR(100),
    is_private BOOLEAN DEFAULT FALSE,
    default_branch VARCHAR(100) DEFAULT 'main',
    
    -- GitHub metadata
    github_created_at TIMESTAMP,
    github_updated_at TIMESTAMP,
    stars_count INTEGER DEFAULT 0,
    forks_count INTEGER DEFAULT 0,
    
    last_synced TIMESTAMP DEFAULT NOW()
);
```

## Services Architecture

### 1. GitHubEventsService
**Purpose**: Fetch and store individual GitHub events.

**Key Methods**:
- `collect_repository_events(team_id, repo_name, repo_url, days)`: Collect all events for a repository
- `_collect_commits()`: Fetch individual commits from GitHub API
- `_collect_pull_requests()`: Fetch individual PRs from GitHub API
- `_update_repository_metadata()`: Update repository information

### 2. GitHubEventsQueryService  
**Purpose**: Query and filter real event data.

**Key Methods**:
- `get_commits_by_filters(team_id, repo, days, author)`: Get individual commits with filters
- `get_pull_requests_by_filters()`: Get individual PRs with filters
- `get_repository_events_summary()`: Get summary of real events
- `get_commits_this_week_vs_last_week()`: Compare actual events between weeks
- `get_developer_activity_timeline()`: Get individual developer's events

## Real Data Examples

### Individual Commit Events
```json
{
  "repository_name": "metrics-application",
  "commit_sha": "abc123def456",
  "commit_message": "Fix dashboard repository count issue",
  "author_name": "gilimaye",
  "commit_date": "2024-01-15T10:30:00Z",
  "additions": 15,
  "deletions": 3,
  "files_changed": 2
}
```

### Individual Pull Request Events
```json
{
  "repository_name": "metrics-application",
  "pr_number": 42,
  "pr_title": "Implement event-based metrics collection",
  "author_name": "karsenth", 
  "state": "open",
  "created_date": "2024-01-15T14:20:00Z",
  "additions": 250,
  "deletions": 50,
  "changed_files": 8
}
```

## Filtering Capabilities

### 1. Time-Based Filtering
```python
# Get commits from last 7 days
commits = query_service.get_commits_by_filters(
    team_id=1,
    days=7
)

# Get commits from specific date range
commits = query_service.get_commits_by_date_range(
    team_id=1,
    start_date=datetime(2024, 1, 1),
    end_date=datetime(2024, 1, 15)
)
```

### 2. Repository-Specific Filtering
```python
# Get events for specific repository
commits = query_service.get_commits_by_filters(
    team_id=1,
    repository_name="metrics-application",
    days=14
)
```

### 3. Developer-Specific Filtering
```python
# Get individual developer's activity
timeline = query_service.get_developer_activity_timeline(
    team_id=1,
    developer_name="gilimaye",
    days=30
)
```

### 4. Comparison Filtering
```python
# Compare this week vs last week (real events)
comparison = query_service.get_commits_this_week_vs_last_week(
    team_id=1,
    repository_name="metrics-application"
)
```

## API Endpoints

### Events Summary
```
GET /github-events/api/events-summary/1?days=30&repository=metrics-application
```
Returns real event counts and recent activity.

### Individual Commits
```
GET /github-events/api/commits/1?days=7&repository=metrics-application&author=gilimaye
```
Returns list of individual commit events.

### Pull Requests
```
GET /github-events/api/pull-requests/1?days=14&state=open
```
Returns list of individual PR events.

### Week Comparison
```
GET /github-events/api/week-comparison/1?repository=metrics-application
```
Returns comparison of real events between weeks.

## Dashboard Display

### Instead of Cumulative Values:
```
❌ Total Commits: 2,847 (aggregated/cumulative)
❌ Total PRs: 145 (aggregated/cumulative)
```

### Show Real Events:
```
✅ Commits (Last 7 Days): 23 individual commits
✅ PRs (Last 7 Days): 4 individual pull requests
✅ Today: 3 commits by 2 developers
✅ Yesterday: 5 commits by 3 developers
✅ Jan 15: 2 commits in metrics-application
```

### Example Dashboard Sections:

#### Recent Activity (Real Events)
```
📅 2024-01-15 | metrics-application | gilimaye
   └── "Fix dashboard repository count issue"
   └── +15 -3 (2 files changed)

📅 2024-01-15 | SocialSchedule | karsenth  
   └── "Add user authentication"
   └── +45 -8 (5 files changed)
```

#### Repository Breakdown (Real Data)
```
📊 metrics-application (Last 7 Days)
   └── 12 commits by 3 developers
   └── 2 PRs (1 open, 1 merged)
   └── +234 -67 lines changed

📊 SocialSchedule (Last 7 Days)
   └── 8 commits by 2 developers
   └── 1 PR (open)
   └── +156 -23 lines changed
```

## Implementation Steps

### 1. Create Tables
```python
python demo_github_events.py
# Creates all GitHub events tables
```

### 2. Collect Real Events
```python
# Collect events for repository
github_service.collect_repository_events(
    team_id=1,
    repository_name="metrics-application",
    repository_url="https://github.ibm.com/PML-Development/metrics-application",
    days=30
)
```

### 3. Query Real Events
```python
# Get recent commits (real events)
commits = query_service.get_commits_by_filters(
    team_id=1,
    repository_name="metrics-application", 
    days=7
)

# Show individual events
for commit in commits:
    print(f"{commit['commit_date']} | {commit['author_name']}")
    print(f"  {commit['commit_message']}")
    print(f"  +{commit['additions']} -{commit['deletions']}")
```

## Benefits

### 1. Real Data from GitHub
- ✅ Shows actual events that happened on GitHub
- ✅ No aggregation artifacts or random data
- ✅ Direct mapping to GitHub API responses

### 2. Accurate Time Filtering
- ✅ "Last 7 days" shows commits from exactly last 7 days
- ✅ "This week vs last week" compares actual events
- ✅ Custom date ranges work accurately

### 3. Repository-Specific Metrics
- ✅ Filter events for specific repositories
- ✅ Compare repositories accurately
- ✅ Repository-specific activity timelines

### 4. Individual Event Details
- ✅ See each commit with its actual details
- ✅ Track individual PRs and their states
- ✅ Developer activity timelines with real events

### 5. No Duplication Issues
- ✅ Each event stored once with its real date
- ✅ No duplicate aggregation problems
- ✅ Consistent data across different time periods

## Migration from Current System

### Phase 1: Parallel Implementation
- Keep existing metrics tables
- Create new GitHub events tables
- Run both systems in parallel

### Phase 2: Data Collection
- Collect historical events from GitHub API
- Backfill last 30-90 days of events
- Verify data accuracy

### Phase 3: Dashboard Updates
- Update dashboard to use new event-based data
- Show real events instead of cumulative values
- Implement filtering UI

### Phase 4: Full Migration
- Deprecate old metrics aggregation
- Use only event-based system
- Clean up old tables

## Configuration

### Environment Variables
```bash
# GitHub API access
GITHUB_BASE_URL=https://github.ibm.com
GITHUB_API_TOKEN=your_github_token

# Database connection
DATABASE_URL=postgresql://user:pass@localhost:5432/teams_db
```

### Batch Job Configuration
```python
# Collect events daily
schedule_job = {
    'name': 'collect_github_events',
    'schedule': '0 2 * * *',  # Daily at 2 AM
    'function': 'collect_repository_events',
    'params': {
        'days': 1,  # Collect last day's events
        'teams': [1, 2, 3]
    }
}
```

## Monitoring and Maintenance

### Event Collection Status
- Track last collection time per repository
- Monitor API rate limits
- Handle collection errors gracefully

### Data Quality Checks
- Verify event dates are accurate
- Check for missing events
- Validate GitHub API responses

### Performance Optimization
- Index by team_id, repository_name, event_date
- Partition tables by date if needed
- Optimize common query patterns

This new GitHub Events System provides the foundation for showing **real data from the GitHub tool** with accurate filtering capabilities, solving the current issues with cumulative values and duplicate aggregation. 