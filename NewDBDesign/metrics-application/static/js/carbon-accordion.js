// Carbon Design System Accordion Implementation
// Based on IBM Carbon Design System patterns

/**
 * Initialize Carbon accordion functionality
 * Implements proper Carbon Design System accordion behavior
 */
function initializeCarbonAccordion() {
    console.log('Initializing Carbon accordion...');
    const accordionItems = document.querySelectorAll('.bx--accordion__item');
    console.log(`Found ${accordionItems.length} accordion items`);
    
    accordionItems.forEach((item, index) => {
        const button = item.querySelector('.bx--accordion__heading');
        const content = item.querySelector('.bx--accordion__content');
        
        console.log(`Processing accordion item ${index}:`, { button: !!button, content: !!content });
        
        if (button && content) {
            // Remove any existing listeners
            button.removeEventListener('click', handleAccordionClick);
            
            // Add new listener
            button.addEventListener('click', handleAccordionClick);
            
            // Set initial state based on active class
            const isActive = item.classList.contains('bx--accordion__item--active');
            button.setAttribute('aria-expanded', isActive ? 'true' : 'false');
            
            console.log(`Set initial state for item ${index}: active=${isActive}`);
        }
    });
}

/**
 * Handle accordion click events
 */
function handleAccordionClick(e) {
    e.preventDefault();
    
    const button = this;
    const accordionItem = button.closest('.bx--accordion__item');
    const content = accordionItem.querySelector('.bx--accordion__content');
    const isExpanded = button.getAttribute('aria-expanded') === 'true';
    
    console.log('Accordion clicked:', { isExpanded, accordionItem });
    
    // Close all other accordions in the same accordion group
    const accordion = accordionItem.closest('.bx--accordion');
    if (accordion) {
        const allItems = accordion.querySelectorAll('.bx--accordion__item');
        allItems.forEach((otherItem) => {
            if (otherItem !== accordionItem) {
                const otherButton = otherItem.querySelector('.bx--accordion__heading');
                
                if (otherButton) {
                    otherButton.setAttribute('aria-expanded', 'false');
                    otherItem.classList.remove('bx--accordion__item--active');
                }
            }
        });
    }
    
    // Toggle current accordion
    if (!isExpanded) {
        button.setAttribute('aria-expanded', 'true');
        accordionItem.classList.add('bx--accordion__item--active');
        console.log('Expanded accordion');
    } else {
        button.setAttribute('aria-expanded', 'false');
        accordionItem.classList.remove('bx--accordion__item--active');
        console.log('Collapsed accordion');
    }
    
    // Fire custom event for analytics or other handlers
    const event = new CustomEvent('carbonAccordionToggle', {
        detail: {
            isExpanded: !isExpanded,
            accordionItem: accordionItem,
            button: button,
            content: content
        }
    });
    document.dispatchEvent(event);
}

/**
 * Open a specific accordion by ID
 * @param {string} accordionId - The ID of the accordion content to open
 */
function openCarbonAccordion(accordionId) {
    const content = document.getElementById(accordionId);
    if (content) {
        const item = content.closest('.bx--accordion__item');
        const button = item.querySelector('.bx--accordion__heading');
        
        if (button && item) {
            button.setAttribute('aria-expanded', 'true');
            item.classList.add('bx--accordion__item--active');
        }
    }
}

/**
 * Close a specific accordion by ID
 * @param {string} accordionId - The ID of the accordion content to close
 */
function closeCarbonAccordion(accordionId) {
    const content = document.getElementById(accordionId);
    if (content) {
        const item = content.closest('.bx--accordion__item');
        const button = item.querySelector('.bx--accordion__heading');
        
        if (button && item) {
            button.setAttribute('aria-expanded', 'false');
            item.classList.remove('bx--accordion__item--active');
        }
    }
}

/**
 * Initialize on DOM content loaded
 */
document.addEventListener('DOMContentLoaded', function() {
    initializeCarbonAccordion();
    
    // Set initial state - open the first accordion (GitHub)
    setTimeout(() => {
        const firstAccordion = document.querySelector('.bx--accordion__item .bx--accordion__content');
        if (firstAccordion) {
            openCarbonAccordion(firstAccordion.id);
        }
    }, 100);
});

// Export functions for global access
window.CarbonAccordion = {
    init: initializeCarbonAccordion,
    open: openCarbonAccordion,
    close: closeCarbonAccordion
}; 