# Carbon Metrics Dashboard Fixes

## Issues Fixed

### Issue 1: Data Display Problem
**Problem**: Metrics data was showing incomplete values (e.g., "Across 0 repositories") in the Carbon metrics dashboard.

**Root Cause**: The `dashboard_data['repositories_analyzed']` count was not being properly calculated in the Carbon metrics route.

**Solution**: Added repository counting logic in the `metrics_carbon()` route in `routes.py`:
```python
# Fix missing repositories_analyzed count
if dashboard_data.get('repositories_analyzed', 0) == 0:
    # Count unique repositories from metrics
    repo_names = set()
    for metric in github_metrics:
        if hasattr(metric, 'metric_name') and '_' in metric.metric_name:
            repo_name = metric.metric_name.split('_')[0]
            repo_names.add(repo_name)
        elif isinstance(metric, dict) and '_' in metric.get('metric_name', ''):
            repo_name = metric['metric_name'].split('_')[0]
            repo_names.add(repo_name)
    dashboard_data['repositories_analyzed'] = len(repo_names)
```

### Issue 2: Carbon Accordion Functionality
**Problem**: The GitHub, Jira, and SonarCube tool sections were not working as proper collapse/expand panels according to IBM Carbon Design System patterns.

**Solution**: Implemented proper Carbon Design System accordion functionality:

1. **Updated HTML Structure**: Modified accordion structure in `templates/metrics_carbon.html` to follow Carbon patterns:
   - Moved arrow SVG before title (proper Carbon order)
   - Added `bx--accordion__item--active` class for GitHub panel
   - Properly structured accordion elements

2. **Added Carbon CSS**: Enhanced `static/css/carbon-theme.css` with complete Carbon accordion styling:
   - Proper Carbon colors and spacing
   - Smooth transitions and animations
   - Hover and focus states
   - Arrow rotation on expand/collapse
   - Badge styling for panel labels

3. **Implemented Carbon JavaScript**: Created `static/js/carbon-accordion.js` with:
   - Proper Carbon accordion behavior
   - Keyboard accessibility
   - ARIA attributes handling
   - Custom events for extensibility
   - Auto-initialization on page load

4. **Updated Base Template**: Added Carbon accordion JavaScript to `templates/base.html`

## Files Modified

1. **routes.py**: Added repository counting fix in `metrics_carbon()` function
2. **templates/metrics_carbon.html**: Updated accordion HTML structure  
3. **static/css/carbon-theme.css**: Added complete Carbon accordion CSS
4. **static/js/carbon-accordion.js**: New file with Carbon accordion functionality
5. **templates/base.html**: Added Carbon accordion JavaScript reference

## Testing

### Data Display Testing
1. Navigate to `/metrics/carbon`
2. Verify that repository count shows correctly (e.g., "Across X repositories" instead of "Across 0 repositories")
3. Check that all metric values are displaying properly

### Accordion Testing
1. Navigate to `/metrics/carbon`
2. Verify GitHub panel is open by default
3. Click on Jira panel - should expand and GitHub should collapse
4. Click on SonarCube panel - should expand and others should collapse
5. Test keyboard navigation (Tab to focus, Enter/Space to toggle)
6. Verify smooth animations and proper arrow rotation

## Carbon Design System Compliance

The accordion implementation now follows IBM Carbon Design System v10 patterns:
- Proper semantic HTML structure
- ARIA accessibility attributes
- Carbon color tokens and spacing
- Standard Carbon component behavior
- Keyboard accessibility support

## Future Enhancements

1. **Multiple Open Panels**: If needed, the accordion can be modified to allow multiple panels open simultaneously
2. **Custom Events**: The accordion fires `carbonAccordionToggle` events for analytics integration
3. **Programmatic Control**: Use `window.CarbonAccordion.open()` and `window.CarbonAccordion.close()` for external control

## Troubleshooting

**If accordions don't work:**
1. Check browser console for JavaScript errors
2. Verify carbon-accordion.js is loading properly
3. Ensure CSS classes match between HTML and CSS

**If data still shows 0 repositories:**
1. Check that metrics data exists in the database
2. Verify that metric names follow the expected format (repo_name_metric_type)
3. Check console logs for debugging information 