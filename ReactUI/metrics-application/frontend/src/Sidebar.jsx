import React from 'react';
import {
  SideNav,
  SideNavItems,
  SideNavLink,
  SideNavMenu,
  SideNavMenuItem
} from '@carbon/react';
import {
  Dashboard,
  Analytics,
  ChartLine,
  Settings
} from '@carbon/icons-react';

const Sidebar = () => {
  return (
    <SideNav
      isFixedNav
      expanded={true}
      aria-label="Side navigation"
    >
      <SideNavItems>
        <SideNavLink renderIcon={Dashboard} href="#">
          Dashboard
        </SideNavLink>
        <SideNavMenu renderIcon={Analytics} title="Metrics">
          <SideNavMenuItem href="#">GitHub Metrics</SideNavMenuItem>
          <SideNavMenuItem href="#">JIRA Metrics</SideNavMenuItem>
          <SideNavMenuItem href="#">Sonar Metrics</SideNavMenuItem>
        </SideNavMenu>
        <SideNavLink renderIcon={ChartLine} href="#">
          Insights
        </SideNavLink>
        <SideNavLink renderIcon={Settings} href="#">
          Settings
        </SideNavLink>
      </SideNavItems>
    </SideNav>
  );
};

export default Sidebar; 