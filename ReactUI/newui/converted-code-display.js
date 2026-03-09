import React from 'react';
import { Folder } from 'lucide-react';

const RepositorySelector = ({ repositories = [] }) => {
  return (
    <div 
      className="flex-grow overflow-y-auto"
      style={{ 
        maxHeight: '100px', 
        width: '30px',
        minWidth: '200px' // Added reasonable min-width for visibility
      }}
    >
      {repositories && repositories.length > 0 ? (
        <div className="selected-repositories-container space-y-2">
          {repositories.map((repo, index) => (
            <div
              key={index}
              className="inline-flex items-center gap-2 bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm font-medium mb-2"
            >
              <Folder size={16} className="text-blue-600" />
              <span>{repo.name}</span>
            </div>
          ))}
        </div>
      ) : (
        <div 
          className="bg-blue-900 text-white p-3 rounded border"
          style={{ backgroundColor: '#1a237e' }}
        >
          No repositories available
        </div>
      )}
    </div>
  );
};

// Demo component with sample data
const RepositorySelectorDemo = () => {
  const sampleRepositories = [
    { name: 'frontend-app' },
    { name: 'backend-api' },
    { name: 'mobile-client' },
    { name: 'documentation' }
  ];

  return (
    <div className="p-6 space-y-6">
      <h2 className="text-xl font-semibold mb-4">Repository Selector Demo</h2>
      
      <div className="space-y-4">
        <div>
          <h3 className="text-lg font-medium mb-2">With Repositories:</h3>
          <RepositorySelector repositories={sampleRepositories} />
        </div>
        
        <div>
          <h3 className="text-lg font-medium mb-2">Without Repositories:</h3>
          <RepositorySelector repositories={[]} />
        </div>
      </div>
    </div>
  );
};

export default RepositorySelectorDemo;