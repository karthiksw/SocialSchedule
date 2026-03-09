// Helper function to get selected repository IDs
function getSelectedRepositoryIds() {
    const select = document.getElementById('repositoryFilter');
    const selectedOptions = Array.from(select.selectedOptions);
    return selectedOptions.map(option => option.value);
}

// Handle days filter change
document.getElementById('timeFilter').addEventListener('change', function() {
    const days = this.value;
    const selectedRepos = getSelectedRepositoryIds();
    let url = `/metrics?days=${days}`;
    if (selectedRepos && selectedRepos.length > 0) {
        url += `&repositories=${selectedRepos.join(',')}`;
    }
    window.location.href = url;
});

// Handle repository filter change
document.getElementById('repositoryFilter').addEventListener('change', function() {
    console.log('Repository filter changed');
    const days = document.getElementById('timeFilter').value;
    const selectedRepos = getSelectedRepositoryIds();
    console.log('Selected repositories:', selectedRepos);
    
    // Construct URL with both filters
    let url = `/metrics?days=${days}`;
    if (selectedRepos && selectedRepos.length > 0) {
        url += `&repositories=${selectedRepos.join(',')}`;
    }
    console.log('Redirecting to:', url);
    window.location.href = url;
});

// Refresh data
function refreshData() {
    console.log('Refreshing data');
    const teamId = document.getElementById('teamId').value;
    const days = document.getElementById('timeFilter').value;
    const selectedRepos = getSelectedRepositoryIds();
    console.log('Selected repositories for refresh:', selectedRepos);
    
    const formData = new FormData();
    formData.append('days', days);
    if (selectedRepos && selectedRepos.length > 0) {
        formData.append('repositories', selectedRepos.join(','));
    }
    
    fetch(`/refresh-data/${teamId}`, {
        method: 'POST',
        body: formData
    })
    .then(response => {
        if (response.redirected) {
            window.location.href = response.url;
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('An error occurred while refreshing the data.');
    });
}

// Trigger data collection
function triggerDataCollection() {
    console.log('Triggering data collection');
    const teamId = document.getElementById('teamId').value;
    const days = document.getElementById('timeFilter').value;
    const selectedRepos = getSelectedRepositoryIds();
    console.log('Selected repositories for collection:', selectedRepos);
    
    const formData = new FormData();
    formData.append('days', days);
    if (selectedRepos && selectedRepos.length > 0) {
        formData.append('repositories', selectedRepos.join(','));
    }
    formData.append('trigger_batch', 'true');
    
    fetch(`/refresh-data/${teamId}`, {
        method: 'POST',
        body: formData
    })
    .then(response => {
        if (response.redirected) {
            window.location.href = response.url;
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('An error occurred while collecting data.');
    });
}

// Set dropdown values from URL parameters
function setDropdownFromURL() {
    console.log('Setting dropdowns from URL');
    const urlParams = new URLSearchParams(window.location.search);
    const days = urlParams.get('days');
    const repositories = urlParams.get('repositories');
    console.log('URL parameters - days:', days, 'repositories:', repositories);
    
    if (days) {
        document.getElementById('timeFilter').value = days;
    }
    
    if (repositories) {
        const repoIds = repositories.split(',');
        const select = document.getElementById('repositoryFilter');
        Array.from(select.options).forEach(option => {
            option.selected = repoIds.includes(option.value);
        });
    }
}

// Initialize dropdowns from URL parameters
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM loaded, initializing filters');
    setDropdownFromURL();
    
    // Add click handlers for the buttons
    document.getElementById('refreshButton').addEventListener('click', refreshData);
    document.getElementById('collectDataButton').addEventListener('click', triggerDataCollection);
}); 