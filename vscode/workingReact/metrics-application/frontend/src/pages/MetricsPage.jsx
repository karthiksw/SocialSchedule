import React, { useState, useEffect } from 'react';
import { useAppContext } from '../store/AppContext';
import Spinner from '../components/common/Spinner';
import MetricsAccordion from '../features/metrics/MetricsAccordion';

const MetricsPage = () => {
  const { state, actions } = useAppContext();
  const [dateRange, setDateRange] = useState(30);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [metricsData, setMetricsData] = useState(null);

  // Sample metrics data for demonstration
  const sampleMetricsData = {
    github: {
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
    },
    jira: {
      totalIssues: 234,
      completedSprints: 8,
      storyPoints: 156
    },
    sonar: {
      codeSmells: 45,
      coverage: '78%',
      bugs: 12
    }
  };

  // Load sample data when team is selected
  useEffect(() => {
    if (state.selectedTeam) {
      setLoading(true);
      // Simulate API call delay
      setTimeout(() => {
        setMetricsData(sampleMetricsData);
        setLoading(false);
      }, 1000);
    }
  }, [state.selectedTeam]);

  const handleDateRangeChange = (newRange) => {
    setDateRange(newRange);
    actions.setDateRange(newRange);
  };

  const handleRefreshData = async () => {
    if (!state.selectedTeam) return;

    try {
      setLoading(true);
      setError(null);
      
      actions.addFlashMessage('Refreshing data...', 'info');
      
      // Simulate refresh delay
      setTimeout(() => {
        setMetricsData(sampleMetricsData);
        setLoading(false);
        actions.addFlashMessage('Data refreshed successfully', 'success');
      }, 2000);
      
    } catch (error) {
      console.error('Error refreshing data:', error);
      setError('Failed to refresh data. Please try again.');
      actions.addFlashMessage('Error refreshing data', 'danger');
      setLoading(false);
    }
  };

  // Show team selection message if no team is selected
  if (!state.selectedTeam) {
    return (
      <div className="container">
        <div className="alert alert-info">
          <i className="bi bi-info-circle"></i>
          <strong>Select a Team:</strong> Please select a team from the dropdown in the top-right corner to view metrics.
        </div>
      </div>
    );
  }

  return (
    <div className="container">
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h1><i className="bi bi-graph-up"></i> Metrics Dashboard</h1>
          <small className="text-muted">
            <i className="bi bi-people"></i> Team: {state.selectedTeam.name}
          </small>
        </div>
        <div className="d-flex align-items-center gap-3">
          <div>
            <label className="me-2">Time Period:</label>
            <select
              className="form-select d-inline-block w-auto"
              value={dateRange}
              onChange={e => handleDateRangeChange(Number(e.target.value))}
            >
              <option value={7}>7 days</option>
              <option value={14}>14 days</option>
              <option value={30}>30 days</option>
              <option value={60}>60 days</option>
              <option value={180}>180 days</option>
              <option value={360}>360 days</option>
            </select>
          </div>
          <button 
            className="btn btn-outline-primary"
            onClick={handleRefreshData}
            disabled={loading}
          >
            <i className="bi bi-arrow-clockwise"></i> Refresh Data
          </button>
        </div>
      </div>

      {loading && <Spinner message="Loading metrics..." />}
      {error && (
        <div className="alert alert-danger">
          <i className="bi bi-exclamation-triangle"></i> {error}
        </div>
      )}
      {!loading && !error && metricsData && (
        <MetricsAccordion metricsData={metricsData} />
      )}
    </div>
  );
};

export default MetricsPage; 