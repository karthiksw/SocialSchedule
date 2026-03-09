// Performance Insights - Main JavaScript File

// Global variables
let currentTeam = null;
let refreshInterval = null;
let cachedMetricsData = {};
let cachedChartData = {};

// Initialize application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
    setupEventListeners();
    setupAutoRefresh();
    setupTeamSwitchHandling();
});

/**
 * Initialize the application
 */
function initializeApp() {
    console.log('Initializing Performance Insights application...');
    
    // Check for selected team in session
    const teamElement = document.querySelector('[data-selected-team]');
    if (teamElement) {
        const newTeam = teamElement.dataset.selectedTeam;
        
        // Clear cache if team changed
        if (currentTeam && currentTeam !== newTeam) {
            clearTeamCache(currentTeam);
            resetDashboardToZero();
        }
        
        currentTeam = newTeam;
    }
    
    // Initialize tooltips
    initializeTooltips();
    
    // Initialize modals
    initializeModals();
    
    // Check for flash messages and auto-dismiss them
    autoHideAlerts();
}

/**
 * Clear cached data for a specific team
 */
function clearTeamCache(teamId) {
    console.log(`🗑️ Clearing cache for team ${teamId}`);
    
    // Clear localStorage cache
    const cacheKeys = Object.keys(localStorage).filter(key => 
        key.includes(`team_${teamId}`) || 
        key.includes(`metrics_${teamId}`) ||
        key.includes(`dashboard_${teamId}`) ||
        key.includes(`chart_${teamId}`)
    );
    
    cacheKeys.forEach(key => {
        localStorage.removeItem(key);
        console.log(`🗑️ Removed ${key} from localStorage`);
    });
    
    // Clear sessionStorage cache
    const sessionKeys = Object.keys(sessionStorage).filter(key => 
        key.includes(`team_${teamId}`) || 
        key.includes(`metrics_${teamId}`) ||
        key.includes(`dashboard_${teamId}`)
    );
    
    sessionKeys.forEach(key => {
        sessionStorage.removeItem(key);
        console.log(`🗑️ Removed ${key} from sessionStorage`);
    });
    
    // Clear in-memory cache
    delete cachedMetricsData[teamId];
    delete cachedChartData[teamId];
    
    console.log(`✅ Cache cleared for team ${teamId}`);
}

/**
 * Reset dashboard to show zero values
 */
function resetDashboardToZero() {
    console.log('🔄 Resetting dashboard to zero values');
    
    // Reset metric displays to zero
    const metricElements = [
        { selector: '[data-metric="total_commits"]', value: '0' },
        { selector: '[data-metric="total_prs"]', value: '0' },
        { selector: '[data-metric="total_issues"]', value: '0' },
        { selector: '[data-metric="code_coverage"]', value: '0%' },
        { selector: '[data-metric="avg_pr_time"]', value: '0' },
        { selector: '[data-metric="active_contributors"]', value: '0' }
    ];
    
    metricElements.forEach(({ selector, value }) => {
        const elements = document.querySelectorAll(selector);
        elements.forEach(el => {
            if (el) {
                el.textContent = value;
                el.style.color = '#6c757d'; // Gray color for zero values
            }
        });
    });
    
    // Reset charts to empty/zero state
    if (window.Chart) {
        Object.values(Chart.instances).forEach(chart => {
            if (chart.data && chart.data.datasets) {
                chart.data.datasets.forEach(dataset => {
                    dataset.data = [];
                });
                chart.update();
            }
        });
    }
    
    // Reset tables to show "No data available" message
    const tableElements = document.querySelectorAll('.metrics-table tbody');
    tableElements.forEach(tbody => {
        tbody.innerHTML = '<tr><td colspan="100%" class="text-center text-muted py-4">No data available for current team and time period</td></tr>';
    });
    
    console.log('✅ Dashboard reset to zero values');
}

/**
 * Setup team switch handling
 */
function setupTeamSwitchHandling() {
    // Monitor team dropdown changes
    const teamDropdownLinks = document.querySelectorAll('.dropdown-menu a[href*="select_team"]');
    
    teamDropdownLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            const teamId = this.href.match(/select_team\/(\d+)/)?.[1];
            
            if (teamId && currentTeam && teamId !== currentTeam) {
                console.log(`🔄 Team switching from ${currentTeam} to ${teamId}`);
                
                // Clear current team cache before switching
                clearTeamCache(currentTeam);
                resetDashboardToZero();
                
                // Show loading state
                showLoadingState();
            }
        });
    });
}

/**
 * Show loading state during team switch
 */
function showLoadingState() {
    const mainContent = document.querySelector('.container-fluid .row');
    if (mainContent) {
        const loadingOverlay = document.createElement('div');
        loadingOverlay.id = 'teamSwitchLoading';
        loadingOverlay.innerHTML = `
            <div class="d-flex justify-content-center align-items-center" style="min-height: 200px;">
                <div class="text-center">
                    <div class="spinner-border text-primary" role="status">
                        <span class="visually-hidden">Loading...</span>
                    </div>
                    <div class="mt-3">
                        <h6>Switching Team...</h6>
                        <small class="text-muted">Clearing cache and loading fresh data</small>
                    </div>
                </div>
            </div>
        `;
        loadingOverlay.style.cssText = `
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(255, 255, 255, 0.9);
            z-index: 1000;
        `;
        
        mainContent.style.position = 'relative';
        mainContent.appendChild(loadingOverlay);
    }
}

/**
 * Clear all application cache
 */
function clearAllCache() {
    console.log('🗑️ Clearing all application cache');
    
    // Clear localStorage
    const localKeys = Object.keys(localStorage).filter(key => 
        key.includes('team_') || 
        key.includes('metrics_') ||
        key.includes('dashboard_') ||
        key.includes('performance_insights_')
    );
    localKeys.forEach(key => localStorage.removeItem(key));
    
    // Clear sessionStorage  
    const sessionKeys = Object.keys(sessionStorage).filter(key => 
        key.includes('team_') || 
        key.includes('metrics_') ||
        key.includes('dashboard_')
    );
    sessionKeys.forEach(key => sessionStorage.removeItem(key));
    
    // Clear in-memory cache
    cachedMetricsData = {};
    cachedChartData = {};
    
    console.log('✅ All cache cleared');
}

/**
 * Setup global event listeners
 */
function setupEventListeners() {
    // Form validation
    setupFormValidation();
    
    // Navigation enhancements
    setupNavigationEnhancements();
    
    // Table enhancements
    setupTableEnhancements();
    
    // Search functionality
    setupSearchFunctionality();
}

/**
 * Setup auto-refresh for data
 */
function setupAutoRefresh() {
    // Refresh data every 5 minutes when on metrics or insights pages
    const currentPath = window.location.pathname;
    if (currentPath.includes('/metrics') || currentPath.includes('/insights')) {
        refreshInterval = setInterval(checkDataFreshness, 300000); // 5 minutes
    }
}

/**
 * Initialize Bootstrap tooltips
 */
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

/**
 * Initialize Bootstrap modals
 */
function initializeModals() {
    // Setup modal event handlers
    const modals = document.querySelectorAll('.modal');
    modals.forEach(modal => {
        modal.addEventListener('shown.bs.modal', function() {
            // Focus on first input when modal opens
            const firstInput = modal.querySelector('input, select, textarea');
            if (firstInput) {
                firstInput.focus();
            }
        });
    });
}

/**
 * Auto-hide alert messages
 */
function autoHideAlerts() {
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    alerts.forEach(alert => {
        setTimeout(() => {
            if (alert.parentNode) {
                alert.classList.add('fade');
                setTimeout(() => {
                    alert.remove();
                }, 150);
            }
        }, 5000);
    });
}

/**
 * Setup form validation
 */
function setupFormValidation() {
    const forms = document.querySelectorAll('form[data-validate]');
    forms.forEach(form => {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
                showAlert('Please fill in all required fields correctly.', 'warning');
            }
            form.classList.add('was-validated');
        });
    });
}

/**
 * Setup navigation enhancements
 */
function setupNavigationEnhancements() {
    // Highlight current page in navigation
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.nav-link');
    
    navLinks.forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        }
    });
    
    // Add loading states to navigation links
    navLinks.forEach(link => {
        link.addEventListener('click', function() {
            if (!link.href.includes('#')) {
                showLoadingState(link);
            }
        });
    });
}

/**
 * Setup table enhancements
 */
function setupTableEnhancements() {
    // Add sorting functionality to tables
    const sortableTables = document.querySelectorAll('table[data-sortable]');
    sortableTables.forEach(table => {
        setupTableSorting(table);
    });
    
    // Add search functionality to tables
    const searchableTables = document.querySelectorAll('table[data-searchable]');
    searchableTables.forEach(table => {
        setupTableSearch(table);
    });
}

/**
 * Setup table sorting
 */
function setupTableSorting(table) {
    const headers = table.querySelectorAll('th[data-sort]');
    
    headers.forEach(header => {
        header.style.cursor = 'pointer';
        header.innerHTML += ' <i class="bi bi-chevron-expand text-muted"></i>';
        
        header.addEventListener('click', function() {
            const column = this.dataset.sort;
            const currentOrder = this.dataset.order || 'asc';
            const newOrder = currentOrder === 'asc' ? 'desc' : 'asc';
            
            // Update header indicators
            headers.forEach(h => {
                h.querySelector('i').className = 'bi bi-chevron-expand text-muted';
                h.removeAttribute('data-order');
            });
            
            this.dataset.order = newOrder;
            const icon = this.querySelector('i');
            icon.className = newOrder === 'asc' ? 'bi bi-chevron-up text-primary' : 'bi bi-chevron-down text-primary';
            
            // Sort table rows
            sortTableByColumn(table, column, newOrder);
        });
    });
}

/**
 * Sort table by column
 */
function sortTableByColumn(table, column, order) {
    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    const columnIndex = Array.from(table.querySelectorAll('th')).findIndex(th => th.dataset.sort === column);
    
    rows.sort((a, b) => {
        const aVal = a.cells[columnIndex].textContent.trim();
        const bVal = b.cells[columnIndex].textContent.trim();
        
        // Check if values are numbers
        const aNum = parseFloat(aVal.replace(/[^\d.-]/g, ''));
        const bNum = parseFloat(bVal.replace(/[^\d.-]/g, ''));
        
        if (!isNaN(aNum) && !isNaN(bNum)) {
            return order === 'asc' ? aNum - bNum : bNum - aNum;
        }
        
        // String comparison
        return order === 'asc' ? aVal.localeCompare(bVal) : bVal.localeCompare(aVal);
    });
    
    // Re-append sorted rows
    rows.forEach(row => tbody.appendChild(row));
}

/**
 * Setup table search
 */
function setupTableSearch(table) {
    const searchContainer = document.createElement('div');
    searchContainer.className = 'mb-3';
    searchContainer.innerHTML = `
        <div class="input-group">
            <input type="text" class="form-control" placeholder="Search in table..." id="tableSearch${Date.now()}">
            <span class="input-group-text"><i class="bi bi-search"></i></span>
        </div>
    `;
    
    table.parentNode.insertBefore(searchContainer, table);
    
    const searchInput = searchContainer.querySelector('input');
    searchInput.addEventListener('input', function() {
        filterTable(table, this.value);
    });
}

/**
 * Filter table based on search term
 */
function filterTable(table, searchTerm) {
    const rows = table.querySelectorAll('tbody tr');
    const term = searchTerm.toLowerCase();
    
    rows.forEach(row => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(term) ? '' : 'none';
    });
}

/**
 * Setup search functionality
 */
function setupSearchFunctionality() {
    const searchInputs = document.querySelectorAll('input[data-search-target]');
    
    searchInputs.forEach(input => {
        const target = document.querySelector(input.dataset.searchTarget);
        if (target) {
            input.addEventListener('input', function() {
                performSearch(target, this.value);
            });
        }
    });
}

/**
 * Perform search on target elements
 */
function performSearch(container, searchTerm) {
    const items = container.querySelectorAll('[data-searchable-item]');
    const term = searchTerm.toLowerCase();
    
    items.forEach(item => {
        const text = item.textContent.toLowerCase();
        const matches = text.includes(term);
        
        item.style.display = matches || term === '' ? '' : 'none';
        
        if (matches && term !== '') {
            highlightSearchTerm(item, searchTerm);
        } else {
            removeHighlight(item);
        }
    });
}

/**
 * Highlight search term in text
 */
function highlightSearchTerm(element, term) {
    removeHighlight(element);
    
    const walker = document.createTreeWalker(
        element,
        NodeFilter.SHOW_TEXT,
        null,
        false
    );
    
    const textNodes = [];
    let node;
    
    while (node = walker.nextNode()) {
        textNodes.push(node);
    }
    
    textNodes.forEach(textNode => {
        const text = textNode.textContent;
        const regex = new RegExp(`(${escapeRegExp(term)})`, 'gi');
        
        if (regex.test(text)) {
            const highlightedHTML = text.replace(regex, '<mark class="bg-warning">$1</mark>');
            const wrapper = document.createElement('span');
            wrapper.innerHTML = highlightedHTML;
            textNode.parentNode.replaceChild(wrapper, textNode);
        }
    });
}

/**
 * Remove search highlighting
 */
function removeHighlight(element) {
    const highlights = element.querySelectorAll('mark.bg-warning');
    highlights.forEach(mark => {
        mark.outerHTML = mark.innerHTML;
    });
}

/**
 * Escape special regex characters
 */
function escapeRegExp(string) {
    return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

/**
 * Show loading state for element
 */
function showLoadingState(element) {
    const originalContent = element.innerHTML;
    element.dataset.originalContent = originalContent;
    element.innerHTML = '<i class="bi bi-arrow-clockwise spinner-border spinner-border-sm"></i> Loading...';
    element.disabled = true;
}

/**
 * Hide loading state for element
 */
function hideLoadingState(element) {
    if (element.dataset.originalContent) {
        element.innerHTML = element.dataset.originalContent;
        delete element.dataset.originalContent;
        element.disabled = false;
    }
}

/**
 * Show alert message
 */
function showAlert(message, type = 'info', duration = 5000) {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    // Insert at the top of the main container
    const container = document.querySelector('.container, main');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
    } else {
        document.body.insertBefore(alertDiv, document.body.firstChild);
    }
    
    // Auto-dismiss
    setTimeout(() => {
        if (alertDiv.parentNode) {
            alertDiv.remove();
        }
    }, duration);
    
    return alertDiv;
}

/**
 * Show confirmation dialog
 */
function showConfirmation(message, callback) {
    const modal = document.createElement('div');
    modal.className = 'modal fade';
    modal.innerHTML = `
        <div class="modal-dialog">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">Confirm Action</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <p>${message}</p>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                    <button type="button" class="btn btn-primary" id="confirmBtn">Confirm</button>
                </div>
            </div>
        </div>
    `;
    
    document.body.appendChild(modal);
    
    const bootstrapModal = new bootstrap.Modal(modal);
    bootstrapModal.show();
    
    modal.querySelector('#confirmBtn').addEventListener('click', function() {
        callback(true);
        bootstrapModal.hide();
    });
    
    modal.addEventListener('hidden.bs.modal', function() {
        modal.remove();
    });
}

/**
 * Format numbers for display
 */
function formatNumber(num, decimals = 0) {
    if (num === null || num === undefined) return 'N/A';
    
    return new Intl.NumberFormat('en-US', {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
    }).format(num);
}

/**
 * Format dates for display
 */
function formatDate(date, options = {}) {
    if (!date) return 'N/A';
    
    const defaultOptions = {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    };
    
    const formatOptions = { ...defaultOptions, ...options };
    
    return new Intl.DateTimeFormat('en-US', formatOptions).format(new Date(date));
}

/**
 * Debounce function calls
 */
function debounce(func, wait, immediate) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            timeout = null;
            if (!immediate) func(...args);
        };
        const callNow = immediate && !timeout;
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
        if (callNow) func(...args);
    };
}

/**
 * Throttle function calls
 */
function throttle(func, limit) {
    let inThrottle;
    return function(...args) {
        if (!inThrottle) {
            func.apply(this, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

/**
 * Check data freshness and show refresh notification
 */
function checkDataFreshness() {
    const lastRefreshElements = document.querySelectorAll('[data-last-refresh]');
    
    lastRefreshElements.forEach(element => {
        const lastRefresh = new Date(element.dataset.lastRefresh);
        const now = new Date();
        const diffHours = (now - lastRefresh) / (1000 * 60 * 60);
        
        if (diffHours > 24) {
            showDataRefreshNotification();
        }
    });
}

/**
 * Show data refresh notification
 */
function showDataRefreshNotification() {
    const notification = showAlert(
        'Your data is more than 24 hours old. <a href="#" onclick="refreshAllData()">Refresh now</a>',
        'warning',
        0 // Don't auto-dismiss
    );
    notification.classList.add('alert-permanent');
}

/**
 * Refresh all data
 */
function refreshAllData() {
    if (!currentTeam) {
        showAlert('Please select a team first.', 'warning');
        return;
    }
    
    showAlert('Refreshing data...', 'info');
    
    // This would trigger a full data refresh
    // In a real implementation, this would call the backend refresh endpoint
    fetch('/api/refresh-data', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ team_id: currentTeam })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showAlert('Data refreshed successfully!', 'success');
            setTimeout(() => window.location.reload(), 2000);
        } else {
            showAlert('Failed to refresh data: ' + data.error, 'danger');
        }
    })
    .catch(error => {
        showAlert('Failed to refresh data. Please try again.', 'danger');
    });
}

/**
 * Copy text to clipboard
 */
function copyToClipboard(text, element = null) {
    navigator.clipboard.writeText(text).then(function() {
        if (element) {
            const originalText = element.innerHTML;
            element.innerHTML = '<i class="bi bi-check"></i> Copied!';
            setTimeout(() => {
                element.innerHTML = originalText;
            }, 2000);
        } else {
            showAlert('Copied to clipboard!', 'success', 2000);
        }
    }).catch(function(err) {
        console.error('Failed to copy: ', err);
        showAlert('Failed to copy to clipboard', 'danger', 2000);
    });
}

/**
 * Download data as file
 */
function downloadData(data, filename, type = 'application/json') {
    const blob = new Blob([typeof data === 'string' ? data : JSON.stringify(data, null, 2)], { type });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

/**
 * Validate email format
 */
function isValidEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
}

/**
 * Validate URL format
 */
function isValidURL(url) {
    try {
        new URL(url);
        return true;
    } catch {
        return false;
    }
}

/**
 * Get URL parameters
 */
function getURLParams() {
    return new URLSearchParams(window.location.search);
}

/**
 * Set URL parameter
 */
function setURLParam(key, value) {
    const url = new URL(window.location);
    url.searchParams.set(key, value);
    window.history.pushState({}, '', url);
}

/**
 * Remove URL parameter
 */
function removeURLParam(key) {
    const url = new URL(window.location);
    url.searchParams.delete(key);
    window.history.pushState({}, '', url);
}

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
    }
});

// Export functions for global use
window.PerfInsights = {
    showAlert,
    showConfirmation,
    formatNumber,
    formatDate,
    copyToClipboard,
    downloadData,
    refreshAllData,
    isValidEmail,
    isValidURL,
    debounce,
    throttle
};

// Export cache clearing functions globally for team switching
window.clearTeamCache = clearTeamCache;
window.resetDashboardToZero = resetDashboardToZero;
window.clearAllCache = clearAllCache;
