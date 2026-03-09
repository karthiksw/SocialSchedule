import React from 'react';
import Card from '../../../components/common/Card';
import LOCByTechnologyChart from './LOCByTechnologyChart';
import PullRequestActivityChart from './PullRequestActivityChart';
import RepositoryMetricsTable from './RepositoryMetricsTable';

const GithubMetrics = ({ data }) => {
  // Sample data for demonstration - replace with actual data from props
  const sampleData = {
    totalPRs: 156,
    activeContributors: 12,
    totalCommits: 2847,
    repositories: [
      {
        id: 1,
        name: 'frontend-app',
        description: 'React-based frontend application',
        linesOfCode: 45000,
        languages: { JavaScript: 30000, TypeScript: 15000 },
        activeContributors: 8,
        topContributors: [
          { name: 'John Doe', commits: 45 },
          { name: 'Jane Smith', commits: 32 },
          { name: 'Bob Johnson', commits: 28 }
        ],
        totalCommits: 1250,
        commitFrequency: 15,
        pullRequests: { total: 89, merged: 76, avgReviewTime: '2.3 days' },
        issues: { total: 45, open: 12, avgResolutionTime: '5.1 days' },
        lastUpdated: '2024-01-15'
      },
      {
        id: 2,
        name: 'backend-api',
        description: 'Python Flask backend API',
        linesOfCode: 32000,
        languages: { Python: 28000, SQL: 4000 },
        activeContributors: 6,
        topContributors: [
          { name: 'Alice Brown', commits: 38 },
          { name: 'Charlie Wilson', commits: 25 },
          { name: 'Diana Davis', commits: 22 }
        ],
        totalCommits: 890,
        commitFrequency: 12,
        pullRequests: { total: 67, merged: 58, avgReviewTime: '1.8 days' },
        issues: { total: 34, open: 8, avgResolutionTime: '4.2 days' },
        lastUpdated: '2024-01-14'
      }
    ],
    chartData: {
      locByTech: {
        labels: ['JavaScript', 'Python', 'TypeScript', 'SQL', 'CSS', 'HTML'],
        values: [30000, 28000, 15000, 4000, 3000, 2000]
      },
      prActivity: {
        labels: ['Week 1', 'Week 2', 'Week 3', 'Week 4', 'Week 5', 'Week 6'],
        created: [12, 19, 15, 25, 22, 30],
        merged: [8, 15, 12, 20, 18, 25],
        closed: [2, 3, 2, 4, 3, 5]
      }
    }
  };

  // Use provided data or fall back to sample data
  const metricsData = data || sampleData;

  return (
    <div>
      <h3>GitHub Metrics</h3>
      
      {/* Summary Cards */}
      <div className="row mb-4">
        <div className="col-md-4">
          <Card 
            title="Total PRs" 
            value={metricsData.totalPRs?.toLocaleString() || '-'} 
            icon={<i className="bi bi-git" />} 
          />
        </div>
        <div className="col-md-4">
          <Card 
            title="Active Contributors" 
            value={metricsData.activeContributors?.toLocaleString() || '-'} 
            icon={<i className="bi bi-people" />} 
          />
        </div>
        <div className="col-md-4">
          <Card 
            title="Total Commits" 
            value={metricsData.totalCommits?.toLocaleString() || '-'} 
            icon={<i className="bi bi-arrow-repeat" />} 
          />
        </div>
      </div>

      {/* Charts Row */}
      <div className="row mb-4">
        <div className="col-md-6">
          <LOCByTechnologyChart data={metricsData.chartData?.locByTech} />
        </div>
        <div className="col-md-6">
          <PullRequestActivityChart data={metricsData.chartData?.prActivity} />
        </div>
      </div>

      {/* Repository Metrics Table */}
      <div className="row">
        <div className="col-12">
          <RepositoryMetricsTable repositories={metricsData.repositories} />
        </div>
      </div>
    </div>
  );
};

export default GithubMetrics; 