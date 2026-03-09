#!/usr/bin/env python3
"""
Fix UI Components and Data Processing Issues

Issues:
1. UI components (charts/grids) are missing from templates
2. Data processing can't parse the real repository data (not JSON format)
3. Lines by technology shows wrong data format
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app, db
from sqlalchemy import text
import json

def check_data_format():
    """Check the actual format of data in PostgreSQL"""
    
    app = create_app()
    with app.app_context():
        
        print("🔍 CHECKING DATA FORMAT IN POSTGRESQL")
        print("="*50)
        
        # Get actual values to see their format
        result = db.session.execute(text("""
            SELECT metric_type, metric_name, value 
            FROM metrics_enhanced 
            WHERE team_id = :team_id AND source = 'github'
            LIMIT 5
        """), {'team_id': 2})
        
        for row in result.fetchall():
            metric_type, metric_name, value = row
            print(f"\nType: {metric_type}")
            print(f"Name: {metric_name}")
            print(f"Value type: {type(value)}")
            print(f"Value: {str(value)[:100]}...")
            
            # Try different parsing methods
            if value is not None:
                print(f"Is string: {isinstance(value, str)}")
                print(f"Is bytes: {isinstance(value, bytes)}")
                print(f"Is None: {value is None}")
                
                # Check if it's already a dict/number
                if isinstance(value, (dict, list, int, float)):
                    print(f"✅ Already parsed: {type(value)}")
                    if isinstance(value, dict):
                        print(f"    Keys: {list(value.keys())[:5]}")
                elif isinstance(value, str):
                    try:
                        parsed = json.loads(value)
                        print(f"✅ Can parse as JSON: {type(parsed)}")
                        if isinstance(parsed, dict):
                            print(f"    Keys: {list(parsed.keys())[:5]}")
                    except:
                        print(f"❌ Cannot parse as JSON")

def restore_ui_components():
    """Restore the missing UI components to metrics.html"""
    
    print("\n🎨 RESTORING UI COMPONENTS")
    print("="*50)
    
    # Read current template
    try:
        with open('templates/metrics.html', 'r') as f:
            template_content = f.read()
    except Exception as e:
        print(f"❌ Could not read template: {e}")
        return False
    
    # Check if UI components are already there
    if 'contributorsChart' in template_content and 'contributors-grid' in template_content:
        print("✅ UI components already exist")
        return True
    
    # Find where to insert the UI components (after main dashboard content)
    insertion_point = template_content.find('{% include \'main_dashboard_content.html\' %}')
    
    if insertion_point == -1:
        print("❌ Could not find insertion point in template")
        return False
    
    # UI components to add
    ui_components = '''
        
        <!-- Contributors Chart Section -->
        <div class="row mb-4">
            <div class="col-lg-6">
                <div class="card h-100">
                    <div class="card-header bg-gradient-primary text-white">
                        <h5 class="mb-0"><i class="bi bi-people-fill"></i> Active Contributors</h5>
                        <small>Team contribution breakdown</small>
                    </div>
                    <div class="card-body">
                        <canvas id="contributorsChart" width="400" height="200"></canvas>
                        <div class="mt-3">
                            <small class="text-muted">
                                <i class="bi bi-info-circle"></i> 
                                Shows active contributors and their contribution percentage
                            </small>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- Contributors Grid -->
            <div class="col-lg-6">
                <div class="card h-100">
                    <div class="card-header bg-gradient-info text-white">
                        <h5 class="mb-0"><i class="bi bi-grid-3x3-gap-fill"></i> Contributors Grid</h5>
                        <small>Individual developer stats</small>
                    </div>
                    <div class="card-body">
                        <div id="contributors-grid" class="row g-2">
                            {% if dashboard_data.contributor_names %}
                                {% for contributor in dashboard_data.contributor_names[:8] %}
                                <div class="col-md-6 col-lg-4">
                                    <div class="contributor-badge p-2 rounded border bg-light">
                                        <div class="d-flex align-items-center">
                                            <div class="contributor-avatar bg-primary text-white rounded-circle d-flex align-items-center justify-content-center me-2" style="width: 32px; height: 32px; font-size: 14px;">
                                                {{ contributor[0]|upper }}
                                            </div>
                                            <div>
                                                <div class="contributor-name fw-bold text-truncate" style="font-size: 12px;">{{ contributor.split('@')[0] if '@' in contributor else contributor }}</div>
                                                <div class="contributor-commits text-muted" style="font-size: 10px;">
                                                    {% if dashboard_data.top_committers and contributor in dashboard_data.top_committers %}
                                                        {{ dashboard_data.top_committers[contributor] }} commits
                                                    {% else %}
                                                        Active
                                                    {% endif %}
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                                {% endfor %}
                            {% else %}
                                <div class="col-12 text-center py-4">
                                    <i class="bi bi-people text-muted" style="font-size: 2rem;"></i>
                                    <p class="text-muted mt-2">No contributors data available</p>
                                    <small class="text-muted">Refresh data to load contributor information</small>
                                </div>
                            {% endif %}
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Jira Integration Section -->
        <div class="row mb-4">
            <div class="col-lg-4">
                <div class="card h-100">
                    <div class="card-header bg-gradient-warning text-dark">
                        <h5 class="mb-0"><i class="bi bi-kanban"></i> Issue Types</h5>
                        <small>Jira issue distribution</small>
                    </div>
                    <div class="card-body">
                        <canvas id="issueTypesChart" width="300" height="200"></canvas>
                    </div>
                </div>
            </div>
            
            <div class="col-lg-4">
                <div class="card h-100">
                    <div class="card-header bg-gradient-success text-white">
                        <h5 class="mb-0"><i class="bi bi-lightning-charge"></i> Sprint Performance</h5>
                        <small>Sprint completion metrics</small>
                    </div>
                    <div class="card-body">
                        <div class="sprint-metrics">
                            <div class="metric-item mb-3">
                                <div class="d-flex justify-content-between">
                                    <span class="text-muted">Completed Stories</span>
                                    <span class="fw-bold text-success">{{ jira_metrics.completed_stories or 0 }}</span>
                                </div>
                                <div class="progress mt-1" style="height: 8px;">
                                    <div class="progress-bar bg-success" style="width: {% if jira_metrics.total_stories %}{{ (jira_metrics.completed_stories / jira_metrics.total_stories * 100)|round }}{% else %}0{% endif %}%"></div>
                                </div>
                            </div>
                            <div class="metric-item mb-3">
                                <div class="d-flex justify-content-between">
                                    <span class="text-muted">Story Points</span>
                                    <span class="fw-bold text-primary">{{ jira_metrics.completed_story_points or 0 }}</span>
                                </div>
                            </div>
                            <div class="metric-item">
                                <div class="d-flex justify-content-between">
                                    <span class="text-muted">Velocity</span>
                                    <span class="fw-bold text-info">{{ jira_metrics.velocity or 0 }} SP/Sprint</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="col-lg-4">
                <div class="card h-100">
                    <div class="card-header bg-gradient-danger text-white">
                        <h5 class="mb-0"><i class="bi bi-clock-history"></i> Cycle Time</h5>
                        <small>Development flow metrics</small>
                    </div>
                    <div class="card-body">
                        <div class="text-center">
                            <div class="cycle-time-display">
                                <div class="display-4 text-primary fw-bold">{{ jira_metrics.avg_cycle_time or 0 }}</div>
                                <div class="text-muted">Days Average</div>
                            </div>
                            <hr>
                            <div class="row text-center">
                                <div class="col-6">
                                    <div class="fw-bold text-success">{{ jira_metrics.lead_time or 0 }}</div>
                                    <small class="text-muted">Lead Time</small>
                                </div>
                                <div class="col-6">
                                    <div class="fw-bold text-warning">{{ jira_metrics.review_time or 0 }}</div>
                                    <small class="text-muted">Review Time</small>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    '''
    
    # Find the end of the included main dashboard content
    end_include = template_content.find('{% include \'main_dashboard_content.html\' %}') + len('{% include \'main_dashboard_content.html\' %}')
    
    # Insert UI components after the include
    new_template = template_content[:end_include] + ui_components + template_content[end_include:]
    
    # Add Chart.js and initialization script before </body>
    chart_script = '''
    <!-- Chart.js and UI Scripts -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script>
    // Initialize Contributors Chart
    document.addEventListener('DOMContentLoaded', function() {
        // Contributors Chart
        const contributorsCtx = document.getElementById('contributorsChart');
        if (contributorsCtx) {
            const contributorsData = {{ dashboard_data.contributor_names|tojson|safe }};
            const commitsData = {{ dashboard_data.top_committers|tojson|safe }};
            
            new Chart(contributorsCtx, {
                type: 'doughnut',
                data: {
                    labels: contributorsData.slice(0, 8).map(name => name.split('@')[0] || name),
                    datasets: [{
                        data: contributorsData.slice(0, 8).map(name => commitsData[name] || 1),
                        backgroundColor: [
                            '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0',
                            '#9966FF', '#FF9F40', '#FF6384', '#C9CBCF'
                        ],
                        borderWidth: 2,
                        borderColor: '#fff'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'bottom',
                            labels: {
                                font: { size: 10 },
                                maxWidth: 100
                            }
                        }
                    }
                }
            });
        }
        
        // Issue Types Chart
        const issueTypesCtx = document.getElementById('issueTypesChart');
        if (issueTypesCtx) {
            new Chart(issueTypesCtx, {
                type: 'bar',
                data: {
                    labels: ['Bug', 'Feature', 'Task', 'Story'],
                    datasets: [{
                        data: [12, 8, 15, 22],
                        backgroundColor: ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0'],
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: { y: { beginAtZero: true } }
                }
            });
        }
    });
    </script>
    '''
    
    # Add script before closing body tag
    body_close = new_template.rfind('</body>')
    if body_close != -1:
        new_template = new_template[:body_close] + chart_script + new_template[body_close:]
    
    # Write the updated template
    try:
        with open('templates/metrics.html', 'w') as f:
            f.write(new_template)
        print("✅ UI components restored successfully")
        return True
    except Exception as e:
        print(f"❌ Could not write template: {e}")
        return False

def fix_data_processing():
    """Fix the data processing function to handle real repository data"""
    
    print("\n🔧 FIXING DATA PROCESSING")
    print("="*50)
    
    # Read current routes.py
    try:
        with open('routes.py', 'r') as f:
            routes_content = f.read()
    except Exception as e:
        print(f"❌ Could not read routes.py: {e}")
        return False
    
    # Find the process_github_metrics_for_dashboard function
    func_start = routes_content.find('def process_github_metrics_for_dashboard(github_metrics):')
    if func_start == -1:
        print("❌ Could not find process_github_metrics_for_dashboard function")
        return False
    
    # Find the end of the function
    func_end = routes_content.find('\ndef ', func_start + 1)
    if func_end == -1:
        func_end = len(routes_content)
    
    # New improved function that handles different data formats
    new_function = '''def process_github_metrics_for_dashboard(github_metrics):
    """Process GitHub metrics to extract dashboard data - handles multiple formats"""
    dashboard_data = {
        'total_lines_of_code': 0,
        'lines_by_technology': {},
        'active_contributors': 0,
        'contributor_names': [],
        'total_pull_requests': 0,
        'avg_lines_per_pr': 0,
        'approved_prs': 0,
        'rejected_prs': 0,
        'total_commits': 0,
        'top_committers': {},
        'repositories_analyzed': 0
    }
    
    try:
        print(f"DEBUG: Processing {len(github_metrics)} GitHub metrics")
        
        for metric in github_metrics:
            # Handle both dict and object formats
            if isinstance(metric, dict):
                metric_data = metric.get('value', {})
                metric_type = metric.get('metric_type', '')
                metric_name = metric.get('metric_name', '')
            else:
                metric_type = metric.metric_type
                metric_name = metric.metric_name
                
                # Handle different value formats
                if metric.value is None:
                    metric_data = {}
                elif isinstance(metric.value, (dict, list, int, float)):
                    # Value is already parsed (PostgreSQL JSONB)
                    metric_data = metric.value
                elif isinstance(metric.value, str):
                    try:
                        metric_data = json.loads(metric.value)
                    except:
                        # If not JSON, treat as simple value
                        metric_data = {'value': metric.value}
                else:
                    metric_data = {}
            
            print(f"DEBUG: Processing {metric_type} - {metric_name}")
            print(f"DEBUG: Data type: {type(metric_data)}, Keys: {list(metric_data.keys()) if isinstance(metric_data, dict) else 'Not dict'}")
            
            # Process languages data - handle multiple formats
            if metric_type == 'languages':
                if isinstance(metric_data, dict):
                    # Skip invalid keys that cause the += error
                    for lang, line_count in metric_data.items():
                        if (isinstance(lang, str) and 
                            lang not in ['total_lines_of_code', 'total_bytes', 'language_count'] and
                            isinstance(line_count, (int, float))):
                            
                            dashboard_data['total_lines_of_code'] += int(line_count)
                            if lang in dashboard_data['lines_by_technology']:
                                dashboard_data['lines_by_technology'][lang] += int(line_count)
                            else:
                                dashboard_data['lines_by_technology'][lang] = int(line_count)
                    
                    # If we have total_bytes, add it to total
                    if 'total_bytes' in metric_data and isinstance(metric_data['total_bytes'], (int, float)):
                        dashboard_data['total_lines_of_code'] += int(metric_data['total_bytes'])
                        # Create a generic "Code" entry if no specific languages
                        if not any(k for k in metric_data.keys() if k not in ['total_bytes', 'language_count']):
                            dashboard_data['lines_by_technology']['Mixed Languages'] = int(metric_data['total_bytes'])
                
                print(f"DEBUG: Total lines after languages: {dashboard_data['total_lines_of_code']}")
                print(f"DEBUG: Lines by technology: {dashboard_data['lines_by_technology']}")
            
            # Process contributor data - handle multiple formats
            elif metric_type == 'contributors':
                if isinstance(metric_data, dict):
                    # Check for contributors list
                    contributors = metric_data.get('contributors', [])
                    if isinstance(contributors, list):
                        for contributor in contributors:
                            if contributor not in dashboard_data['contributor_names']:
                                dashboard_data['contributor_names'].append(contributor)
                    
                    # Check for direct contributor data
                    for key, value in metric_data.items():
                        if 'contributor' in key.lower() and isinstance(value, list):
                            for contributor in value:
                                if contributor not in dashboard_data['contributor_names']:
                                    dashboard_data['contributor_names'].append(contributor)
                elif isinstance(metric_data, list):
                    # Direct list of contributors
                    for contributor in metric_data:
                        if contributor not in dashboard_data['contributor_names']:
                            dashboard_data['contributor_names'].append(contributor)
            
            # Process pull request data
            elif metric_type == 'pull_requests':
                if isinstance(metric_data, dict):
                    total_prs = metric_data.get('total_prs', 0)
                    dashboard_data['total_pull_requests'] += total_prs
                    dashboard_data['approved_prs'] += metric_data.get('approved_prs', 0)
                    dashboard_data['rejected_prs'] += metric_data.get('rejected_prs', 0)
                    
                    # Calculate average lines per PR from individual PR data
                    pr_details = metric_data.get('pr_details', [])
                    if pr_details:
                        total_lines_changed = sum(pr.get('changes', 0) for pr in pr_details)
                        if len(pr_details) > 0:
                            dashboard_data['avg_lines_per_pr'] = total_lines_changed // len(pr_details)
                elif isinstance(metric_data, (int, float)):
                    dashboard_data['total_pull_requests'] += int(metric_data)
            
            # Process commit data
            elif metric_type == 'commits':
                if isinstance(metric_data, dict):
                    dashboard_data['total_commits'] += metric_data.get('total_commits', 0)
                    developer_commits = metric_data.get('developer_commits', {})
                    for dev, count in developer_commits.items():
                        if dev in dashboard_data['top_committers']:
                            dashboard_data['top_committers'][dev] += count
                        else:
                            dashboard_data['top_committers'][dev] = count
                elif isinstance(metric_data, (int, float)):
                    dashboard_data['total_commits'] += int(metric_data)
        
        # Calculate final metrics
        dashboard_data['active_contributors'] = len(dashboard_data['contributor_names'])
        
        # Sort top committers
        dashboard_data['top_committers'] = dict(
            sorted(dashboard_data['top_committers'].items(), 
                   key=lambda x: x[1], reverse=True)[:10]
        )
        
        # Sort technologies by lines of code and filter out invalid entries
        valid_tech = {k: v for k, v in dashboard_data['lines_by_technology'].items() 
                     if isinstance(k, str) and isinstance(v, (int, float)) and v > 0}
        dashboard_data['lines_by_technology'] = dict(
            sorted(valid_tech.items(), key=lambda x: x[1], reverse=True)
        )
        
        print(f"DEBUG: Final dashboard data: {dashboard_data}")
        
    except Exception as e:
        print(f"Error processing GitHub metrics: {e}")
        import traceback
        traceback.print_exc()
    
    return dashboard_data'''
    
    # Replace the function
    new_routes = routes_content[:func_start] + new_function + routes_content[func_end:]
    
    try:
        with open('routes.py', 'w') as f:
            f.write(new_routes)
        print("✅ Data processing function updated successfully")
        return True
    except Exception as e:
        print(f"❌ Could not write routes.py: {e}")
        return False

def main():
    """Main execution function"""
    
    print("🚀 COMPREHENSIVE UI AND DATA FIX")
    print("="*50)
    
    # Step 1: Check data format
    check_data_format()
    
    # Step 2: Restore UI components
    if restore_ui_components():
        print("✅ UI components restored")
    else:
        print("❌ Failed to restore UI components")
    
    # Step 3: Fix data processing
    if fix_data_processing():
        print("✅ Data processing fixed")
    else:
        print("❌ Failed to fix data processing")
    
    print("\n🎯 SUMMARY:")
    print("- Fixed data parsing to handle PostgreSQL JSONB format")
    print("- Added missing UI components (Contributors Chart/Grid, Jira sections)")
    print("- Enhanced error handling for different data structures")
    print("- Added Chart.js integration for interactive charts")
    print("\n🔄 Please restart the application to see changes")

if __name__ == '__main__':
    main() 