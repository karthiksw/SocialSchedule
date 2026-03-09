// Performance Insights - Charts JavaScript File

// Chart.js default configuration
Chart.defaults.responsive = true;
Chart.defaults.maintainAspectRatio = false;
Chart.defaults.plugins.legend.position = 'top';
Chart.defaults.plugins.legend.labels.usePointStyle = true;

// Color palette for consistent theming
const chartColors = {
    primary: '#007bff',
    secondary: '#6c757d',
    success: '#28a745',
    info: '#17a2b8',
    warning: '#ffc107',
    danger: '#dc3545',
    light: '#f8f9fa',
    dark: '#343a40'
};

// Chart instances storage
let chartInstances = {};

document.addEventListener('DOMContentLoaded', function() {
    // Initialize charts if data is available
    if (window.chartData) {
        initializeCharts();
    }
    
    // Setup view toggles
    setupContributorsViewToggle();
    setupLOCViewToggle();
});

function refreshMetrics(selectedRepos = []) {
    const daysFilter = document.getElementById('daysFilter').value;
    
    // Update URL with days filter
    const url = new URL(window.location.href);
    url.searchParams.set('days', daysFilter);
    window.history.pushState({}, '', url);
    
    // Show loading state
    const loadingOverlay = document.createElement('div');
    loadingOverlay.className = 'loading-overlay';
    loadingOverlay.innerHTML = '<div class="spinner-border text-primary" role="status"><span class="visually-hidden">Loading...</span></div>';
    document.body.appendChild(loadingOverlay);
    
    // Fetch updated metrics with days filter
    fetch(`/metrics?days=${daysFilter}`)
        .then(response => {
            if (!response.ok) {
                throw new Error('Failed to fetch metrics');
            }
            return response.text();
        })
        .then(html => {
            // Update the metrics content
            const parser = new DOMParser();
            const doc = parser.parseFromString(html, 'text/html');
            const newContent = doc.querySelector('.dashboard-content');
            if (newContent) {
                document.querySelector('.dashboard-content').innerHTML = newContent.innerHTML;
            }
            
            // Reinitialize charts with new data
            initializeMetricsCharts();
        })
        .catch(error => {
            console.error('Error refreshing metrics:', error);
            showAlert('Failed to refresh metrics. Please try again.', 'error');
        })
        .finally(() => {
            // Remove loading overlay
            document.body.removeChild(loadingOverlay);
        });
}

/**
 * Initialize all metrics charts
 */
function initializeMetricsCharts() {
    // Initialize GitHub charts
    if (document.getElementById('prChart')) {
        initializePRChart();
    }
    
    if (document.getElementById('contributorChart')) {
        initializeContributorChart();
    }
    
    // Initialize Jira charts
    if (document.getElementById('issueTypeChart')) {
        initializeIssueTypeChart();
    }
    
    if (document.getElementById('trendChart')) {
        initializeTrendChart();
    }
    
    // Initialize SonarCube charts
    if (document.getElementById('qualityChart')) {
        initializeQualityChart();
    }
    
    if (document.getElementById('securityChart')) {
        initializeSecurityChart();
    }
}

/**
 * Initialize Pull Request chart
 */
function initializePRChart() {
    const ctx = document.getElementById('prChart').getContext('2d');
    
    const sampleData = {
        labels: ['Open', 'Approved', 'Rejected', 'Draft'],
        datasets: [{
            label: 'Pull Requests',
            data: [12, 25, 3, 8],
            backgroundColor: [
                chartColors.info,
                chartColors.success,
                chartColors.danger,
                chartColors.warning
            ],
            borderWidth: 2,
            borderColor: '#fff'
        }]
    };
    
    chartInstances.prChart = new Chart(ctx, {
        type: 'doughnut',
        data: sampleData,
        options: {
            plugins: {
                title: {
                    display: true,
                    text: 'Pull Request Status Distribution'
                },
                legend: {
                    position: 'bottom'
                }
            }
        }
    });
}

/**
 * Initialize Contributor chart
 */
function initializeContributorChart() {
    const ctx = document.getElementById('contributorChart').getContext('2d');
    
    const sampleData = {
        labels: [],
        datasets: [{
            label: 'Commits',
            data: [],
            backgroundColor: chartColors.primary,
            borderColor: chartColors.primary,
            borderWidth: 1
        }]
    };
    
    chartInstances.contributorChart = new Chart(ctx, {
        type: 'bar',
        data: sampleData,
        options: {
            plugins: {
                title: {
                    display: true,
                    text: 'Developer Contributions'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Number of Commits'
                    }
                }
            }
        }
    });
}

/**
 * Initialize Issue Type chart
 */
function initializeIssueTypeChart() {
    const ctx = document.getElementById('issueTypeChart').getContext('2d');
    
    const sampleData = {
        labels: [],
        datasets: [{
            label: 'Issues',
            data: [],
            backgroundColor: [
                chartColors.primary,
                chartColors.danger,
                chartColors.success,
                chartColors.info
            ]
        }]
    };
    
    chartInstances.issueTypeChart = new Chart(ctx, {
        type: 'pie',
        data: sampleData,
        options: {
            plugins: {
                title: {
                    display: true,
                    text: 'Issues by Type'
                },
                legend: {
                    position: 'bottom'
                }
            }
        }
    });
}

/**
 * Initialize Trend chart
 */
function initializeTrendChart() {
    const ctx = document.getElementById('trendChart').getContext('2d');
    
    const sampleData = {
        labels: [],
        datasets: [{
            label: 'Open Issues',
            data: [],
            borderColor: chartColors.warning,
            backgroundColor: 'transparent',
            fill: false,
            tension: 0.1
        }, {
            label: 'Closed Issues',
            data: [],
            borderColor: chartColors.success,
            backgroundColor: 'transparent',
            fill: false,
            tension: 0.1
        }]
    };
    
    chartInstances.trendChart = new Chart(ctx, {
        type: 'line',
        data: sampleData,
        options: {
            plugins: {
                title: {
                    display: true,
                    text: 'Open vs Closed Issues Trend'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Number of Issues'
                    }
                }
            }
        }
    });
}

/**
 * Initialize Quality chart
 */
function initializeQualityChart() {
    const ctx = document.getElementById('qualityChart').getContext('2d');
    
    const sampleData = {
        labels: ['Code Smells', 'Duplications', 'Tech Debt (hrs)', 'Coverage %'],
        datasets: [{
            label: 'Quality Metrics',
            data: [23, 15, 42, 94],
            backgroundColor: [
                chartColors.warning,
                chartColors.danger,
                chartColors.info,
                chartColors.success
            ]
        }]
    };
    
    chartInstances.qualityChart = new Chart(ctx, {
        type: 'radar',
        data: sampleData,
        options: {
            plugins: {
                title: {
                    display: true,
                    text: 'Code Quality Overview'
                }
            },
            scales: {
                r: {
                    beginAtZero: true,
                    max: 100
                }
            }
        }
    });
}

/**
 * Initialize Security chart
 */
function initializeSecurityChart() {
    const ctx = document.getElementById('securityChart').getContext('2d');
    
    const sampleData = {
        labels: ['Critical', 'High', 'Medium', 'Low'],
        datasets: [{
            label: 'Vulnerabilities',
            data: [0, 2, 5, 8],
            backgroundColor: [
                chartColors.danger,
                '#ff6b6b',
                chartColors.warning,
                chartColors.info
            ]
        }]
    };
    
    chartInstances.securityChart = new Chart(ctx, {
        type: 'bar',
        data: sampleData,
        options: {
            plugins: {
                title: {
                    display: true,
                    text: 'Security Vulnerabilities'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Number of Issues'
                    }
                }
            }
        }
    });
}

/**
 * Create snapshot charts based on type
 */
function createSnapshotCharts(snapshotType, data) {
    switch (snapshotType) {
        case 'team':
            return createTeamSnapshotCharts(data);
        case 'individual':
            return createIndividualSnapshotCharts(data);
        case 'release':
            return createReleaseSnapshotCharts(data);
        case 'sprint':
            return createSprintSnapshotCharts(data);
        default:
            return null;
    }
}

/**
 * Create team snapshot charts
 */
function createTeamSnapshotCharts(data) {
    // Performance Chart
    if (document.getElementById('performanceChart')) {
        const ctx = document.getElementById('performanceChart').getContext('2d');
        
        const performanceData = {
            labels: ['Week 1', 'Week 2', 'Week 3', 'Week 4'],
            datasets: [{
                label: 'Velocity',
                data: [35, 42, 38, 45],
                borderColor: chartColors.primary,
                backgroundColor: 'transparent',
                fill: false
            }, {
                label: 'Quality Score',
                data: [85, 88, 92, 94],
                borderColor: chartColors.success,
                backgroundColor: 'transparent',
                fill: false
            }]
        };
        
        chartInstances.performanceChart = new Chart(ctx, {
            type: 'line',
            data: performanceData,
            options: {
                plugins: {
                    title: {
                        display: true,
                        text: 'Team Performance Trends'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }
    
    // Distribution Chart
    if (document.getElementById('distributionChart')) {
        const ctx = document.getElementById('distributionChart').getContext('2d');
        
        const distributionData = {
            labels: ['Frontend', 'Backend', 'DevOps', 'QA'],
            datasets: [{
                label: 'Work Distribution',
                data: [35, 40, 15, 10],
                backgroundColor: [
                    chartColors.primary,
                    chartColors.success,
                    chartColors.warning,
                    chartColors.info
                ]
            }]
        };
        
        chartInstances.distributionChart = new Chart(ctx, {
            type: 'doughnut',
            data: distributionData,
            options: {
                plugins: {
                    title: {
                        display: true,
                        text: 'Work Distribution by Area'
                    }
                }
            }
        });
    }
    
    return chartInstances;
}

/**
 * Create individual snapshot charts
 */
function createIndividualSnapshotCharts(data) {
    // Developer Performance Chart
    if (document.getElementById('performanceChart')) {
        const ctx = document.getElementById('performanceChart').getContext('2d');
        
        const performanceData = {
            labels: ['John D.', 'Jane S.', 'Mike J.', 'Sarah W.'],
            datasets: [{
                label: 'Commits',
                data: [34, 28, 31, 25],
                backgroundColor: chartColors.primary
            }, {
                label: 'PRs',
                data: [12, 9, 11, 8],
                backgroundColor: chartColors.success
            }]
        };
        
        chartInstances.performanceChart = new Chart(ctx, {
            type: 'bar',
            data: performanceData,
            options: {
                plugins: {
                    title: {
                        display: true,
                        text: 'Individual Developer Performance'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }
    
    return chartInstances;
}

/**
 * Create release snapshot charts
 */
function createReleaseSnapshotCharts(data) {
    // Release Metrics Chart
    if (document.getElementById('performanceChart')) {
        const ctx = document.getElementById('performanceChart').getContext('2d');
        
        const releaseData = {
            labels: ['v2.1.0', 'v2.0.3', 'v2.0.2', 'v2.0.1'],
            datasets: [{
                label: 'Features',
                data: [8, 3, 5, 6],
                backgroundColor: chartColors.primary
            }, {
                label: 'Bug Fixes',
                data: [5, 12, 7, 9],
                backgroundColor: chartColors.warning
            }]
        };
        
        chartInstances.performanceChart = new Chart(ctx, {
            type: 'bar',
            data: releaseData,
            options: {
                plugins: {
                    title: {
                        display: true,
                        text: 'Release Content Analysis'
                    }
                },
                scales: {
                    x: {
                        stacked: true
                    },
                    y: {
                        stacked: true,
                        beginAtZero: true
                    }
                }
            }
        });
    }
    
    return chartInstances;
}

/**
 * Create sprint snapshot charts
 */
function createSprintSnapshotCharts(data) {
    // Sprint Performance Chart
    if (document.getElementById('performanceChart')) {
        const ctx = document.getElementById('performanceChart').getContext('2d');
        
        const sprintData = {
            labels: ['Sprint 22', 'Sprint 23', 'Sprint 24', 'Sprint 25'],
            datasets: [{
                label: 'Planned Points',
                data: [35, 38, 42, 40],
                backgroundColor: chartColors.secondary
            }, {
                label: 'Completed Points',
                data: [31, 38, 39, 38],
                backgroundColor: chartColors.success
            }]
        };
        
        chartInstances.performanceChart = new Chart(ctx, {
            type: 'bar',
            data: sprintData,
            options: {
                plugins: {
                    title: {
                        display: true,
                        text: 'Sprint Performance'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Story Points'
                        }
                    }
                }
            }
        });
    }
    
    return chartInstances;
}

/**
 * Update chart data
 */
function updateChartData(chartId, newData) {
    if (chartInstances[chartId]) {
        chartInstances[chartId].data = newData;
        chartInstances[chartId].update();
    }
}

/**
 * Destroy chart instance
 */
function destroyChart(chartId) {
    if (chartInstances[chartId]) {
        chartInstances[chartId].destroy();
        delete chartInstances[chartId];
    }
}

/**
 * Destroy all chart instances
 */
function destroyAllCharts() {
    Object.keys(chartInstances).forEach(chartId => {
        destroyChart(chartId);
    });
}

/**
 * Resize all charts
 */
function resizeAllCharts() {
    Object.values(chartInstances).forEach(chart => {
        chart.resize();
    });
}

/**
 * Get chart color by index
 */
function getChartColor(index) {
    const colors = Object.values(chartColors);
    return colors[index % colors.length];
}

/**
 * Create gradient background
 */
function createGradient(ctx, color1, color2) {
    const gradient = ctx.createLinearGradient(0, 0, 0, 400);
    gradient.addColorStop(0, color1);
    gradient.addColorStop(1, color2);
    return gradient;
}

/**
 * Format chart data for API response
 */
function formatChartData(apiData, chartType) {
    switch (chartType) {
        case 'line':
            return formatLineChartData(apiData);
        case 'bar':
            return formatBarChartData(apiData);
        case 'pie':
        case 'doughnut':
            return formatPieChartData(apiData);
        case 'radar':
            return formatRadarChartData(apiData);
        default:
            return apiData;
    }
}

/**
 * Format line chart data
 */
function formatLineChartData(data) {
    return {
        labels: data.labels || [],
        datasets: data.datasets?.map((dataset, index) => ({
            label: dataset.label,
            data: dataset.data,
            borderColor: getChartColor(index),
            backgroundColor: 'transparent',
            fill: false,
            tension: 0.1
        })) || []
    };
}

/**
 * Format bar chart data
 */
function formatBarChartData(data) {
    return {
        labels: data.labels || [],
        datasets: data.datasets?.map((dataset, index) => ({
            label: dataset.label,
            data: dataset.data,
            backgroundColor: getChartColor(index),
            borderColor: getChartColor(index),
            borderWidth: 1
        })) || []
    };
}

/**
 * Format pie chart data
 */
function formatPieChartData(data) {
    return {
        labels: data.labels || [],
        datasets: [{
            data: data.values || [],
            backgroundColor: data.labels?.map((_, index) => getChartColor(index)) || []
        }]
    };
}

/**
 * Format radar chart data
 */
function formatRadarChartData(data) {
    return {
        labels: data.labels || [],
        datasets: data.datasets?.map((dataset, index) => ({
            label: dataset.label,
            data: dataset.data,
            backgroundColor: `${getChartColor(index)}20`,
            borderColor: getChartColor(index),
            borderWidth: 2
        })) || []
    };
}

/**
 * Export chart as image
 */
function exportChart(chartId, filename) {
    if (chartInstances[chartId]) {
        const canvas = chartInstances[chartId].canvas;
        const url = canvas.toDataURL('image/png');
        const a = document.createElement('a');
        a.href = url;
        a.download = filename || `${chartId}.png`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
    }
}

// Handle window resize for chart responsiveness
window.addEventListener('resize', debounce(resizeAllCharts, 250));

// Cleanup charts on page unload
window.addEventListener('beforeunload', destroyAllCharts);

// Export chart functions for global use
window.ChartManager = {
    initializeMetricsCharts,
    createSnapshotCharts,
    updateChartData,
    destroyChart,
    destroyAllCharts,
    exportChart,
    formatChartData,
    chartColors
};

// Chart initialization and view toggle functionality
function initializeCharts() {
    // Initialize Burndown Chart
    if (window.chartData.burndown) {
        const burndownCtx = document.getElementById('burndownChart').getContext('2d');
        new Chart(burndownCtx, {
            type: 'line',
            data: {
                labels: Object.keys(window.chartData.burndown),
                datasets: [{
                    label: 'Remaining Points',
                    data: Object.values(window.chartData.burndown).map(sprint => sprint.remaining_points),
                    borderColor: 'rgb(255, 99, 132)',
                    tension: 0.1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        });
    }

    // Initialize Cycle Time Chart
    if (window.chartData.cycleTime) {
        const cycleTimeCtx = document.getElementById('cycleTimeChart').getContext('2d');
        new Chart(cycleTimeCtx, {
            type: 'bar',
            data: {
                labels: Object.keys(window.chartData.cycleTime.average_cycle_times),
                datasets: [{
                    label: 'Average Days',
                    data: Object.values(window.chartData.cycleTime.average_cycle_times),
                    backgroundColor: 'rgba(54, 162, 235, 0.8)'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    // Initialize Open/Closed Trends Chart
    if (window.chartData.openClosed) {
        const ocCtx = document.getElementById('openclosedchart').getContext('2d');
        new Chart(ocCtx, {
            type: 'line',
            data: {
                labels: window.chartData.openClosed.months,
                datasets: [{
                    label: 'Open Issues',
                    data: window.chartData.openClosed.open_issues,
                    borderColor: 'rgba(255, 99, 132, 1)',
                    backgroundColor: 'rgba(255, 99, 132, 0.2)',
                    fill: true,
                    tension: 0.4
                },
                {
                    label: 'Closed Issues',
                    data: window.chartData.openClosed.closed_issues,
                    borderColor: 'rgba(54, 162, 235, 1)',
                    backgroundColor: 'rgba(54, 162, 235, 0.2)',
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    title: {
                        display: true,
                        text: 'Open vs Closed Issues Over Time'
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }
}

// Contributors View Toggle Functions
function setupContributorsViewToggle() {
    const gridViewBtn = document.getElementById('gridViewBtn');
    const listViewBtn = document.getElementById('listViewBtn');
    
    if (gridViewBtn) {
        gridViewBtn.addEventListener('change', function() {
            if (this.checked) {
                switchContributorsView('grid');
            }
        });
    }
    
    if (listViewBtn) {
        listViewBtn.addEventListener('change', function() {
            if (this.checked) {
                switchContributorsView('list');
            }
        });
    }
}

function switchContributorsView(view) {
    const gridViews = document.querySelectorAll('.contributors-grid-view');
    const listViews = document.querySelectorAll('.contributors-list-view');
    
    if (view === 'grid') {
        gridViews.forEach(element => {
            element.style.display = 'block';
        });
        listViews.forEach(element => {
            element.style.display = 'none';
        });
    } else if (view === 'list') {
        gridViews.forEach(element => {
            element.style.display = 'none';
        });
        listViews.forEach(element => {
            element.style.display = 'block';
        });
    }
}

// Lines of Code by Technology Toggle Functions
let currentChartType = 'pie'; // Default chart type
let isChartViewActive = false;

function setupLOCViewToggle() {
    const tableViewBtn = document.getElementById('locTableViewBtn');
    
    if (tableViewBtn) {
        tableViewBtn.addEventListener('change', function() {
            if (this.checked) {
                switchLOCView('table');
                isChartViewActive = false;
            }
        });
    }
    
    // Set up chart type dropdown options
    const chartTypeOptions = document.querySelectorAll('.chart-type-option');
    chartTypeOptions.forEach(option => {
        option.addEventListener('click', function(e) {
            e.preventDefault();
            currentChartType = this.getAttribute('data-chart-type');
            
            // Update the dropdown button appearance
            updateChartDropdownButton(currentChartType);
            
            // Switch to chart view and show the selected chart
            switchLOCView('chart');
            isChartViewActive = true;
            
            // Uncheck table view
            if (tableViewBtn) {
                tableViewBtn.checked = false;
            }
            
            // Initialize chart with selected type
            setTimeout(() => {
                initializeLOCMainChart();
            }, 100);
        });
    });
}

function updateChartDropdownButton(chartType) {
    const dropdownBtn = document.getElementById('chartDropdownBtn');
    if (dropdownBtn) {
        const iconElement = dropdownBtn.querySelector('i');
        const textElement = dropdownBtn.querySelector('.chart-type-text');
        
        // Update icon and text based on chart type
        const chartConfig = {
            'pie': { icon: 'bi bi-pie-chart-fill', text: 'Pie Chart' },
            'bar': { icon: 'bi bi-bar-chart-fill', text: 'Bar Chart' },
            'doughnut': { icon: 'bi bi-circle', text: 'Doughnut' },
            'line': { icon: 'bi bi-graph-up', text: 'Line Chart' },
            'radar': { icon: 'bi bi-diagram-3-fill', text: 'Radar Chart' }
        };
        
        const config = chartConfig[chartType] || chartConfig['bar'];
        
        if (iconElement) {
            iconElement.className = config.icon + ' me-1';
        }
        if (textElement) {
            textElement.textContent = config.text;
        }
        
        // Add active styling to dropdown button
        dropdownBtn.classList.remove('btn-outline-secondary');
        dropdownBtn.classList.add('btn-secondary');
    }
}

function switchLOCView(view) {
    const tableViews = document.querySelectorAll('.loc-table-view');
    const chartViews = document.querySelectorAll('.loc-chart-view');
    const dropdownBtn = document.getElementById('chartDropdownBtn');
    
    if (view === 'table') {
        tableViews.forEach(element => {
            element.style.display = 'block';
        });
        chartViews.forEach(element => {
            element.style.display = 'none';
        });
        
        // Reset dropdown button styling
        if (dropdownBtn) {
            dropdownBtn.classList.remove('btn-secondary');
            dropdownBtn.classList.add('btn-outline-secondary');
            
            // Reset to default text and icon
            const iconElement = dropdownBtn.querySelector('i');
            const textElement = dropdownBtn.querySelector('.chart-type-text');
            if (iconElement) {
                iconElement.className = 'bi bi-bar-chart-fill me-1';
            }
            if (textElement) {
                textElement.textContent = 'Charts';
            }
        }
    } else if (view === 'chart') {
        tableViews.forEach(element => {
            element.style.display = 'none';
        });
        chartViews.forEach(element => {
            element.style.display = 'block';
        });
    }
}

// Initialize the main LOC chart
function initializeLOCMainChart() {
    const canvas = document.getElementById('locTechnologyChartMain');
    if (!canvas) return;
    
    const ctx = canvas.getContext('2d');
    
    // Get data from the dashboard
    const chartData = window.locChartData || {
        labels: [],
        data: [],
        colors: ['#007bff', '#28a745', '#ffc107', '#dc3545', '#6f42c1', '#fd7e14', '#20c997', '#6c757d']
    };
    
    // Destroy existing chart if it exists
    if (window.locMainChart) {
        window.locMainChart.destroy();
    }
    
    const config = {
        type: currentChartType,
        data: {
            labels: chartData.labels,
            datasets: [{
                label: 'Lines of Code',
                data: chartData.data,
                backgroundColor: chartData.colors.slice(0, chartData.labels.length),
                borderColor: chartData.colors.slice(0, chartData.labels.length),
                borderWidth: currentChartType === 'line' ? 3 : 1,
                fill: currentChartType === 'line' ? false : true,
                tension: currentChartType === 'line' ? 0.4 : 0
            }]
        },
        options: getChartOptions(currentChartType, chartData)
    };
    
    window.locMainChart = new Chart(ctx, config);
}

// Get chart options based on chart type
function getChartOptions(chartType, chartData) {
    const baseOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                position: 'bottom',
                labels: {
                    padding: 8,
                    usePointStyle: true,
                    font: {
                        size: 9
                    }
                }
            },
            tooltip: {
                callbacks: {
                    label: function(context) {
                        const total = chartData.data.reduce((a, b) => a + b, 0);
                        const percentage = ((context.parsed.y || context.parsed) / total * 100).toFixed(1);
                        return context.label + ': ' + (context.parsed.y || context.parsed).toLocaleString() + ' lines (' + percentage + '%)';
                    }
                }
            }
        }
    };
    
    // Add specific options based on chart type
    if (chartType === 'bar') {
        baseOptions.scales = {
            y: {
                beginAtZero: true,
                ticks: {
                    callback: function(value) {
                        return value.toLocaleString();
                    }
                }
            },
            x: {
                ticks: {
                    maxRotation: 45,
                    minRotation: 0
                }
            }
        };
        baseOptions.plugins.legend.display = false;
    } else if (chartType === 'line') {
        baseOptions.scales = {
            y: {
                beginAtZero: true,
                ticks: {
                    callback: function(value) {
                        return value.toLocaleString();
                    }
                }
            }
        };
        baseOptions.elements = {
            point: {
                radius: 6,
                hoverRadius: 8
            }
        };
    } else if (chartType === 'radar') {
        baseOptions.scales = {
            r: {
                beginAtZero: true,
                ticks: {
                    callback: function(value) {
                        return value.toLocaleString();
                    }
                }
            }
        };
    }
    
    return baseOptions;
}

// Add pagination functionality for table rows
function setupTablePagination() {
    const table = document.querySelector('.github-content-table tbody');
    if (!table) return;
    
    const rows = Array.from(table.querySelectorAll('tr'));
    const rowsPerPage = 10;
    let currentPage = 1;
    const totalPages = Math.ceil(rows.length / rowsPerPage);
    
    function showPage(page) {
        const start = (page - 1) * rowsPerPage;
        const end = start + rowsPerPage;
        
        rows.forEach((row, index) => {
            if (index >= start && index < end) {
                row.style.display = '';
            } else {
                row.style.display = 'none';
            }
        });
        
        updatePaginationControls(page, totalPages);
    }
    
    function updatePaginationControls(current, total) {
        let paginationContainer = document.querySelector('.table-pagination');
        if (!paginationContainer) {
            paginationContainer = document.createElement('div');
            paginationContainer.className = 'table-pagination d-flex justify-content-between align-items-center mt-3';
            table.parentElement.parentElement.appendChild(paginationContainer);
        }
        
        paginationContainer.innerHTML = `
            <div class="pagination-info">
                <small class="text-muted">
                    Showing ${((current - 1) * rowsPerPage) + 1} to ${Math.min(current * rowsPerPage, rows.length)} of ${rows.length} repositories
                </small>
            </div>
            <div class="pagination-controls">
                <button class="btn btn-sm btn-outline-secondary me-1" onclick="changePage(${current - 1})" ${current === 1 ? 'disabled' : ''}>
                    <i class="bi bi-chevron-left"></i> Previous
                </button>
                <span class="mx-2 small">Page ${current} of ${total}</span>
                <button class="btn btn-sm btn-outline-secondary ms-1" onclick="changePage(${current + 1})" ${current === total ? 'disabled' : ''}>
                    Next <i class="bi bi-chevron-right"></i>
                </button>
            </div>
        `;
    }
    
    window.changePage = function(page) {
        if (page >= 1 && page <= totalPages) {
            currentPage = page;
            showPage(currentPage);
        }
    };
    
    // Initialize pagination if there are more than 10 rows
    if (rows.length > rowsPerPage) {
        showPage(1);
    }
}
