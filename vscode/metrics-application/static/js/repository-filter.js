// Repository Filter Initialization
document.addEventListener('DOMContentLoaded', function() {
    const repositoryFilter = document.getElementById('repositoryFilter');
    if (repositoryFilter) {
        console.log('Initializing repository filter...');
        
        // Extract options from the select element
        const options = Array.from(repositoryFilter.options).map(option => ({
            id: option.value,
            name: option.text
        }));
        
        console.log('Repository options:', options);
        
        // Initialize TomSelect
        new TomSelect(repositoryFilter, {
            plugins: ['clear_button'],
            maxItems: 1,
            valueField: 'id',
            labelField: 'name',
            searchField: ['name'],
            render: {
                option: function(item, escape) {
                    return `<div class="d-flex align-items-center">
                        <i class="bi bi-folder-fill text-primary me-2"></i>
                        <span>${escape(item.name)}</span>
                    </div>`;
                }
            },
            onChange: function(value) {
                console.log('Selected repository:', value);
                refreshMetrics([value]);
            }
        });
        
        console.log('Repository filter initialized');
    } else {
        console.log('Repository filter element not found');
    }
}); 