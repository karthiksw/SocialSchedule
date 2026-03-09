import React from 'react';
import { Grid, Column, Heading } from '@carbon/react';
import { Application, Flag, ChartLine } from '@carbon/icons-react';
import Card from '../../../components/common/Card';

const JiraMetrics = ({ data }) => {
  // Handle case when no data is available
  if (!data) {
    return (
      <div style={{ 
        padding: '1rem', 
        backgroundColor: '#e5f6ff', 
        border: '1px solid #0043ce',
        borderRadius: '4px',
        marginBottom: '1rem'
      }}>
        <strong>No Jira Data</strong>
        <p style={{ margin: '0.5rem 0 0 0' }}>
          No Jira metrics data available for this team.
        </p>
      </div>
    );
  }

  return (
    <div>
      <Heading style={{ marginBottom: '1rem' }}>Jira Metrics</Heading>
      <Grid fullWidth style={{ marginBottom: '1rem' }}>
        <Column lg={4} md={4} sm={4}>
          <Card title="Total Issues" value={data.totalIssues?.toLocaleString() || '0'} icon={<Application size={24} />} />
        </Column>
        <Column lg={4} md={4} sm={4}>
          <Card title="Completed Sprints" value={data.completedSprints?.toLocaleString() || '0'} icon={<Flag size={24} />} />
        </Column>
        <Column lg={4} md={4} sm={4}>
          <Card title="Story Points" value={data.storyPoints?.toLocaleString() || '0'} icon={<ChartLine size={24} />} />
        </Column>
      </Grid>
      {/* TODO: Add charts and sprint metrics table */}
      <p>Charts and sprint metrics table will go here.</p>
    </div>
  );
};

export default JiraMetrics; 