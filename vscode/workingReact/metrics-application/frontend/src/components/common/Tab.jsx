import React from 'react';
import './Tab.css';

const Tab = ({ tabs, activeTab, onTabChange }) => {
  return (
    <ul className="nav nav-tabs mb-3">
      {tabs.map((tab, idx) => (
        <li className="nav-item" key={tab.key}>
          <button
            className={`nav-link${activeTab === tab.key ? ' active' : ''}`}
            onClick={() => onTabChange(tab.key)}
            type="button"
          >
            {tab.label}
          </button>
        </li>
      ))}
    </ul>
  );
};

export default Tab; 