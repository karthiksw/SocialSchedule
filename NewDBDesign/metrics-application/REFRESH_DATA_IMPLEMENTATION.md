# PostgreSQL-Only Refresh Data Implementation

## **Overview**

The "Refresh Data" functionality on the metrics page has been updated to fetch data **only from PostgreSQL** based on the user's selected time period and repositories. This eliminates external API calls during refresh and provides faster, filtered data display.

## **🎯 Key Changes**

### **1. Updated Backend Routes** (`routes.py`)

#### **Modified `manual_refresh_data()` Function**
- **Before**: Triggered external API data collection (GitHub, Jira, SonarCube)
- **After**: Fetches filtered data from PostgreSQL only
- **Filtering**: By team ID, days parameter, and selected repositories
- **Speed**: Much faster (milliseconds vs minutes)

#### **New API Endpoint: `/api/refresh-postgres-data/<team_id>`**
- **Purpose**: AJAX-compatible PostgreSQL data refresh
- **Input**: `{"days": 30}` in JSON body
- **Output**: Filtered metrics with statistics
- **Repository Filtering**: Only returns data for selected repositories

### **2. Updated Frontend** (`templates/metrics.html`)

#### **Enhanced `refreshData()` Function**
- **Loading State**: Shows spinner during refresh
- **Error Handling**: Displays helpful error messages
- **User Feedback**: Confirms successful refresh with metrics count

#### **Improved UI Information**
- **Refresh Button**: Clear indication of PostgreSQL-only operation
- **Status Card**: Explains filtering behavior
- **Time Filter**: Integrates with days dropdown selection

## **🔄 How It Works**

### **User Flow**
1. User selects time period from "Show last" dropdown (7, 14, 30, 60, 180, 360 days)
2. User clicks "Refresh Data" button
3. System queries PostgreSQL with filters:
   - Team ID = selected team
   - Timestamp >= (current_date - selected_days)
   - Repository = any selected repository
4. Filtered data displays immediately

### **Repository Filtering Logic**
```python
# Get selected repositories for this team
selected_repositories = Repository.query.filter_by(team_id=team_id, selected=True).all()
selected_repo_names = [repo.name for repo in selected_repositories]

# Filter GitHub metrics by repository
for metric in github_metrics_raw:
    metadata = metric.get('metadata', {})
    repo_name = metadata.get('repository', '')
    
    # Include if no repository specified OR repository is selected
    if not repo_name or repo_name in selected_repo_names:
        github_metrics_filtered.append(metric)
```

### **Date Filtering**
```python
# PostgreSQL service handles date filtering
github_metrics_raw = postgresql_metrics_service.get_team_metrics(
    team_id=team_id, 
    source='github', 
    days=days_filter  # Only last N days
)
```

## **📊 Benefits**

### **1. Performance**
- **Fast Response**: No external API calls during refresh
- **Instant Results**: Data from local PostgreSQL database
- **No Timeouts**: Eliminates API rate limiting issues

### **2. User Experience**
- **Predictable Behavior**: Always shows data for selected period
- **Clear Feedback**: User knows exactly what data is being shown
- **Repository Focus**: Only shows metrics for selected repositories

### **3. Data Consistency**
- **Single Source**: All data comes from PostgreSQL
- **Filtered View**: Matches user's selection criteria
- **Real-time**: Shows current state of filtered data

## **🎮 Usage Examples**

### **Scenario 1: View Last 7 Days**
```
1. Select "7 days" from dropdown
2. Click "Refresh Data"
3. System shows: GitHub, Jira, SonarCube metrics from last 7 days
4. Only for selected repositories
```

### **Scenario 2: View Last 6 Months**
```
1. Select "180 days" from dropdown  
2. Click "Refresh Data"
3. System shows: 6 months of historical data from PostgreSQL
4. Filtered by team and repositories
```

### **Scenario 3: No Selected Repositories**
```
1. User clicks "Refresh Data"
2. System shows warning: "No repositories selected"
3. Redirects to Repository Management for selection
```

## **🔧 Technical Implementation**

### **Route Changes**
```python
@main_bp.route('/refresh-data/<int:team_id>', methods=['POST'])
def manual_refresh_data(team_id):
    """PostgreSQL-only refresh endpoint for metrics display"""
    days_filter = int(request.form.get('days', 30))
    
    # Get selected repositories
    selected_repositories = Repository.query.filter_by(team_id=team_id, selected=True).all()
    
    # Fetch from PostgreSQL with filtering
    github_metrics_raw = postgresql_metrics_service.get_team_metrics(
        team_id=team_id, source='github', days=days_filter
    )
    
    # Additional repository filtering
    # ... filter logic ...
    
    return redirect(url_for('main.metrics', days=days_filter))
```

### **Frontend Changes**
```javascript
function refreshData() {
    const selectedDays = document.getElementById('daysFilter').value;
    
    // Show loading state
    refreshButton.innerHTML = '<i class="bi bi-spinner"></i> Refreshing...';
    
    // Call PostgreSQL refresh
    fetch(`/refresh-data/{{ team.id }}`, {
        method: 'POST',
        body: formData
    })
    .then(response => {
        window.location.href = `/metrics?days=${selectedDays}`;
    });
}
```

## **⚠️ Important Notes**

### **Data Collection vs Data Display**
- **Data Collection**: Still uses external APIs (runs via batch jobs)
- **Data Display**: Uses PostgreSQL filtering (refresh button)
- **Separation**: Clear distinction between collection and viewing

### **Repository Requirements**
- **Must Have**: At least one repository selected for the team
- **Error Handling**: Shows warning if no repositories selected
- **Management**: Use Repository Management tab to select repositories

### **Time Period Filtering**
- **Applied During**: PostgreSQL query (not after data retrieval)
- **Efficient**: Only fetches data within date range
- **Flexible**: Supports multiple time periods (7 days to 1 year)

## **🚀 Next Steps**

1. **Test the functionality** with different time periods
2. **Verify repository filtering** works correctly
3. **Check performance** with large datasets
4. **Monitor user feedback** on new behavior

The refresh functionality now provides a fast, filtered view of PostgreSQL data based on user selections, while maintaining the comprehensive data collection through scheduled batch jobs. 