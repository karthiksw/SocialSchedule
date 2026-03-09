import React from 'react';
import { Grid, Column, Heading, Tile } from '@carbon/react';

const SonarMetrics = ({ data }) => {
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
        <strong>No SonarQube Data</strong>
        <p style={{ margin: '0.5rem 0 0 0' }}>
          No SonarQube metrics data available for this team.
        </p>
      </div>
    );
  }

  return (
    <div className="sonar-metrics">
      <Heading style={{ marginBottom: '1rem' }}>SonarQube Metrics</Heading>
      
      <div style={{ 
        padding: '1rem', 
        backgroundColor: '#e5f6ff', 
        border: '1px solid #0043ce',
        borderRadius: '4px',
        marginBottom: '1rem'
      }}>
        <strong>SonarQube Metrics</strong>
        <p style={{ margin: '0.5rem 0 0 0' }}>
          SonarQube metrics will be implemented here with code quality data, quality gates, and language analysis.
        </p>
      </div>
      
      <Grid fullWidth>
        <Column lg={8} md={8} sm={4}>
          <Tile style={{ marginBottom: '1rem' }}>
            <h6 style={{ margin: '0 0 0.5rem 0' }}>Code Quality Overview</h6>
            <p style={{ margin: 0 }}>Sample data will be displayed here</p>
          </Tile>
        </Column>
        
        <Column lg={8} md={8} sm={4}>
          <Tile style={{ marginBottom: '1rem' }}>
            <h6 style={{ margin: '0 0 0.5rem 0' }}>Quality Gates</h6>
            <p style={{ margin: 0 }}>Quality gate status will be shown here</p>
          </Tile>
        </Column>
      </Grid>
    </div>
  );
};

export default SonarMetrics; 