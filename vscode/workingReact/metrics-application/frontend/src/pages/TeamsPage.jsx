// @ts-nocheck
import React, { useState } from 'react';
import Tab from '../components/common/Tab';
import ToolConfigTab from '../features/teams/ToolConfigTab';
import TeamMembersTab from '../features/teams/TeamMembersTab';
import RepositoriesTab from '../features/teams/RepositoriesTab';

const tabs = [
  { key: 'tool-config', label: 'Tool Configuration' },
  { key: 'team-members', label: 'Team Members' },
  { key: 'repositories', label: 'Repositories' },
];

const TeamsPage = () => {
  const [activeTab, setActiveTab] = useState('tool-config');

  return (
    <div className="container">
      <h1 className="mb-4"><i className="bi bi-gear"></i> Team Configuration</h1>
      <Tab tabs={tabs} activeTab={activeTab} onTabChange={setActiveTab} />
      <div className="card p-4">
        {activeTab === 'tool-config' && <ToolConfigTab />}
        {activeTab === 'team-members' && <TeamMembersTab />}
        {activeTab === 'repositories' && <RepositoriesTab />}
      </div>
    </div>
  );
};

export default TeamsPage; 