import React from 'react';
import './Tab.css';

const TabComponent = ({ tabs, activeTab, onTabChange }) => {
  return (
    <div className="tab-container">
      <div className="tab-list" style={{ 
        display: 'flex', 
        borderBottom: '1px solid #e0e0e0',
        marginBottom: '1rem'
      }}>
        {tabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => onTabChange(tab.key)}
            style={{
              padding: '0.75rem 1.5rem',
              backgroundColor: activeTab === tab.key ? '#0f62fe' : 'transparent',
              color: activeTab === tab.key ? 'white' : '#161616',
              border: 'none',
              cursor: 'pointer',
              borderBottom: activeTab === tab.key ? '2px solid #0f62fe' : 'none',
              fontWeight: activeTab === tab.key ? '600' : '400'
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>
      <div className="tab-content">
        {tabs.find(tab => tab.key === activeTab)?.content}
      </div>
    </div>
  );
};

export default TabComponent; 