import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppContext } from '../store/AppContext';
import { Grid, Column, Select, SelectItem, Button, Heading, Tile, Tag } from '@carbon/react';
import { ChartLine, Renew, ArrowRight } from '@carbon/icons-react';
import Spinner from '../components/common/Spinner';
import MetricsAccordion from '../features/metrics/MetricsAccordion';
import { metricsApi } from '../api/metricsApi';

const MetricsPage = () => {
  const { state, actions } = useAppContext();
  const [dateRange, setDateRange] = useState(30);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [metricsData, setMetricsData] = useState(null);
  const navigate = useNavigate();

  // Load metrics data when team is selected
  useEffect(() => {
    if (state.selectedTeam) {
      loadMetricsData();
    }
  }, [state.selectedTeam, dateRange]);

  const loadMetricsData = async () => {
    if (!state.selectedTeam) return;

    try {
      setLoading(true);
      setError(null);
      
      console.log(`Loading metrics for team ${state.selectedTeam.id} with date range ${dateRange} days`);
      
      // Fetch all metrics data
      const response = await metricsApi.getAllMetrics(state.selectedTeam.id, dateRange);
      
      if (response.success) {
        console.log('Metrics data loaded:', response.data);
        setMetricsData(response.data);
      } else {
        console.error('Failed to load metrics:', response.error);
        setError(response.error);
        actions.addFlashMessage(`Error loading metrics: ${response.error}`, 'error');
      }
    } catch (error) {
      console.error('Error loading metrics:', error);
      setError('Failed to load metrics. Please try again.');
      actions.addFlashMessage('Error loading metrics', 'error');
    } finally {
      setLoading(false);
    }
  };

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
      
      const response = await metricsApi.refreshMetrics(state.selectedTeam.id, dateRange);
      
      if (response.success) {
        console.log('Data refreshed:', response.data);
        setMetricsData(response.data);
        actions.addFlashMessage('Data refreshed successfully', 'success');
      } else {
        console.error('Failed to refresh data:', response.error);
        setError(response.error);
        actions.addFlashMessage(`Error refreshing data: ${response.error}`, 'error');
      }
    } catch (error) {
      console.error('Error refreshing data:', error);
      setError('Failed to refresh data. Please try again.');
      actions.addFlashMessage('Error refreshing data', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleTeamSelect = (team) => {
    actions.selectTeam(team);
    actions.addFlashMessage(`Selected team: ${team.name}`, 'success');
  };

  const clearTeamSelection = () => {
    actions.selectTeam(null);
    localStorage.removeItem('selectedTeamId');
    actions.addFlashMessage('Team selection cleared', 'info');
  };

  // If no teams exist
  if (state.teams.length === 0) {
    return (
      <Grid fullWidth>
        <Column lg={16} md={8} sm={4}>
          <Tile style={{ 
            padding: '2rem', 
            textAlign: 'center',
            backgroundColor: '#f4f4f4',
            borderRadius: '8px',
            marginTop: '2rem'
          }}>
            <div style={{ fontSize: '3rem', color: '#6f6f6f', marginBottom: '1rem' }}>👥</div>
            <Heading>No Teams Found</Heading>
            <p style={{ color: '#6f6f6f', marginBottom: '2rem' }}>
              Get started by creating your first team to track performance insights.
            </p>
            <Button 
              kind="primary" 
              onClick={() => navigate('/teams')}
            >
              Create First Team
            </Button>
          </Tile>
        </Column>
      </Grid>
    );
  }

  // If no team is selected, show team selection
  if (!state.selectedTeam) {
    return (
      <Grid fullWidth>
        <Column lg={16} md={8} sm={4}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
            <div>
              <Heading>Select a Team</Heading>
              <p style={{ color: '#6f6f6f', margin: '0.5rem 0 0 0' }}>
                Choose a team to view performance insights and analytics.
              </p>
            </div>
            <Button 
              kind="ghost" 
              onClick={() => navigate('/teams')}
            >
              Manage Teams
            </Button>
          </div>

          <Grid fullWidth>
            {state.teams.map((team, index) => (
              <Column key={team.id} lg={4} md={4} sm={4}>
                <Tile style={{ 
                  textAlign: 'center', 
                  padding: '1.5rem',
                  marginBottom: '1rem',
                  backgroundColor: '#262626',
                  border: '1px solid #525252'
                }}>
                  <div style={{ fontSize: '1.5rem', color: '#0f62fe', marginBottom: '1rem' }}>👥</div>
                  <Heading style={{ fontSize: '1.25rem', marginBottom: '0.5rem' }}>
                    {team.name}
                  </Heading>
                  <p style={{ color: '#8d8d8d', fontSize: '0.875rem', marginBottom: '1.5rem' }}>
                    Created: {new Date(team.created_at).toLocaleDateString()}
                  </p>
                  <Button 
                    kind="primary" 
                    size="sm"
                    onClick={() => handleTeamSelect(team)}
                  >
                    Select Team
                  </Button>
                </Tile>
              </Column>
            ))}
          </Grid>
        </Column>
      </Grid>
    );
  }

  // Selected team dashboard - show metrics
  return (
    <Grid fullWidth>
      <Column lg={16} md={8} sm={4}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', marginBottom: '0.5rem' }}>
              <ChartLine size={24} style={{ marginRight: '0.5rem' }} />
              <Heading>Metrics Dashboard</Heading>
            </div>
            <small style={{ color: '#6f6f6f' }}>
              Team: {state.selectedTeam.name}
            </small>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <label>Time Period:</label>
              <Select
                value={dateRange}
                onChange={e => handleDateRangeChange(Number(e.target.value))}
                style={{ width: 'auto' }}
              >
                <SelectItem value={7} text="7 days" />
                <SelectItem value={14} text="14 days" />
                <SelectItem value={30} text="30 days" />
                <SelectItem value={60} text="60 days" />
                <SelectItem value={180} text="180 days" />
                <SelectItem value={360} text="360 days" />
              </Select>
            </div>
            <Button
              kind="ghost"
              renderIcon={Renew}
              onClick={handleRefreshData}
              disabled={loading}
            >
              Refresh Data
            </Button>
          </div>
        </div>

        {loading && <Spinner message="Loading metrics..." />}
        {error && (
          <Tile style={{ 
            padding: '1rem', 
            backgroundColor: '#ffebee', 
            border: '1px solid #f44336',
            borderRadius: '4px',
            marginBottom: '1rem'
          }}>
            <strong>Error</strong>
            <p style={{ margin: '0.5rem 0 0 0' }}>{error}</p>
          </Tile>
        )}
        {!loading && !error && metricsData && (
          <MetricsAccordion metricsData={metricsData} />
        )}
      </Column>
    </Grid>
  );
};

export default MetricsPage; 