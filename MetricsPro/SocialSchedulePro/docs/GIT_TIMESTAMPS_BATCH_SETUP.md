# Git Timestamps Batch Collection Setup

## Overview

This document explains how to ensure that on the next batch run, committed timestamps (Git commit timestamps) get saved for all repositories and teams.

## Problem Solved

Previously, all metrics were stored with `timestamp=datetime.utcnow()` (collection time), which meant filtering by "last 7 days" would filter by when data was collected, not when commits were actually made.

Now, commits are stored with their **actual Git commit timestamps**, so filtering works correctly based on when commits were made in Git.

## Scripts Available

### 1. **Focused Git Timestamps Collection**
```bash
# See what would be processed (safe)
python ensure_git_timestamps_batch.py --dry-run

# Actually collect Git timestamps for all teams
python ensure_git_timestamps_batch.py --execute
```

### 2. **Enhanced Backfill Script (includes commits + all metrics)**
```bash
# Collect ONLY commits with Git timestamps for all teams
python backfill_pr_quality_metrics.py --execute --metrics-only commits

# Collect ALL metrics including Git timestamp commits
python backfill_pr_quality_metrics.py --execute

# Dry run to see what would be processed
python backfill_pr_quality_metrics.py --dry-run
```

### 3. **API Endpoints for Batch Processing**
```bash
# Trigger full historical sync for all teams (includes Git timestamps)
curl -X POST http://localhost:5000/api/trigger-full-sync

# Trigger incremental sync for all teams
curl -X POST http://localhost:5000/api/trigger-incremental-sync
```

## What Gets Collected

### Individual Commits with Git Timestamps
- Each commit is stored separately with its actual Git commit date
- Timestamp field uses the Git `commit.author.date` instead of collection time
- Enables accurate filtering by commit date (e.g., "last 7 days")

### Example Data Structure
```json
{
  "team_id": 1,
  "source": "github",
  "metric_type": "commit",
  "timestamp": "2024-05-28T10:30:00Z",  // <-- Actual Git commit time
  "value": {
    "sha": "abc123...",
    "author_login": "john_doe",
    "author_name": "John Doe",
    "commit_message": "Fix authentication bug",
    "commit_date": "2024-05-28T10:30:00Z",
    "repository": "my-repo",
    "stats": {
      "additions": 15,
      "deletions": 3,
      "total": 18
    }
  }
}
```

## Impact on Dashboard Filtering

### Before (Collection Timestamps)
- User selects "last 7 days"
- Shows commits collected in last 7 days (regardless of when they were made)
- If commit was made May 28th but collected June 10th, it shows in "last 7 days"

### After (Git Timestamps) ✅
- User selects "last 7 days"
- Shows commits **made** in last 7 days based on Git commit date
- If commit was made May 28th, it only shows when user selects 14+ days
- Accurate historical analysis based on actual development activity

## Verification

After running the collection, verify the data:

```python
# Check if commits have Git timestamps
from models_new import MetricEnhanced
from datetime import datetime, timedelta

# Count commits with Git timestamps
recent_commits = MetricEnhanced.query.filter_by(
    source='github',
    metric_type='commit'
).filter(
    MetricEnhanced.timestamp >= datetime.utcnow() - timedelta(days=7)
).count()

print(f"Commits in last 7 days (by Git timestamp): {recent_commits}")
```

## Integration with Existing Systems

### Centralized Data Service
The `centralized_data_service.py` already uses `GitHubService.fetch_metrics()` which includes the new `_fetch_commits_enhanced()` method with Git timestamps.

### Batch Scheduler
Any scheduled batch jobs will automatically use the new Git timestamp logic.

### API Endpoints
All batch trigger endpoints (`/api/trigger-full-sync`, `/api/trigger-incremental-sync`) will collect commits with Git timestamps.

## Next Steps

1. **Run Initial Collection**: Use `ensure_git_timestamps_batch.py --execute` to collect Git timestamps for all existing teams
2. **Verify Dashboard**: Check that time filtering works correctly
3. **Monitor Batch Jobs**: Future batch runs will automatically use Git timestamps
4. **Update Documentation**: Users can now filter accurately by commit dates

## Troubleshooting

### No Git Configuration Found
```bash
# Make sure GitHub is configured for at least one team
# Check Configuration table in database
```

### Old Data Still Showing
```bash
# Clear old commit data first
python ensure_git_timestamps_batch.py --execute
# This clears old commits and collects new ones with Git timestamps
```

### API Rate Limits
```bash
# Use metrics-only option to collect just commits
python backfill_pr_quality_metrics.py --execute --metrics-only commits
```

## Summary

✅ **Individual commits** now stored with **actual Git commit timestamps**  
✅ **Dashboard filtering** works correctly based on when commits were made  
✅ **Historical analysis** is accurate to Git commit dates  
✅ **Batch processing** automatically includes Git timestamp collection  
✅ **All teams and repositories** will be processed consistently 