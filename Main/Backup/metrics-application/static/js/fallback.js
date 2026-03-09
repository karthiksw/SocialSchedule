/* Fallback JavaScript for when CDN resources fail to load */

// Enhanced accordion functionality (only when Bootstrap JS fails to load)
function initAccordions() {
    // Only initialize fallback accordions if Bootstrap JS isn't available
    if (typeof bootstrap !== 'undefined' && bootstrap.Collapse) {
        console.log('Bootstrap JS loaded successfully, skipping fallback accordion initialization');
        return;
    }
    
    console.log('Bootstrap JS not available, initializing fallback accordion functionality');
    const accordionButtons = document.querySelectorAll('.accordion-button');
    
    accordionButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            
            const target = this.getAttribute('data-bs-target');
            const targetElement = document.querySelector(target);
            
            if (targetElement) {
                const isExpanded = targetElement.classList.contains('show');
                const parentAccordion = this.closest('.accordion');
                
                // Close all other accordions in the same parent
                if (parentAccordion) {
                    parentAccordion.querySelectorAll('.accordion-collapse').forEach(collapse => {
                        if (collapse !== targetElement) {
                            collapse.classList.remove('show');
                            const collapseButton = parentAccordion.querySelector(`[data-bs-target="#${collapse.id}"]`);
                            if (collapseButton) {
                                collapseButton.classList.add('collapsed');
                                collapseButton.setAttribute('aria-expanded', 'false');
                            }
                        }
                    });
                }
                
                // Toggle current accordion
                if (!isExpanded) {
                    targetElement.classList.add('show');
                    this.classList.remove('collapsed');
                    this.setAttribute('aria-expanded', 'true');
                } else {
                    targetElement.classList.remove('show');
                    this.classList.add('collapsed');
                    this.setAttribute('aria-expanded', 'false');
                }
            }
        });
    });
}

// Basic dropdown functionality (only when Bootstrap JS fails to load)
function initDropdowns() {
    // Only initialize fallback dropdowns if Bootstrap JS isn't available
    if (typeof bootstrap !== 'undefined' && bootstrap.Dropdown) {
        console.log('Bootstrap JS loaded successfully, skipping fallback dropdown initialization');
        return;
    }
    
    console.log('Bootstrap JS not available, initializing fallback dropdown functionality');
    const dropdownTogggles = document.querySelectorAll('[data-bs-toggle="dropdown"]');
    
    dropdownTogggles.forEach(toggle => {
        toggle.addEventListener('click', function(e) {
            e.preventDefault();
            const menu = this.nextElementSibling;
            if (menu && menu.classList.contains('dropdown-menu')) {
                menu.style.display = menu.style.display === 'block' ? 'none' : 'block';
            }
        });
    });
    
    // Close dropdowns when clicking outside
    document.addEventListener('click', function(e) {
        if (!e.target.closest('[data-bs-toggle="dropdown"]')) {
            document.querySelectorAll('.dropdown-menu').forEach(menu => {
                menu.style.display = 'none';
            });
        }
    });
}

// Basic alert dismissal
function initAlerts() {
    const alertButtons = document.querySelectorAll('.btn-close');
    
    alertButtons.forEach(button => {
        button.addEventListener('click', function() {
            const alert = this.closest('.alert');
            if (alert) {
                alert.style.display = 'none';
            }
        });
    });
}

// Basic form handling
function refreshData() {
    console.log('Refresh data triggered');
    // Show loading state
    const refreshButton = document.querySelector('button[onclick="refreshData()"]');
    if (refreshButton) {
        const originalText = refreshButton.innerHTML;
        refreshButton.innerHTML = '<span>Loading...</span>';
        refreshButton.disabled = true;
        
        // Reload the page after a short delay
        setTimeout(() => {
            window.location.reload();
        }, 1000);
    }
}

// Days filter change handler
function onDaysFilterChange() {
    const daysFilter = document.getElementById('daysFilter');
    if (daysFilter) {
        const selectedDays = daysFilter.value;
        const currentUrl = new URL(window.location);
        currentUrl.searchParams.set('days', selectedDays);
        window.location.href = currentUrl.toString();
    }
}

// Check if CDN resources loaded successfully
function checkCDNResources() {
    // Check if Bootstrap CSS loaded
    const testElement = document.createElement('div');
    testElement.className = 'btn btn-primary';
    testElement.style.position = 'absolute';
    testElement.style.visibility = 'hidden';
    document.body.appendChild(testElement);
    
    const computedStyle = window.getComputedStyle(testElement);
    const hasBootstrap = computedStyle.display === 'inline-block';
    
    document.body.removeChild(testElement);
    
    if (!hasBootstrap) {
        console.log('Bootstrap CSS failed to load, using fallback styles');
        // Add a class to body to indicate fallback mode
        document.body.classList.add('fallback-mode');
    }
    
    // Check if Bootstrap JS loaded
    if (typeof bootstrap === 'undefined') {
        console.log('Bootstrap JS failed to load, using fallback functionality');
        document.body.classList.add('js-fallback-mode');
    }
}

// Initialize everything when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    console.log('Fallback JavaScript loaded');
    
    // Check CDN resources
    checkCDNResources();
    
    // Initialize basic components
    initAccordions();
    initDropdowns();
    initAlerts();
    
    // Auto-hide alerts after 5 seconds
    setTimeout(() => {
        document.querySelectorAll('.alert:not(.alert-permanent)').forEach(alert => {
            alert.style.opacity = '0';
            setTimeout(() => {
                alert.style.display = 'none';
            }, 300);
        });
    }, 5000);
});

// Basic Chart.js fallback (if charts are needed)
if (typeof Chart === 'undefined') {
    window.Chart = {
        register: function() {},
        defaults: {
            global: {
                defaultColor: '#ffffff'
            }
        }
    };
    
    window.Chart.Chart = function() {
        return {
            destroy: function() {},
            update: function() {},
            render: function() {}
        };
    };
} 