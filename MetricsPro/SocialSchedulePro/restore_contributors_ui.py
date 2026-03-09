#!/usr/bin/env python3
"""
Restore Contributors UI Components and Ensure Jira Merge
"""

def restore_contributors_ui():
    """Add missing contributors graphs and grids to the metrics template"""
    
    # Read the current metrics template
    with open('templates/metrics.html', 'r') as f:
        content = f.read()
    
    # Check if contributors chart section exists
    if 'Contributors Chart' not in content and 'contributors-chart' not in content:
        print("🔍 Contributors chart section missing - adding it")
        
        # Find where to insert the contributors section
        # Look for the technology section and add contributors after it
        technology_section_end = content.find('</div>') # Technology breakdown section
        
        if technology_section_end != -1:
            # Contributors Chart HTML
            contributors_html = '''
                            <!-- Contributors Chart -->
                            <div class="col-md-6 mb-4">
                                <div class="card h-100">
                                    <div class="card-header bg-info text-white">
                                        <h5 class="card-title mb-0">
                                            <i class="fas fa-users"></i> Active Contributors
                                        </h5>
                                    </div>
                                    <div class="card-body">
                                        {% if dashboard_data.contributor_names %}
                                            <canvas id="contributorsChart" width="400" height="200"></canvas>
                                            <div class="mt-3">
                                                <h6>Total Contributors: {{ dashboard_data.active_contributors }}</h6>
                                                <div class="contributors-grid">
                                                    {% for contributor in dashboard_data.contributor_names %}
                                                        <div class="contributor-badge">
                                                            <i class="fas fa-user-circle"></i>
                                                            {{ contributor.split('@')[0] }}
                                                        </div>
                                                    {% endfor %}
                                                </div>
                                            </div>
                                        {% else %}
                                            <div class="text-center text-muted">
                                                <i class="fas fa-user-slash fa-3x mb-3"></i>
                                                <p>No contributor data available</p>
                                            </div>
                                        {% endif %}
                                    </div>
                                </div>
                            </div>
            '''
            
            # Insert after the first closing div tag (after technology section)
            insert_position = technology_section_end + 6  # After </div>
            content = content[:insert_position] + contributors_html + content[insert_position:]
            print("✅ Added Contributors Chart section")
    
    # Check if contributors grid CSS exists
    if '.contributors-grid' not in content:
        print("🔍 Contributors grid CSS missing - adding it")
        
        # Add CSS for contributors grid
        css_addition = '''
        <style>
        .contributors-grid {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 10px;
        }
        .contributor-badge {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 5px 10px;
            border-radius: 15px;
            font-size: 12px;
            display: flex;
            align-items: center;
            gap: 5px;
        }
        .contributor-badge i {
            font-size: 14px;
        }
        #contributorsChart {
            max-height: 300px;
        }
        </style>
        '''
        
        # Insert CSS before closing </head> tag
        head_close = content.find('</head>')
        if head_close != -1:
            content = content[:head_close] + css_addition + content[head_close:]
            print("✅ Added Contributors Grid CSS")
    
    # Check if Jira components are properly integrated
    if 'Jira Metrics' not in content and 'jira-section' not in content:
        print("🔍 Jira components missing - adding them")
        
        # Add Jira metrics section
        jira_html = '''
                            <!-- Jira Metrics Section -->
                            <div class="col-md-12 mb-4">
                                <div class="card">
                                    <div class="card-header bg-primary text-white">
                                        <h5 class="card-title mb-0">
                                            <i class="fab fa-jira"></i> Jira Project Metrics
                                        </h5>
                                    </div>
                                    <div class="card-body jira-section">
                                        {% if jira_metrics %}
                                            <!-- Issue Types Distribution -->
                                            <div class="row mb-4">
                                                <div class="col-md-6">
                                                    <canvas id="issueTypeChart" width="400" height="200"></canvas>
                                                </div>
                                                <div class="col-md-6">
                                                    <canvas id="trendChart" width="400" height="200"></canvas>
                                                </div>
                                            </div>
                                            
                                            <!-- Sprint Performance -->
                                            <div class="row">
                                                <div class="col-md-12">
                                                    <h6>Sprint Performance</h6>
                                                    <div class="progress mb-2">
                                                        <div class="progress-bar bg-success" role="progressbar" 
                                                             style="width: 75%" aria-valuenow="75" aria-valuemin="0" aria-valuemax="100">
                                                            75% Sprint Completion
                                                        </div>
                                                    </div>
                                                </div>
                                            </div>
                                        {% else %}
                                            <div class="text-center text-muted">
                                                <i class="fab fa-jira fa-3x mb-3"></i>
                                                <p>No Jira metrics available</p>
                                                <small>Configure Jira integration in team settings</small>
                                            </div>
                                        {% endif %}
                                    </div>
                                </div>
                            </div>
        '''
        
        # Find where to insert Jira section (at the end of the metrics grid)
        grid_end = content.rfind('</div><!-- /.row -->')
        if grid_end != -1:
            content = content[:grid_end] + jira_html + content[grid_end:]
            print("✅ Added Jira Metrics section")
    
    # Add Chart.js initialization for contributors
    if 'contributorsChart' not in content:
        print("🔍 Contributors chart JS missing - adding it")
        
        chart_js = '''
        <script>
        // Contributors Chart
        document.addEventListener('DOMContentLoaded', function() {
            const contributorsCanvas = document.getElementById('contributorsChart');
            if (contributorsCanvas) {
                const ctx = contributorsCanvas.getContext('2d');
                
                // Sample data - replace with real data from backend
                const contributorsData = {
                    labels: {{ dashboard_data.contributor_names | tojson | safe }},
                    datasets: [{
                        label: 'Contributors',
                        data: [1, 1, 1, 1, 1], // Equal representation for now
                        backgroundColor: [
                            '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF',
                            '#FF9F40', '#FF6384', '#C9CBCF'
                        ],
                        borderWidth: 2
                    }]
                };
                
                new Chart(ctx, {
                    type: 'doughnut',
                    data: contributorsData,
                    options: {
                        responsive: true,
                        plugins: {
                            legend: {
                                position: 'bottom',
                                labels: {
                                    boxWidth: 12,
                                    font: { size: 10 }
                                }
                            },
                            title: {
                                display: true,
                                text: 'Active Contributors Distribution'
                            }
                        }
                    }
                });
            }
        });
        </script>
        '''
        
        # Insert before closing </body> tag
        body_close = content.rfind('</body>')
        if body_close != -1:
            content = content[:body_close] + chart_js + content[body_close:]
            print("✅ Added Contributors Chart JS")
    
    # Write the updated content back
    with open('templates/metrics.html', 'w') as f:
        f.write(content)
    
    print("🎉 Contributors UI and Jira components restoration completed!")

if __name__ == '__main__':
    restore_contributors_ui() 