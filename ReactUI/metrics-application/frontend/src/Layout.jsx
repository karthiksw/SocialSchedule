import React from 'react';
import { Content } from '@carbon/react';
import { Theme } from '@carbon/react';
import TopNav from './TopNav';
import Sidebar from './Sidebar';
import Footer from './Footer';

const Layout = ({ teams, selectedTeam, onTeamChange, children }) => {
  return (
    <Theme theme="g100">
      <div className="cds--g100">
        <TopNav teams={teams} selectedTeam={selectedTeam} onTeamChange={onTeamChange} />
        <Sidebar />
        <Content>
          {children}
        </Content>
        <Footer />
      </div>
    </Theme>
  );
};

export default Layout; 