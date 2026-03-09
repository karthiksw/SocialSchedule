import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppContext } from '../store/AppContext';
import { Grid, Column, Button, Tile, Heading } from '@carbon/react';
import { UserMultiple, Folder, ChartBar, Add, Information } from '@carbon/icons-react';

const HomePage = () => {
  const { state, actions } = useAppContext();
  const navigate = useNavigate();

  // Debug: Log state changes
  useEffect(() => {
    console.log('HomePage - Current state:', {
      selectedTeam: state.selectedTeam,
      teamsCount: state.teams.length,
      hasSelectedTeam: !!state.selectedTeam
    });
  }, [state.selectedTeam, state.teams]);

  const handleTeamSelect = (team) => {
    console.log('HomePage - handleTeamSelect called with:', team);
    actions.selectTeam(team);
    actions.addFlashMessage(`Selected team: ${team.name}`, 'success');
  };

  const handleRefreshData = () => {
    if (!state.selectedTeam) {
      actions.addFlashMessage('Please select a team first', 'warning');
      return;
    }
    actions.addFlashMessage('Refreshing data...', 'info');
    // TODO: Implement actual refresh logic
  };

  const clearTeamSelection = () => {
    actions.selectTeam(null);
    localStorage.removeItem('selectedTeamId');
    actions.addFlashMessage('Team selection cleared', 'info');
  };

  const handleViewMetrics = () => {
    console.log('HomePage - handleViewMetrics called, selectedTeam:', state.selectedTeam);
    if (state.selectedTeam) {
      navigate('/metrics');
    } else {
      actions.addFlashMessage('Please select a team first', 'warning');
    }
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
                  <div style={{ fontSize: '2rem', color: '#0f62fe', marginBottom: '1rem' }}>👥</div>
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

  // Selected team dashboard
  return (
    <Grid fullWidth>
      <Column lg={16} md={8} sm={4}>
        {/* Team Dashboard Header */}
        <Tile style={{ 
          marginBottom: '2rem',
          border: '2px solid #0f62fe',
          backgroundColor: '#002d9c'
        }}>
          <div style={{ padding: '1.5rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', marginBottom: '1rem' }}>
              <div style={{ fontSize: '2rem', color: 'white', marginRight: '0.5rem' }}>👥</div>
              <Heading style={{ color: 'white', margin: 0 }}>
                {state.selectedTeam.name} - Team Dashboard
              </Heading>
            </div>
          </div>
        </Tile>

        {/* Dashboard Cards */}
        <Grid fullWidth style={{ marginBottom: '2rem' }}>
          <Column lg={4} md={4} sm={4}>
            <Tile style={{ 
              textAlign: 'center', 
              padding: '1.5rem',
              backgroundColor: '#393939',
              border: '1px solid #525252'
            }}>
              <div style={{ fontSize: '2rem', color: '#0f62fe', marginBottom: '1rem' }}>🔧</div>
              <Heading style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>
                Configurations
              </Heading>
              <p style={{ color: '#8d8d8d', fontSize: '0.875rem', marginBottom: '1rem' }}>
                Setup GitHub, Jira, SonarCube
              </p>
              <Button 
                kind="ghost" 
                size="sm"
                onClick={() => navigate('/teams')}
              >
                Configure
              </Button>
            </Tile>
          </Column>

          <Column lg={4} md={4} sm={4}>
            <Tile style={{ 
              textAlign: 'center', 
              padding: '1.5rem',
              backgroundColor: '#393939',
              border: '1px solid #525252'
            }}>
              <div style={{ fontSize: '2rem', color: '#0f62fe', marginBottom: '1rem' }}>📁</div>
              <Heading style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>
                Repositories
              </Heading>
              <p style={{ color: '#8d8d8d', fontSize: '0.875rem', marginBottom: '1rem' }}>
                Manage code repositories
              </p>
              <Button 
                kind="ghost" 
                size="sm"
                onClick={() => navigate('/teams')}
              >
                Manage
              </Button>
            </Tile>
          </Column>

          <Column lg={4} md={4} sm={4}>
            <Tile style={{ 
              textAlign: 'center', 
              padding: '1.5rem',
              backgroundColor: '#393939',
              border: '1px solid #525252'
            }}>
              <div style={{ fontSize: '2rem', color: '#0f62fe', marginBottom: '1rem' }}>📊</div>
              <Heading style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>
                Team Metrics
              </Heading>
              <p style={{ color: '#8d8d8d', fontSize: '0.875rem', marginBottom: '1rem' }}>
                View performance data
              </p>
              <Button 
                kind="ghost" 
                size="sm"
                onClick={handleViewMetrics}
              >
                View Metrics
              </Button>
            </Tile>
          </Column>

          <Column lg={4} md={4} sm={4}>
            <Tile style={{ 
              textAlign: 'center', 
              padding: '1.5rem',
              backgroundColor: '#393939',
              border: '1px solid #525252'
            }}>
              <div style={{ fontSize: '2rem', color: '#0f62fe', marginBottom: '1rem' }}>💡</div>
              <Heading style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>
                AI Insights
              </Heading>
              <p style={{ color: '#8d8d8d', fontSize: '0.875rem', marginBottom: '1rem' }}>
                Get intelligent analysis
              </p>
              <Button 
                kind="ghost" 
                size="sm"
                onClick={() => navigate('/insights')}
              >
                Get Insights
              </Button>
            </Tile>
          </Column>
        </Grid>

        {/* Quick Actions and Team Information */}
        <Grid fullWidth>
          <Column lg={8} md={8} sm={4}>
            <Tile style={{ marginBottom: '1rem' }}>
              <div style={{ padding: '1.5rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', marginBottom: '1rem' }}>
                  <div style={{ fontSize: '1.5rem', color: '#0f62fe', marginRight: '0.5rem' }}>➕</div>
                  <Heading style={{ fontSize: '1.125rem', margin: 0 }}>
                    Quick Actions
                  </Heading>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                  <Button 
                    kind="ghost" 
                    onClick={() => navigate('/teams')}
                  >
                    Manage Team Members
                  </Button>
                  <Button 
                    kind="ghost" 
                    onClick={() => navigate('/snapshots')}
                  >
                    View Snapshots
                  </Button>
                  <Button 
                    kind="ghost" 
                    onClick={handleRefreshData}
                  >
                    Refresh Data
                  </Button>
                </div>
              </div>
            </Tile>
          </Column>

          <Column lg={8} md={8} sm={4}>
            <Tile style={{ marginBottom: '1rem' }}>
              <div style={{ padding: '1.5rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', marginBottom: '1rem' }}>
                  <div style={{ fontSize: '1.5rem', color: '#0f62fe', marginRight: '0.5rem' }}>ℹ️</div>
                  <Heading style={{ fontSize: '1.125rem', margin: 0 }}>
                    Team Information
                  </Heading>
                </div>
                <div style={{ marginBottom: '1rem' }}>
                  <p style={{ margin: '0.5rem 0' }}>
                    <strong>Team Name:</strong> {state.selectedTeam.name}
                  </p>
                  <p style={{ margin: '0.5rem 0' }}>
                    <strong>Created:</strong> {new Date(state.selectedTeam.created_at).toLocaleDateString('en-US', { 
                      year: 'numeric', 
                      month: 'long', 
                      day: 'numeric' 
                    })}
                  </p>
                  <p style={{ margin: '0.5rem 0' }}>
                    <strong>Last Updated:</strong> {new Date(state.selectedTeam.updated_at).toLocaleString('en-US', { 
                      year: 'numeric', 
                      month: 'long', 
                      day: 'numeric',
                      hour: 'numeric',
                      minute: 'numeric'
                    })}
                  </p>
                </div>
                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <Button 
                    kind="ghost" 
                    size="sm"
                    onClick={() => navigate('/teams')}
                  >
                    Edit Team
                  </Button>
                  <Button 
                    kind="ghost" 
                    size="sm"
                    onClick={clearTeamSelection}
                  >
                    Change Team
                  </Button>
                </div>
              </div>
            </Tile>
          </Column>
        </Grid>
      </Column>
    </Grid>
  );
};

export default HomePage; 