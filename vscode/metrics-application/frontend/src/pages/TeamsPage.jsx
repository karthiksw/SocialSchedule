// @ts-nocheck
import React, { useState } from 'react';
import TabComponent from '../components/common/Tab';
import ToolConfigTab from '../features/teams/ToolConfigTab';
import TeamMembersTab from '../features/teams/TeamMembersTab';
import RepositoriesTab from '../features/teams/RepositoriesTab';

const tabs = [
  { 
    key: 'tool-config', 
    label: 'Tool Configuration',
    content: <ToolConfigTab />
  },
  { 
    key: 'team-members', 
    label: 'Team Members',
    content: <TeamMembersTab />
  },
  { 
    key: 'repositories', 
    label: 'Repositories',
    content: <RepositoriesTab />
  },
];

const TeamsPage = () => {
  const [activeTab, setActiveTab] = useState('tool-config');

  return (
    <div style={{ padding: '1rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', marginBottom: '1rem' }}>
        <span style={{ marginRight: '0.5rem', fontSize: '1.5rem' }}>⚙️</span>
        <h1 style={{ margin: 0 }}>Team Configuration</h1>
      </div>
      <TabComponent tabs={tabs} activeTab={activeTab} onTabChange={setActiveTab} />
    </div>
  );
};

export default TeamsPage; 