// @ts-nocheck
import React, { useState } from 'react';
import { Settings, UserMultiple, Folder, Launch } from '@carbon/icons-react';
import ToolConfigTab from '../features/teams/ToolConfigTab';
import TabComponent from '../components/common/Tab';
import { useAppContext } from '../store/AppContext';

// Example custom SVG as a React component
const CustomRepoIcon = () => (
  <svg width="20" height="20" viewBox="0 0 32 32" fill="none">
    <rect x="4" y="8" width="24" height="16" rx="2" fill="#0f62fe" />
    <rect x="8" y="12" width="16" height="8" rx="1" fill="#fff" />
  </svg>
);

const TeamsPage = () => {
  const [activeTab, setActiveTab] = useState('tool');
  const { state } = useAppContext();
  const teamId = state.selectedTeam?.id;

  // Tab labels use only Carbon icons and text, high-contrast
  const tabs = [
    { 
      key: 'tool',
      label: (
        <span style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 600, color: 'inherit' }}>
          <Settings size={20} /> Tool Configuration
        </span>
      ),
      content: (
        <div style={{ padding: 0 }}>
          {/* Header card for Tool Configuration */}
          <div style={{
            background: '#393939',
            borderRadius: '12px 12px 0 0',
            padding: '1.2rem 2rem 0.8rem 2rem',
            marginBottom: 0,
            borderBottom: '1px solid #444',
            display: 'flex',
            flexDirection: 'column',
            gap: 4
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <Settings size={28} />
              <h2 style={{ margin: 0, fontWeight: 700, fontSize: '2rem', color: 'white' }}>Tool Configuration</h2>
            </div>
            <div style={{ color: '#b0b0b0', fontSize: '1.1rem', marginTop: 8 }}>
              Configure GitHub, Jira, and SonarQube connections for data collection
            </div>
          </div>
          <div style={{
            background: '#23272f',
            borderRadius: '0 0 12px 12px',
            padding: '1.2rem 2rem 1rem 2rem',
            marginBottom: 0,
            overflowX: 'auto',
            width: '100%',
            maxWidth: 'none'
          }}>
            <ToolConfigTab />
          </div>
        </div>
      )
    },
    {
      key: 'members',
      label: (
        <span style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 600, color: 'inherit' }}>
          <UserMultiple size={20} /> Team Members
        </span>
      ),
      content: (
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: 400 }}>
          <a
            href={teamId ? `/teams/${teamId}/members` : '#'}
            style={{ textDecoration: 'none' }}
            target="_blank"
            rel="noopener noreferrer"
          >
            <button
              type="button"
              className="custom-tab-btn active"
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                background: '#0f62fe',
                color: 'white',
                border: 'none',
                borderRadius: 8,
                padding: '1.1rem 2.2rem',
                fontWeight: 700,
                fontSize: '1.1rem',
                cursor: teamId ? 'pointer' : 'not-allowed',
                boxShadow: '0 2px 8px rgba(0,0,0,0.10)',
                marginTop: 24
              }}
              disabled={!teamId}
            >
              <UserMultiple size={24} /> Manage Team Members <Launch size={18} />
            </button>
          </a>
        </div>
      )
    },
    {
      key: 'repos',
      label: (
        <span style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 600, color: 'inherit' }}>
          <Folder size={20} /> Repositories
        </span>
      ),
      content: (
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: 400 }}>
          <a
            href={teamId ? `/teams/${teamId}/repositories` : '#'}
            style={{ textDecoration: 'none' }}
            target="_blank"
            rel="noopener noreferrer"
          >
            <button
              type="button"
              className="custom-tab-btn active"
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                background: '#0f62fe',
                color: 'white',
                border: 'none',
                borderRadius: 8,
                padding: '1.1rem 2.2rem',
                fontWeight: 700,
                fontSize: '1.1rem',
                cursor: teamId ? 'pointer' : 'not-allowed',
                boxShadow: '0 2px 8px rgba(0,0,0,0.10)',
                marginTop: 24
              }}
              disabled={!teamId}
            >
              <Folder size={24} /> Manage Repositories <Launch size={18} />
            </button>
          </a>
        </div>
      )
    }
  ];

  // Custom tab renderer to use .custom-tab-bar and .custom-tab-btn classes
  const renderTabBar = (tabs, activeTab, onTabChange) => (
    <div className="custom-tab-bar" style={{ marginBottom: 0 }}>
      {tabs.map(tab => (
        <button
          key={tab.key}
          className={`custom-tab-btn${tab.key === activeTab ? ' active' : ''}`}
          onClick={() => onTabChange(tab.key)}
          aria-selected={tab.key === activeTab}
          aria-controls={`tab-panel-${tab.key}`}
          tabIndex={tab.key === activeTab ? 0 : -1}
        >
          {tab.label}
        </button>
      ))}
    </div>
  );

  return (
    <div
      style={{
        width: '100%',
        background: 'transparent',
        borderRadius: 0,
        padding: '1.5rem 0 0 0',
        boxSizing: 'border-box'
      }}
    >
      <h1 style={{
        color: 'white',
        marginBottom: '1.2rem',
        fontSize: '2.5rem',
        fontWeight: 700,
        letterSpacing: '-1px',
        marginTop: 0,
        textAlign: 'center'
      }}>
        Team Configuration
      </h1>
      <TabComponent
        tabs={tabs}
        activeTab={activeTab}
        onTabChange={setActiveTab}
        renderTabBar={renderTabBar}
      />
    </div>
  );
};

export default TeamsPage; 