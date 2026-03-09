import React from 'react';
import { Grid, Column, Heading } from '@carbon/react';
import { Branch, User, Commit } from '@carbon/icons-react';
import Card from '../../../components/common/Card';
import LOCByTechnologyChart from './LOCByTechnologyChart';
import PullRequestActivityChart from './PullRequestActivityChart';
import RepositoryMetricsTable from './RepositoryMetricsTable';

const GithubMetrics = ({ data }) => {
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
        <strong>No GitHub Data</strong>
        <p style={{ margin: '0.5rem 0 0 0' }}>
          No GitHub metrics data available for this team.
        </p>
      </div>
    );
  }

  return (
    <div>
      <Heading style={{ marginBottom: '1rem' }}>GitHub Metrics</Heading>
      
      {/* Summary Cards */}
      <Grid fullWidth style={{ marginBottom: '1rem' }}>
        <Column lg={4} md={4} sm={4}>
          <Card 
            title="Total PRs" 
            value={data.totalPRs?.toLocaleString() || '0'} 
            icon={<Branch size={24} />} 
          />
        </Column>
        <Column lg={4} md={4} sm={4}>
          <Card 
            title="Active Contributors" 
            value={data.activeContributors?.toLocaleString() || '0'} 
            icon={<User size={24} />} 
          />
        </Column>
        <Column lg={4} md={4} sm={4}>
          <Card 
            title="Total Commits" 
            value={data.totalCommits?.toLocaleString() || '0'} 
            icon={<Commit size={24} />} 
          />
        </Column>
      </Grid>

      {/* Charts Row */}
      {data.chartData && (
        <Grid fullWidth style={{ marginBottom: '1rem' }}>
          <Column lg={8} md={8} sm={4}>
            <LOCByTechnologyChart data={data.chartData.locByTech} />
          </Column>
          <Column lg={8} md={8} sm={4}>
            <PullRequestActivityChart data={data.chartData.prActivity} />
          </Column>
        </Grid>
      )}

      {/* Repository Metrics Table */}
      {data.repositories && data.repositories.length > 0 && (
        <Grid fullWidth>
          <Column lg={16} md={8} sm={4}>
            <RepositoryMetricsTable repositories={data.repositories} />
          </Column>
        </Grid>
      )}

      {/* Show message if no repositories */}
      {(!data.repositories || data.repositories.length === 0) && (
        <div style={{ 
          padding: '1rem', 
          backgroundColor: '#e5f6ff', 
          border: '1px solid #0043ce',
          borderRadius: '4px',
          marginBottom: '1rem'
        }}>
          <strong>No Repository Data</strong>
          <p style={{ margin: '0.5rem 0 0 0' }}>
            No repository metrics available for this team.
          </p>
        </div>
      )}
    </div>
  );
};

export default GithubMetrics; 