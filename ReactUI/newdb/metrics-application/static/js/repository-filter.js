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
            maxItems: null, // Allow multiple selections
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
            onChange: function(values) {
                console.log('Selected repositories:', values);
                // Update repository count
                const repositoryCount = document.getElementById('repositoryCount');
                if (repositoryCount) {
                    repositoryCount.textContent = values ? values.length : 0;
                }
                refreshMetrics(values);
            }
        });
        
        console.log('Repository filter initialized');
    } else {
        console.log('Repository filter element not found');
    }
}); 