import React, { useState } from 'react';
import { Tabs, Tab } from '@carbon/react';

export default function TestTabs() {
  const [activeTab, setActiveTab] = useState(0);
  return (
    <div style={{ padding: 40, background: '#23272f', minHeight: '100vh' }}>
      <Tabs selectedIndex={activeTab} onChange={({ selectedIndex }) => setActiveTab(selectedIndex)}>
        <Tab label="Tab 1">Tab 1 Content</Tab>
        <Tab label="Tab 2">Tab 2 Content</Tab>
        <Tab label="Tab 3">Tab 3 Content</Tab>
      </Tabs>
    </div>
  );
} 