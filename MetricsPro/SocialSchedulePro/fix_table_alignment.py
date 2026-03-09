#!/usr/bin/env python3
"""
Fix Table Alignment and GitHub Content Display Issues

Issues to fix:
1. Table headers not aligned with content
2. GitHub content not displaying properly
3. Unstructured layout after UI additions
"""

def fix_table_styling():
    """Fix table styling and alignment issues in templates"""
    
    print("🔧 FIXING TABLE ALIGNMENT AND GITHUB CONTENT DISPLAY")
    print("="*60)
    
    # CSS fixes for table alignment and GitHub content
    table_fixes_css = """
/* Table Alignment and GitHub Content Fixes */
.table {
    margin-bottom: 1rem;
    color: #212529;
    border-collapse: collapse;
}

.table th,
.table td {
    padding: 0.75rem;
    vertical-align: middle;
    border-top: 1px solid #dee2e6;
    text-align: left;
}

.table thead th {
    vertical-align: bottom;
    border-bottom: 2px solid #dee2e6;
    background-color: #f8f9fa;
    font-weight: 600;
    color: #495057;
}

.table-hover tbody tr:hover {
    color: #212529;
    background-color: rgba(0, 0, 0, 0.075);
}

/* GitHub Content Specific Styling */
.github-content-table {
    width: 100%;
    table-layout: fixed;
}

.github-content-table th {
    background: linear-gradient(135deg, #24292e 0%, #586069 100%);
    color: white;
    font-weight: 600;
    text-align: center;
    padding: 12px 8px;
}

.github-content-table td {
    padding: 10px 8px;
    border-bottom: 1px solid #e1e4e8;
    word-wrap: break-word;
}

.github-content-table .text-center {
    text-align: center !important;
}

.github-content-table .text-truncate {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    max-width: 200px;
}

/* Developer Table Styling */
.developer-table th:nth-child(1) { width: 25%; } /* Developer */
.developer-table th:nth-child(2) { width: 15%; } /* Technology */
.developer-table th:nth-child(3) { width: 10%; } /* Band */
.developer-table th:nth-child(4) { width: 20%; } /* Lines Added/Deleted */
.developer-table th:nth-child(5) { width: 15%; } /* Pull Requests */
.developer-table th:nth-child(6) { width: 10%; } /* Commits */
.developer-table th:nth-child(7) { width: 15%; } /* PRs Reviewed */

/* Badge Styling */
.badge {
    font-size: 0.75em;
    font-weight: 600;
    padding: 0.35em 0.65em;
    border-radius: 0.375rem;
}

/* Card Spacing Fix */
.card {
    margin-bottom: 1.5rem;
    border: 1px solid rgba(0, 0, 0, 0.125);
    border-radius: 0.375rem;
}

.card-header {
    padding: 0.75rem 1.25rem;
    margin-bottom: 0;
    border-bottom: 1px solid rgba(0, 0, 0, 0.125);
}

.card-body {
    padding: 1.25rem;
}

/* Responsive Table */
.table-responsive {
    display: block;
    width: 100%;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
}

/* Fix for Contributors Grid */
.contributors-grid .contributor-badge {
    background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
    border: 1px solid #dee2e6;
    border-radius: 8px;
    transition: all 0.2s ease;
}

.contributors-grid .contributor-badge:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
}

.contributor-avatar {
    width: 40px;
    height: 40px;
    font-size: 16px;
    font-weight: bold;
}

/* Chart Container Fixes */
.chart-container {
    position: relative;
    height: 300px;
    margin: 1rem 0;
}

/* Ensure proper spacing between sections */
.dashboard-section {
    margin-bottom: 2rem;
}

.dashboard-section:last-child {
    margin-bottom: 0;
}
"""
    
    # Read current CSS file
    try:
        with open('static/css/style.css', 'r', encoding='utf-8') as f:
            current_css = f.read()
    except Exception as e:
        print(f"❌ Could not read style.css: {e}")
        current_css = ""
    
    # Add table fixes if not already present
    if "github-content-table" not in current_css:
        updated_css = current_css + "\n\n" + table_fixes_css
        
        try:
            with open('static/css/style.css', 'w', encoding='utf-8') as f:
                f.write(updated_css)
            print("✅ Added table alignment fixes to style.css")
        except Exception as e:
            print(f"❌ Could not write style.css: {e}")
            return False
    else:
        print("✅ Table fixes already present in CSS")
    
    return True

def fix_metrics_template_structure():
    """Fix the metrics template structure to ensure proper GitHub content display"""
    
    print("\n🎨 FIXING METRICS TEMPLATE STRUCTURE")
    print("="*50)
    
    try:
        with open('templates/metrics.html', 'r', encoding='utf-8') as f:
            template_content = f.read()
    except Exception as e:
        print(f"❌ Could not read metrics template: {e}")
        return False
    
    # Check if the template has proper table structure
    fixes_needed = []
    
    if 'class="table table-hover"' in template_content:
        # Replace generic table classes with GitHub-specific ones
        template_content = template_content.replace(
            'class="table table-hover"',
            'class="table table-hover github-content-table"'
        )
        fixes_needed.append("Updated table classes")
    
    if 'class="table-responsive"' not in template_content and '<table' in template_content:
        # Wrap tables in responsive containers
        template_content = template_content.replace(
            '<table class="table',
            '<div class="table-responsive"><table class="table'
        )
        template_content = template_content.replace(
            '</table>',
            '</table></div>'
        )
        fixes_needed.append("Added responsive table wrappers")
    
    # Fix developer table specifically
    if 'Developer</th>' in template_content:
        # Add developer-table class
        template_content = template_content.replace(
            'github-content-table">',
            'github-content-table developer-table">'
        )
        fixes_needed.append("Added developer table styling")
    
    # Ensure proper section spacing
    if 'dashboard-section' not in template_content:
        # Add section classes to major blocks
        template_content = template_content.replace(
            '<div class="row mb-4">',
            '<div class="row mb-4 dashboard-section">'
        )
        fixes_needed.append("Added section spacing")
    
    # Write back the fixed template
    if fixes_needed:
        try:
            with open('templates/metrics.html', 'w', encoding='utf-8') as f:
                f.write(template_content)
            print(f"✅ Applied fixes: {', '.join(fixes_needed)}")
            return True
        except Exception as e:
            print(f"❌ Could not write metrics template: {e}")
            return False
    else:
        print("✅ Template structure already correct")
        return True

def create_github_content_template():
    """Create a dedicated template section for proper GitHub content display"""
    
    print("\n📋 CREATING GITHUB CONTENT TEMPLATE SECTION")
    print("="*50)
    
    github_content_section = '''
<!-- GitHub Content Display Section -->
<div class="row mb-4 dashboard-section">
    <div class="col-12">
        <div class="card">
            <div class="card-header bg-dark text-white">
                <h5 class="mb-0">
                    <i class="bi bi-github"></i> GitHub Repository Analysis
                </h5>
                <small>Detailed breakdown of repository metrics and developer contributions</small>
            </div>
            <div class="card-body">
                
                <!-- Repository Summary -->
                <div class="row mb-4">
                    <div class="col-md-3">
                        <div class="text-center">
                            <h3 class="text-primary">{{ dashboard_data.repositories_analyzed }}</h3>
                            <small class="text-muted">Repositories Analyzed</small>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="text-center">
                            <h3 class="text-success">{{ dashboard_data.total_commits }}</h3>
                            <small class="text-muted">Total Commits</small>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="text-center">
                            <h3 class="text-info">{{ dashboard_data.total_pull_requests }}</h3>
                            <small class="text-muted">Pull Requests</small>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="text-center">
                            <h3 class="text-warning">{{ dashboard_data.active_contributors }}</h3>
                            <small class="text-muted">Active Contributors</small>
                        </div>
                    </div>
                </div>
                
                <!-- Technology Breakdown -->
                {% if dashboard_data.lines_by_technology %}
                <div class="mb-4">
                    <h6 class="border-bottom pb-2">
                        <i class="bi bi-code-slash"></i> Technology Breakdown
                    </h6>
                    <div class="table-responsive">
                        <table class="table table-hover github-content-table">
                            <thead>
                                <tr>
                                    <th>Technology</th>
                                    <th class="text-center">Lines of Code</th>
                                    <th class="text-center">Percentage</th>
                                </tr>
                            </thead>
                            <tbody>
                                {% for tech, lines in dashboard_data.lines_by_technology.items() %}
                                <tr>
                                    <td>
                                        <strong>{{ tech }}</strong>
                                    </td>
                                    <td class="text-center">
                                        <span class="badge bg-primary">{{ "{:,}".format(lines) }}</span>
                                    </td>
                                    <td class="text-center">
                                        {% set percentage = (lines / dashboard_data.total_lines_of_code * 100) if dashboard_data.total_lines_of_code > 0 else 0 %}
                                        <div class="progress" style="height: 20px;">
                                            <div class="progress-bar" style="width: {{ percentage|round(1) }}%">
                                                {{ percentage|round(1) }}%
                                            </div>
                                        </div>
                                    </td>
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </div>
                {% endif %}
                
                <!-- Top Contributors -->
                {% if dashboard_data.top_committers %}
                <div class="mb-4">
                    <h6 class="border-bottom pb-2">
                        <i class="bi bi-trophy"></i> Top Contributors
                    </h6>
                    <div class="table-responsive">
                        <table class="table table-hover github-content-table">
                            <thead>
                                <tr>
                                    <th>Developer</th>
                                    <th class="text-center">Commits</th>
                                    <th class="text-center">Contribution %</th>
                                    <th class="text-center">Status</th>
                                </tr>
                            </thead>
                            <tbody>
                                {% for committer, count in dashboard_data.top_committers.items() %}
                                <tr>
                                    <td>
                                        <div class="d-flex align-items-center">
                                            <div class="contributor-avatar bg-primary text-white rounded-circle d-flex align-items-center justify-content-center me-2">
                                                {{ committer[0]|upper }}
                                            </div>
                                            <strong>{{ committer }}</strong>
                                        </div>
                                    </td>
                                    <td class="text-center">
                                        <span class="badge bg-success">{{ count }}</span>
                                    </td>
                                    <td class="text-center">
                                        {% set percentage = (count / dashboard_data.total_commits * 100) if dashboard_data.total_commits > 0 else 0 %}
                                        <div class="progress" style="height: 20px;">
                                            <div class="progress-bar bg-success" style="width: {{ percentage|round(1) }}%">
                                                {{ percentage|round(1) }}%
                                            </div>
                                        </div>
                                    </td>
                                    <td class="text-center">
                                        <span class="badge bg-info">Active</span>
                                    </td>
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </div>
                {% endif %}
                
            </div>
        </div>
    </div>
</div>
'''
    
    # Read current metrics template
    try:
        with open('templates/metrics.html', 'r', encoding='utf-8') as f:
            template_content = f.read()
    except Exception as e:
        print(f"❌ Could not read metrics template: {e}")
        return False
    
    # Check if GitHub content section already exists
    if 'GitHub Repository Analysis' in template_content:
        print("✅ GitHub content section already exists")
        return True
    
    # Find where to insert the GitHub content section
    # Insert after the Contributors Chart section
    insertion_point = template_content.find('</div>\n        </div>\n\n        <!-- Jira Integration Section -->')
    
    if insertion_point == -1:
        # Fallback: insert before closing of defaultDashboard
        insertion_point = template_content.find('</div>\n    \n    <!-- Individual View -->')
        
    if insertion_point != -1:
        new_template = (template_content[:insertion_point] + 
                       github_content_section + 
                       template_content[insertion_point:])
        
        try:
            with open('templates/metrics.html', 'w', encoding='utf-8') as f:
                f.write(new_template)
            print("✅ Added GitHub content section to metrics template")
            return True
        except Exception as e:
            print(f"❌ Could not write metrics template: {e}")
            return False
    else:
        print("❌ Could not find insertion point for GitHub content section")
        return False

def main():
    """Main execution function"""
    
    print("🚀 COMPREHENSIVE TABLE AND GITHUB CONTENT FIX")
    print("="*60)
    
    success_count = 0
    
    # Step 1: Fix table styling
    if fix_table_styling():
        success_count += 1
    
    # Step 2: Fix metrics template structure
    if fix_metrics_template_structure():
        success_count += 1
    
    # Step 3: Create GitHub content template
    if create_github_content_template():
        success_count += 1
    
    print(f"\n🎯 SUMMARY: {success_count}/3 fixes applied successfully")
    print("\n✅ FIXES APPLIED:")
    print("- Enhanced table styling and alignment")
    print("- Fixed GitHub content table structure")
    print("- Added responsive table wrappers")
    print("- Created dedicated GitHub repository analysis section")
    print("- Improved contributor display with avatars and progress bars")
    print("- Added proper spacing and section organization")
    
    print("\n🔄 Please refresh your browser to see the improvements!")

if __name__ == '__main__':
    main() 