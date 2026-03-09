# Enhanced Data Collection Architecture

## **Overview**

The Performance Insights Dashboard now implements a comprehensive data collection strategy that fetches **ALL historical data** from backend tools and stores it in PostgreSQL. Date filtering is applied **ONLY during display**, not during data collection.

## **🎯 Key Principles**

1. **Full Data Collection**: Fetch ALL historical data from tools (no API-level filtering)
2. **PostgreSQL Storage**: Store complete datasets in PostgreSQL for analysis
3. **Display-Time Filtering**: Apply date filters only when showing data to users
4. **Dual Sync Modes**: Support both full historical and incremental sync

## **📊 Data Collection Modes**

### **1. Full Historical Sync**
- **Purpose**: Collect ALL historical data from ALL tools
- **Frequency**: Weekly (Sundays at 2 AM) + Manual trigger
- **Scope**: Complete data from GitHub, Jira, and SonarCube
- **Duration**: Longer (several minutes to hours)
- **Use Cases**: 
  - Initial setup
  - Data recovery
  - Comprehensive analysis

### **2. Incremental Sync**
- **Purpose**: Collect recent updates and new data
- **Frequency**: Daily (every 24 hours) + Manual trigger
- **Scope**: Recent changes and updates
- **Duration**: Faster (few minutes)
- **Use Cases**:
  - Regular updates
  - Dashboard refresh
  - Real-time monitoring

## **🏗️ Architecture Components**

### **Centralized Data Service** (`services/centralized_data_service.py`)
- **Single point** for all external API calls
- Coordinates data collection across teams and tools
- Supports both sync modes
- Provides comprehensive error handling and logging

### **Individual Tool Services**
- **GitHub Service**: Fetches ALL repositories, commits, PRs, contributors
- **Jira Service**: Fetches ALL issues, story points, sprints
- **SonarCube Service**: Fetches ALL projects, metrics, quality data
- **No date filtering** applied at API level

### **Batch Scheduler** (`services/batch_scheduler.py`)
- **Full Historical Sync**: Weekly comprehensive collection
- **Incremental Sync**: Daily regular updates
- Background processing with audit trails
- Configurable intervals and settings

## **📅 Data Collection Schedule**

```
┌─────────────────┬─────────────────────┬─────────────────────┐
│ Schedule        │ Full Historical     │ Incremental         │
├─────────────────┼─────────────────────┼─────────────────────┤
│ Automatic       │ Weekly (Sun 2 AM)   │ Daily (24h cycle)   │
│ Manual Trigger  │ ✅ Available        │ ✅ Available        │
│ API Endpoint    │ /api/trigger-full-  │ /api/trigger-       │
│                 │ sync                │ incremental-sync    │
│ Data Scope      │ ALL historical      │ Recent updates      │
│ Duration        │ Long (hours)        │ Short (minutes)     │
└─────────────────┴─────────────────────┴─────────────────────┘
```

## **🔄 Data Flow**

### **1. Collection Phase (No Filtering)**
```
External Tools → Services → PostgreSQL
     ↓              ↓         ↓
  All Data    →  Fetch All → Store All
(GitHub/Jira/    (No date    (Complete
 SonarCube)      filtering)   datasets)
```

### **2. Display Phase (Filtering Applied)**
```
PostgreSQL → Dashboard → User Interface
     ↓           ↓           ↓
Complete   → Filter by → Show filtered
datasets    days param   data to user
```

## **💾 Data Storage Strategy**

### **What Gets Stored**
- **GitHub**: 
  - All repositories and their metadata
  - All commits with author information
  - All pull requests with reviewers
  - All contributors and their activity
  - All languages and code statistics

- **Jira**:
  - All issues by type (Story, Bug, Improvement)
  - All story points per developer
  - All sprint assignments
  - All open/closed trends
  - All bug classifications

- **SonarCube**:
  - All projects and their metrics
  - All code quality indicators
  - All vulnerability reports
  - All technical debt measurements
  - All code coverage statistics

### **How It's Stored**
- **PostgreSQL database** as the single source of truth
- **JSONB columns** for flexible schema
- **Indexed tables** for fast querying
- **Audit trails** for batch operations

## **🎮 Manual Controls**

### **For Individual Teams**
```bash
# Refresh data for specific team (incremental by default)
POST /refresh-data/{team_id}
Form data: sync_mode=incremental|full_historical

# Display with day filtering
GET /metrics?days=30  # Shows last 30 days
```

### **For All Teams**
```bash
# Trigger full historical sync for ALL teams
POST /api/trigger-full-sync

# Trigger incremental sync for ALL teams  
POST /api/trigger-incremental-sync
```

### **Batch Job Management**
```bash
# View batch job status
GET /batch-jobs

# Trigger manual batch job
POST /batch-jobs/trigger
Form data: job_type=full_historical_sync|incremental_sync
```

## **📈 Benefits**

### **1. Complete Data Coverage**
- No risk of missing historical data
- Full context for trend analysis
- Comprehensive reporting capabilities

### **2. Flexible Analysis**
- Users can filter by any date range
- Historical comparisons available
- Long-term trend analysis possible

### **3. Performance Optimization**
- Data collection happens in background
- UI remains responsive during sync
- Cached data serves immediate requests

### **4. Reliability**
- Redundant sync modes (full + incremental)
- Automatic recovery from partial failures
- Audit trails for troubleshooting

## **⚙️ Configuration**

### **Batch Job Settings**
```python
# Default configuration in database
metrics_fetch_interval_hours = 24      # Incremental sync frequency
metrics_fetch_enabled = true           # Enable/disable auto sync
cleanup_interval_hours = 168           # Cleanup old audit records (7 days)
max_audit_retention_days = 30          # Audit record retention
```

### **Manual Override**
- UI controls in `/batch-jobs` interface
- Configuration updates require restart
- Manual triggers available anytime

## **🚀 Usage Examples**

### **Initial Setup (Full Historical)**
```python
# Collect ALL historical data for new installation
POST /api/trigger-full-sync

# Monitor progress in console logs
# Wait for completion (may take hours for large datasets)

# View data with any date range
GET /metrics?days=365  # Show last year
```

### **Daily Operations (Incremental)**
```python
# Regular updates happen automatically every 24 hours
# Manual trigger if needed:
POST /api/trigger-incremental-sync

# View recent data
GET /metrics?days=30   # Last 30 days
GET /metrics?days=7    # Last week
```

### **Custom Analysis**
```python
# Data collection (full, no filtering)
POST /api/trigger-full-sync

# Analysis with different time windows
GET /metrics?days=90   # Quarter view
GET /metrics?days=180  # Half-year view  
GET /metrics?days=365  # Full year view
```

## **🔍 Monitoring**

### **Console Logs**
- Real-time progress during collection
- Detailed error reporting
- Success/failure summaries

### **Audit Tables**
- `batch_job_audit`: Complete job history
- Execution times and statistics
- Error details for troubleshooting

### **Dashboard Indicators**
- Last refresh timestamps
- Data freshness indicators
- Collection status displays

## **🎯 Summary**

**✅ Data Collection**: NO filtering - fetches ALL historical data  
**✅ Data Storage**: Complete datasets in PostgreSQL  
**✅ Data Display**: Filtering by days parameter for user views  
**✅ Sync Modes**: Full historical + Incremental updates  
**✅ Manual Control**: Trigger any sync mode on-demand  
**✅ Automation**: Scheduled background jobs for continuous updates  

This architecture ensures you have complete historical data while maintaining the flexibility to view any time period in the dashboard. 