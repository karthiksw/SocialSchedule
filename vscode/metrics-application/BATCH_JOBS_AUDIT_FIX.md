# Batch Jobs Audit Table Visibility Fix

## Problem Description

The user reported that they cannot see data from the batch job audit table in the batch jobs page of the application.

## Root Cause Analysis

After comprehensive investigation, I found **two main issues**:

### 1. **Missing team_id Filter Issue**
- **Problem**: The batch jobs page was filtering by `team_id=selected_team_id`
- **Issue**: System-wide batch jobs created by the scheduler don't have a `team_id` (they are `NULL`)
- **Result**: System jobs were being filtered out and not displayed

### 2. **Incorrect Field Usage in Batch Scheduler**
- **Problem**: The batch scheduler was using incorrect field names in the `BatchJobAudit` model
- **Issues Found**:
  - Used `job_id` field (doesn't exist) instead of storing in `job_metadata`
  - Used `duration_seconds` field (doesn't exist) 
  - Used `status='started'` instead of `status='running'`

## Fixes Implemented

### 1. **Updated Batch Jobs Query (routes.py)**

**Before:**
```python
recent_jobs = BatchJobAudit.query.filter_by(team_id=selected_team_id).order_by(BatchJobAudit.start_time.desc()).limit(20).all()
```

**After:**
```python
recent_jobs = BatchJobAudit.query.filter(
    (BatchJobAudit.team_id == selected_team_id) | (BatchJobAudit.team_id.is_(None))
).order_by(BatchJobAudit.start_time.desc()).limit(20).all()
```

**Result**: Now shows both team-specific jobs AND system-wide jobs.

### 2. **Fixed Batch Scheduler Field Usage (services/batch_scheduler.py)**

**Before (Cleanup Job):**
```python
cleanup_audit = BatchJobAudit(
    job_id=job_id,                    # ❌ Field doesn't exist
    job_type='data_cleanup',
    status='started',                 # ❌ Should be 'running'
    start_time=start_time
)

# Later...
cleanup_audit.duration_seconds = int(...)  # ❌ Field doesn't exist
```

**After:**
```python
cleanup_audit = BatchJobAudit(
    job_type='data_cleanup',
    status='running',                 # ✅ Correct status
    start_time=start_time,
    job_metadata={'job_id': job_id}   # ✅ Store job_id in metadata
)

# Duration calculated in template instead
```

### 3. **Updated Template to Handle System Jobs (templates/batch_jobs.html)**

**Changes Made:**
- Updated header text to indicate "team-specific and system-wide" jobs
- Added visual indicator for system jobs: `(System)` label
- Fixed duration calculation to use `start_time` and `end_time` fields
- Fixed records display to show `total_metrics_collected` from metadata
- Fixed status handling to recognize `'running'` instead of `'started'`

**Duration Calculation Fix:**
```html
<!-- Before: Used non-existent field -->
{% if job.duration_seconds %}
    <small>{{ job.duration_seconds }}s</small>
{% endif %}

<!-- After: Calculate from existing fields -->
{% if job.end_time and job.start_time %}
    {% set duration = (job.end_time - job.start_time).total_seconds() %}
    <small>{{ "%.0f"|format(duration) }}s</small>
{% endif %}
```

**System Job Indicator:**
```html
<td>
    <span class="badge bg-secondary">{{ job.job_type }}</span>
    {% if not job.team_id %}
        <br><small class="text-muted">(System)</small>
    {% endif %}
</td>
```

## Testing the Fix

### Manual Testing Steps:
1. **Trigger a Manual Job**: Go to `/batch-jobs` and click "Trigger Now" for either job type
2. **Check Scheduler**: Ensure the background scheduler is running and creating audit records
3. **Verify Display**: Refresh the batch jobs page to see both system and team jobs

### Expected Results:
- System-wide jobs (e.g., `full_historical_sync`, `incremental_sync`, `data_cleanup`) should appear
- Team-specific jobs should also appear
- System jobs should show `(System)` indicator
- Duration should calculate correctly for completed jobs
- Job metadata should display in tooltips

## Key Benefits

1. **Complete Visibility**: Users can now see ALL batch job activity, not just team-specific
2. **System Monitoring**: System-wide sync and cleanup jobs are visible for monitoring
3. **Correct Data**: Field mappings now align with the actual database schema
4. **Better UX**: Clear indication of system vs team jobs with visual indicators

## Files Modified

- `routes.py` - Updated batch jobs query to include system jobs
- `services/batch_scheduler.py` - Fixed field usage and status values
- `templates/batch_jobs.html` - Fixed template field references and added system job indicators

## Related Models

The fix ensures proper usage of the `BatchJobAudit` model:
```python
class BatchJobAudit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'))  # Can be NULL
    job_type = db.Column(db.String(50), nullable=False)
    start_time = db.Column(db.DateTime, default=datetime.utcnow)
    end_time = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='running')
    records_processed = db.Column(db.Integer, default=0)
    error_message = db.Column(db.Text)
    job_metadata = db.Column(db.JSON)  # Store job_id and other metadata here
```

This comprehensive fix resolves the batch job audit table visibility issue and ensures robust batch job monitoring capabilities. 