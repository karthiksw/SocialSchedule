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

// Repository filter functionality
let repositoryFilter = null;

document.addEventListener('DOMContentLoaded', function() {
    // Initialize repository filter
    const repositoryFilterElement = document.getElementById('repositoryFilter');
    if (repositoryFilterElement) {
        repositoryFilter = new TomSelect(repositoryFilterElement, {
            plugins: ['remove_button', 'clear_button'],
            maxItems: null,
            valueField: 'id',
            labelField: 'name',
            searchField: ['name'],
            placeholder: 'Select repositories...',
            render: {
                option: function(item, escape) {
                    return `<div class="d-flex align-items-center">
                        <i class="bi bi-folder-fill text-primary me-2"></i>
                        <span>${escape(item.name)}</span>
                    </div>`;
                },
                item: function(item, escape) {
                    return `<div class="d-flex align-items-center bg-primary text-white">
                        <i class="bi bi-folder-fill me-2"></i>
                        <span>${escape(item.name)}</span>
                    </div>`;
                },
                option_create: function(data, escape) {
                    return `<div class="create">Add <strong>${escape(data.input)}</strong>&hellip;</div>`;
                }
            },
            onInitialize: function() {
                // Add custom CSS for selected options in dropdown
                const style = document.createElement('style');
                style.textContent = `
                    .ts-dropdown .active {
                        background-color: #0d6efd !important;
                        color: white !important;
                    }
                    .ts-dropdown .active .bi-folder-fill {
                        color: white !important;
                    }
                `;
                document.head.appendChild(style);
            },
            onChange: function(values) {
                updateSelectedRepositories(values);
                refreshMetrics();
            }
        });
    }
});

function selectAllRepositories() {
    if (repositoryFilter) {
        const options = repositoryFilter.options;
        const values = Object.keys(options).map(key => options[key].id);
        repositoryFilter.setValue(values);
    }
}

function clearRepositorySelection() {
    if (repositoryFilter) {
        repositoryFilter.clear();
    }
}

function updateSelectedRepositories(selectedValues) {
    const container = document.getElementById('selectedRepositories');
    if (!container) return;

    container.innerHTML = '';
    
    selectedValues.forEach(value => {
        const option = repositoryFilter.options[value];
        if (option) {
            const tag = document.createElement('span');
            tag.className = 'badge bg-primary d-flex align-items-center';
            tag.innerHTML = `
                <i class="bi bi-folder-fill me-1"></i>
                ${option.name}
                <button type="button" class="btn-close btn-close-white ms-2" 
                        onclick="removeRepository('${value}')" 
                        style="font-size: 0.5rem;"></button>
            `;
            container.appendChild(tag);
        }
    });
}

function removeRepository(value) {
    if (repositoryFilter) {
        const currentValues = repositoryFilter.getValue();
        const newValues = currentValues.filter(v => v !== value);
        repositoryFilter.setValue(newValues);
    }
}

function refreshMetrics() {
    const selectedRepos = repositoryFilter ? repositoryFilter.getValue() : [];
    const daysFilter = document.getElementById('daysFilter').value;
    
    // Update URL with selected repositories and days filter
    const url = new URL(window.location.href);
    url.searchParams.set('repositories', selectedRepos.join(','));
    url.searchParams.set('days', daysFilter);
    window.history.pushState({}, '', url);
    
    // Show loading state
    const loadingOverlay = document.createElement('div');
    loadingOverlay.className = 'loading-overlay';
    loadingOverlay.innerHTML = '<div class="spinner-border text-primary" role="status"><span class="visually-hidden">Loading...</span></div>';
    document.body.appendChild(loadingOverlay);
    
    // Fetch updated metrics with both filters
    fetch(`/metrics?repositories=${selectedRepos.join(',')}&days=${daysFilter}`)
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

// Add helper function to show alerts
function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed top-0 end-0 m-3`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    document.body.appendChild(alertDiv);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        alertDiv.remove();
    }, 5000);
}

// Add CSS for loading overlay
const style = document.createElement('style');
style.textContent = `
    .loading-overlay {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(255, 255, 255, 0.8);
        display: flex;
        justify-content: center;
        align-items: center;
        z-index: 9999;
    }
`;
document.head.appendChild(style);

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
