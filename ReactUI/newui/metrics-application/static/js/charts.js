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

// Lines of Code by Technology Toggle Functions
let currentChartType = 'line'; // Default chart type
let isChartViewActive = false;

document.addEventListener('DOMContentLoaded', function() {
    // Initialize charts if data is available
    if (window.chartData) {
        initializeCharts();
    }
    
    // Setup view toggles
    setupContributorsViewToggle();
    setupLOCViewToggle();
    setupTablePagination();
    setupRepositoryLanguageFilter();
    
    // Setup refresh button
    const refreshButton = document.getElementById('refreshButton');
    if (refreshButton) {
        refreshButton.addEventListener('click', function() {
            refreshMetrics();
        });
    }
    
    // Setup days filter
    const daysFilter = document.getElementById('daysFilter');
    if (daysFilter) {
        daysFilter.addEventListener('change', function() {
            refreshMetrics();
        });
    }

    // Initialize Contributors View Toggle
    initializeContributorsView();
});

function refreshMetrics(selectedRepos = []) {
    const daysFilter = document.getElementById('daysFilter')?.value || 30;
    
    // Show loading state
    const loadingIndicator = document.getElementById('loadingIndicator');
    if (loadingIndicator) {
        loadingIndicator.style.display = 'block';
    }
    
    // Update URL with days filter
    const url = new URL(window.location.href);
    url.searchParams.set('days', daysFilter);
    window.history.pushState({}, '', url);
    
    // Fetch updated metrics with days filter
    fetch(`/metrics?days=${daysFilter}`, {
        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
        .then(response => {
            if (!response.ok) {
                throw new Error('Failed to fetch metrics');
            }
            return response.text();
        })
        .then(html => {
        // Update the GitHub metrics content
        const githubContent = document.getElementById('githubCollapse');
        if (githubContent) {
            const tempDiv = document.createElement('div');
            tempDiv.innerHTML = html;
            
            // Extract the accordion body content
            const newContent = tempDiv.querySelector('.accordion-body');
            if (newContent) {
                const accordionBody = githubContent.querySelector('.accordion-body');
                if (accordionBody) {
                    accordionBody.innerHTML = newContent.innerHTML;
                    
                    // Initialize chart data from the template
                    const languageData = JSON.parse(document.getElementById('languageData')?.textContent || '{}');
                    window.chartData = {
                        labels: Object.keys(languageData),
                        data: Object.values(languageData),
                        colors: ['#007bff', '#28a745', '#ffc107', '#dc3545', '#6f42c1', '#fd7e14', '#20c997', '#6c757d']
                    };
                    
                    // Re-initialize charts
                    initializeCharts();
                    
                    // Re-initialize event listeners
                    setupContributorsViewToggle();
                    setupLOCViewToggle();
                    setupTablePagination();
                    setupRepositoryLanguageFilter();
                    
                    // Update repository count
                    const repositoryCount = document.getElementById('repositoryCount');
                    if (repositoryCount) {
                        const count = document.querySelectorAll('#repositoryLanguageSelect option').length - 1; // Subtract 1 for the default option
                        repositoryCount.textContent = count;
                    }
                    
                    // Update timestamp
                    const timestamp = new Date().toLocaleString();
                    const timestampElement = document.getElementById('metricsTimestamp');
                    if (timestampElement) {
                        timestampElement.textContent = `Last updated: ${timestamp}`;
                    }
                }
            }
        }
        })
        .catch(error => {
            console.error('Error refreshing metrics:', error);
        // Show error message to user
        const alertHtml = `
            <div class="alert alert-danger alert-dismissible fade show" role="alert">
                <i class="bi bi-exclamation-circle"></i> Failed to refresh metrics. Please try again.
                <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
            </div>
        `;
        const alertContainer = document.createElement('div');
        alertContainer.innerHTML = alertHtml;
        const githubContent = document.getElementById('githubCollapse');
        if (githubContent) {
            const accordionBody = githubContent.querySelector('.accordion-body');
            if (accordionBody) {
                accordionBody.prepend(alertContainer);
            }
        }
        })
        .finally(() => {
        // Hide loading state
        if (loadingIndicator) {
            loadingIndicator.style.display = 'none';
        }
        });
}

/**
 * Initialize all metrics charts
 */
function initializeMetricsCharts() {
    // Destroy existing charts first
    Object.values(chartInstances).forEach(chart => {
        if (chart) {
            chart.destroy();
        }
    });
    chartInstances = {};
    
    // Initialize GitHub charts
    if (document.getElementById('prChart')) {
        initializePRChart();
    }
    
    if (document.getElementById('contributorChart')) {
        initializeContributorChart();
    }
    
    if (document.getElementById('languageChart')) {
        initializeLOCMainChart();
    }
    
    // Initialize Jira charts
    if (document.getElementById('issueTypeChart')) {
        initializeIssueTypeChart();
    }
    
    if (document.getElementById('trendChart')) {
        initializeTrendChart();
    }
    
    // Initialize SonarQube charts
    if (document.getElementById('qualityChart')) {
        initializeQualityChart();
    }
    
    if (document.getElementById('securityChart')) {
        initializeSecurityChart();
    }
    
    // Initialize Sprint charts
    if (document.getElementById('sprintProgressChart')) {
        initializeSprintProgressChart();
    }
    
    if (document.getElementById('burndownChart')) {
        initializeBurndownChart();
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
    // Initialize language chart data from the template
    const languageData = JSON.parse(document.getElementById('languageData')?.textContent || '{}');
    window.chartData = {
        labels: Object.keys(languageData),
        data: Object.values(languageData),
        colors: ['#007bff', '#28a745', '#ffc107', '#dc3545', '#6f42c1', '#fd7e14', '#20c997', '#6c757d']
    };

    // Initialize Lines of Code by Technology chart
    const locChartCtx = document.getElementById('locTechnologyChartMain');
    if (locChartCtx) {
        if (window.locMainChart) {
            window.locMainChart.destroy();
        }
        
        window.locMainChart = new Chart(locChartCtx, {
            type: 'pie',
            data: {
                labels: window.chartData.labels,
                datasets: [{
                    data: window.chartData.data,
                    backgroundColor: window.chartData.colors.slice(0, window.chartData.labels.length),
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'right',
                        labels: {
                            usePointStyle: true
                        }
                    },
                    title: {
                        display: true,
                        text: 'Lines of Code by Technology'
                    }
                }
            }
        });
    }

    // Initialize Contributors chart
    const contributorsChartCtx = document.getElementById('contributorsChartMain');
    if (contributorsChartCtx) {
        if (window.contributorsChart) {
            window.contributorsChart.destroy();
        }
        
        const topCommitters = window.chartData.top_committers || {};
        window.contributorsChart = new Chart(contributorsChartCtx, {
            type: 'bar',
            data: {
                labels: Object.keys(topCommitters),
                datasets: [{
                    label: 'Commits',
                    data: Object.values(topCommitters),
                    backgroundColor: window.chartData.colors[0],
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    },
                    title: {
                        display: true,
                        text: 'Top Contributors'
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
}

// Contributors View Toggle Functions
function setupContributorsViewToggle() {
    const gridViewBtn = document.getElementById('gridViewBtn');
    const listViewBtn = document.getElementById('listViewBtn');
    const gridView = document.querySelector('.contributors-grid-view');
    const listView = document.querySelector('.contributors-list-view');

    if (gridViewBtn && listViewBtn && gridView && listView) {
        // Set initial state
        gridView.style.display = 'block';
        listView.style.display = 'none';
        gridViewBtn.checked = true;

        // Add event listeners
        gridViewBtn.addEventListener('change', function() {
            if (this.checked) {
                switchContributorsView('grid');
            }
        });

        listViewBtn.addEventListener('change', function() {
            if (this.checked) {
                switchContributorsView('list');
            }
        });
    }
}

function switchContributorsView(view) {
    const gridView = document.querySelector('.contributors-grid-view');
    const listView = document.querySelector('.contributors-list-view');
    
    if (gridView && listView) {
        if (view === 'grid') {
            gridView.style.display = 'block';
            listView.style.display = 'none';
        } else if (view === 'list') {
            gridView.style.display = 'none';
            listView.style.display = 'block';
        }
    }
}

// Lines of Code by Technology Toggle Functions
function setupLOCViewToggle() {
    const tableViewBtn = document.getElementById('locTableViewBtn');
    const chartDropdownBtn = document.getElementById('chartDropdownBtn');
    const chartContainer = document.getElementById('locTechnologyChartMain');
    
    if (tableViewBtn) {
        tableViewBtn.addEventListener('change', function() {
            if (this.checked) {
                switchLOCView('table');
            }
        });
    }
    
    // Setup chart type dropdown options
    const chartTypeOptions = document.querySelectorAll('.chart-type-option');
    chartTypeOptions.forEach(option => {
        option.addEventListener('click', function(e) {
            e.preventDefault();
            const chartType = this.getAttribute('data-chart-type');
            currentChartType = chartType;
            
            // Update the dropdown button appearance
            updateChartDropdownButton(chartType);
            
            // Switch to chart view and initialize the chart
            switchLOCView('chart');
            
            // Uncheck table view button
            if (tableViewBtn) {
                tableViewBtn.checked = false;
            }
            
            // Reinitialize the chart with the new type
            initializeLOCMainChart();
        });
    });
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
        isChartViewActive = false;
        
        // Reset dropdown button styling
        if (dropdownBtn) {
            dropdownBtn.classList.remove('btn-secondary');
            dropdownBtn.classList.add('btn-outline-secondary');
        }
    } else if (view === 'chart') {
        tableViews.forEach(element => {
            element.style.display = 'none';
        });
        chartViews.forEach(element => {
            element.style.display = 'block';
        });
        isChartViewActive = true;
        
        // Update dropdown button styling
        if (dropdownBtn) {
            dropdownBtn.classList.remove('btn-outline-secondary');
            dropdownBtn.classList.add('btn-secondary');
        }
        
        // Re-render the chart to fix sizing issues
        if (window.locMainChart) {
            window.locMainChart.resize();
        }
    }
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
            'doughnut': { icon: 'bi bi-circle', text: 'Doughnut Chart' },
            'line': { icon: 'bi bi-graph-up', text: 'Line Chart' },
            'radar': { icon: 'bi bi-diagram-3-fill', text: 'Radar Chart' }
        };
        
        const config = chartConfig[chartType] || chartConfig['line'];
        
        if (iconElement) {
            iconElement.className = config.icon + ' me-1';
        }
        if (textElement) {
            textElement.textContent = config.text;
        }
    }
}

// Initialize the main LOC chart
function initializeLOCMainChart() {
    const canvas = document.getElementById('locTechnologyChartMain');
    if (!canvas) return;
    
    const ctx = canvas.getContext('2d');
    
    // Get data from the dashboard
    let chartData = {
        labels: [],
        data: [],
        colors: ['#007bff', '#28a745', '#ffc107', '#dc3545', '#6f42c1', '#fd7e14', '#20c997', '#6c757d']
    };

    // Use dashboard data if available
    if (window.locChartData && window.locChartData.labels && window.locChartData.labels.length > 0) {
        chartData = window.locChartData;
    }
    
    // Destroy existing chart if it exists
    if (window.locMainChart) {
        window.locMainChart.destroy();
    }
    
    // Prepare the dataset based on chart type
    let dataset = {
        label: 'Lines of Code',
        data: chartData.data,
        backgroundColor: chartData.colors.slice(0, chartData.labels.length),
        borderColor: chartData.colors.slice(0, chartData.labels.length),
        borderWidth: currentChartType === 'line' ? 2 : 1,
        fill: currentChartType === 'line' ? false : true,
        tension: currentChartType === 'line' ? 0.4 : 0
    };

    // For line chart, use a single border color
    if (currentChartType === 'line') {
        dataset.borderColor = chartColors.primary;
        dataset.backgroundColor = chartColors.primary;
    }
    
    const config = {
        type: currentChartType,
        data: {
            labels: chartData.labels,
            datasets: [dataset]
        },
        options: {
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
                            const value = context.parsed.y || context.parsed;
                            const percentage = ((value / total) * 100).toFixed(1);
                            const displayValue = value.toLocaleString();
                            return `${context.label}: ${displayValue} lines (${percentage}%)`;
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return value.toLocaleString();
                        }
                    }
                }
            }
        }
    };
    
    // Create new chart instance
    window.locMainChart = new Chart(ctx, config);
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

// Add repository selection for language chart
function setupRepositoryLanguageFilter() {
    const repoSelect = document.getElementById('repositoryLanguageSelect');
    if (!repoSelect || !window.languageData) return;

    // Clear existing options
    repoSelect.innerHTML = '<option value="">All Repositories</option>';

    // Add options for each repository
    Object.keys(window.languageData).forEach(repoName => {
        const option = document.createElement('option');
        option.value = repoName;
        option.textContent = repoName;
        repoSelect.appendChild(option);
    });

    // Update both table and chart when selection changes
    repoSelect.addEventListener('change', function() {
        const selectedRepo = this.value;
        
        // Get language data based on selection
        let languageData;
        if (selectedRepo) {
            // Single repository data
            languageData = window.languageData[selectedRepo];
        } else {
            // Aggregate data for all repositories
            languageData = {};
            Object.values(window.languageData).forEach(repoData => {
                Object.entries(repoData).forEach(([lang, bytes]) => {
                    if (lang in languageData) {
                        languageData[lang] += bytes;
                    } else {
                        languageData[lang] = bytes;
                    }
                });
            });
        }
        
        // Sort languages by bytes
        const sortedLanguages = Object.entries(languageData)
            .sort(([, a], [, b]) => b - a)
            .reduce((obj, [key, value]) => {
                obj[key] = value;
                return obj;
            }, {});
        
        // Calculate total bytes for percentage
        const totalBytes = Object.values(sortedLanguages).reduce((a, b) => a + b, 0);
        
        // Update chart if it exists
        if (window.locMainChart) {
            window.locMainChart.data.labels = Object.keys(sortedLanguages);
            window.locMainChart.data.datasets[0].data = Object.values(sortedLanguages);
            window.locMainChart.data.datasets[0].backgroundColor = window.chartData.colors.slice(0, Object.keys(sortedLanguages).length);
            window.locMainChart.update();
        }

        // Update table view
        const tableView = document.querySelector('.loc-table-view');
        if (tableView) {
            tableView.innerHTML = '';
            Object.entries(sortedLanguages).forEach(([lang, bytes]) => {
                const percentage = (bytes / totalBytes * 100).toFixed(1);
                const div = document.createElement('div');
                div.className = 'd-flex justify-content-between align-items-center mb-2 p-2 border-bottom';
                div.innerHTML = `
                    <span><strong>${lang}</strong></span>
                    <span class="badge bg-primary">${bytes.toLocaleString()} bytes (${percentage}%)</span>
                `;
                tableView.appendChild(div);
            });
        }
    });
}

// Initialize Contributors View Toggle
function initializeContributorsView() {
    const gridViewBtn = document.getElementById('gridViewBtn');
    const listViewBtn = document.getElementById('listViewBtn');
    const gridView = document.querySelector('.contributors-grid-view');
    const listView = document.querySelector('.contributors-list-view');

    if (gridViewBtn && listViewBtn && gridView && listView) {
        // Set initial state
        gridView.style.display = 'block';
        listView.style.display = 'none';
        gridViewBtn.checked = true;

        // Add event listeners
        gridViewBtn.addEventListener('change', function() {
            if (this.checked) {
                switchContributorsView('grid');
            }
        });

        listViewBtn.addEventListener('change', function() {
            if (this.checked) {
                switchContributorsView('list');
            }
        });
    }
}
