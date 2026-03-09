// @ts-nocheck
import React, { useState } from 'react';
import { Settings, UserMultiple, Folder, Launch } from '@carbon/icons-react';
import ToolConfigTab from '../features/teams/ToolConfigTab';
import TeamMembersTab from '../features/teams/TeamMembersTab';
import RepositoriesTab from '../features/teams/RepositoriesTab';
import { Tile, Button } from '@carbon/react';
import { useAppContext } from '../store/AppContext';
import { useNavigate } from 'react-router-dom';

// Example custom SVG as a React component
const CustomRepoIcon = () => (
  <svg width="20" height="20" viewBox="0 0 32 32" fill="none">
    <rect x="4" y="8" width="24" height="16" rx="2" fill="#0f62fe" />
    <rect x="8" y="12" width="16" height="8" rx="1" fill="#fff" />
  </svg>
);

const tabList = [
  { key: 'tool', label: 'Tool Configuration' },
  { key: 'members', label: 'Team Members' },
  { key: 'repos', label: 'Repositories' }
];

const TeamsPage = () => {
  const [activeTab, setActiveTab] = useState('tool');
  const { state } = useAppContext();
  const navigate = useNavigate();

  const renderTabContent = () => {
    switch (activeTab) {
      case 'tool':
        return <ToolConfigTab />;
      case 'members':
        // Only show the button, not the full UI
        if (!state.selectedTeam) {
          return <div style={{ padding: '2rem', textAlign: 'center', color: '#fff' }}>Please select a team to manage members.</div>;
        }
        return (
          <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: 200 }}>
            <Button
              kind="primary"
              size="lg"
              renderIcon={UserMultiple}
              onClick={() => navigate(`/teams/${state.selectedTeam.id}/members`)}
            >
              Manage Team Members
            </Button>
          </div>
        );
      case 'repos':
        return <RepositoriesTab />;
      default:
        return null;
    }
  };

  return (
    
      <div style={{ width: '100%', padding: '0', margin: 0, display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
        {/* Heading and Subheading */}
        <div style={{ width: '100%', maxWidth: 1440, padding: '2rem 0 0 0', margin: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '0.5rem', marginLeft: '2rem' }}>
            <Settings size={32} style={{ color: '#0f62fe' }} />
            <h1 style={{ color: '#fff', fontWeight: 700, fontSize: '2.2rem', margin: 0 }}>Team Configuration</h1>
          </div>
          <div style={{ color: '#b0b0b0', fontSize: '1.1rem', marginLeft: '4.5rem', marginBottom: '1.5rem' }}>
            Configure GitHub, Jira, and SonarQube connections for data collection
          </div>
        </div>
        <Tile style={{ padding: 0, borderRadius: 12, boxShadow: '0 2px 8px rgba(0,0,0,0.08)', background: '#393939', width: '100%', maxWidth: 1440, margin: '0 auto', minWidth: 1200 }}>
          {/* Tab Bar */}
          <div style={{ display: 'flex', gap: '2rem', borderBottom: '2px solid #222', padding: '0 2rem', background: 'transparent', marginBottom: 0 }}>
            {tabList.map(tab => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                style={{
                  background: 'none',
                  border: 'none',
                  borderBottom: activeTab === tab.key ? '4px solid #0d6efd' : '4px solid transparent',
                  color: activeTab === tab.key ? '#fff' : '#b0b0b0',
                  fontWeight: 700,
                  fontSize: '1.15rem',
                  padding: '1.2rem 0.5rem 0.8rem 0.5rem',
                  cursor: 'pointer',
                  outline: 'none',
                  transition: 'border-bottom 0.2s, color 0.2s',
                  marginBottom: -2
                }}
                aria-selected={activeTab === tab.key}
              >
                {tab.label}
              </button>
            ))}
          </div>
          {/* Tab Content */}
          <div style={{ padding: '2rem', width: '100%' }}>
            {renderTabContent()}
          </div>
        </Tile>
      </div>
    
  );
};

export default TeamsPage; 