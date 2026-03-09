import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  Header,
  HeaderName,
  HeaderNavigation,
  HeaderMenuItem,
  HeaderGlobalBar,
  HeaderGlobalAction,
  Dropdown
} from '@carbon/react';
import { UserAvatar } from '@carbon/icons-react';

const TopNav = ({ teams, selectedTeam, onTeamChange }) => {
  return (
    <Header aria-label="Performance Insights">
      <HeaderName prefix="">
        Performance Insights
      </HeaderName>
      <HeaderNavigation aria-label="Performance Insights">
        <HeaderMenuItem as={NavLink} to="/">Dashboard</HeaderMenuItem>
        <HeaderMenuItem as={NavLink} to="/metrics">Metrics</HeaderMenuItem>
        <HeaderMenuItem as={NavLink} to="/insights">Insights</HeaderMenuItem>
      </HeaderNavigation>
      <HeaderGlobalBar>
        <div style={{ padding: '0 1rem' }}>
          <Dropdown
            id="team-select"
            items={teams.map(team => ({ id: team.id, text: team.name }))}
            itemToString={item => (item ? item.text : '')}
            label={selectedTeam ? selectedTeam.name : 'Select Team'}
            titleText="Team Selection"
            selectedItem={selectedTeam ? { id: selectedTeam.id, text: selectedTeam.name } : null}
            onChange={({ selectedItem }) => {
              if (selectedItem) {
                // Navigate to the selection URL to trigger a page reload
                window.location.href = `/select_team/${selectedItem.id}`;
              }
            }}
          />
        </div>
        <HeaderGlobalAction aria-label="User">
          <UserAvatar size={20} />
        </HeaderGlobalAction>
      </HeaderGlobalBar>
    </Header>
  );
};

export default TopNav; 