import React, { useEffect, useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAppContext } from '../store/AppContext';
import { teamsApi } from '../api/teamsApi';
import './MainLayout.css';

const MainLayout = () => {
  const { state, actions } = useAppContext();
  const navigate = useNavigate();
  const [dropdownOpen, setDropdownOpen] = useState(false);

  // Load teams from API on component mount
  useEffect(() => {
    const loadTeams = async () => {
      try {
        actions.setLoading(true);
        console.log('Loading teams...');
        
        // First, check if backend is accessible
        console.log('Checking backend health...');
        const healthCheck = await teamsApi.healthCheck();
        console.log('Health check result:', healthCheck);
        
        if (!healthCheck.success) {
          throw new Error(`Backend not accessible: ${healthCheck.error}`);
        }
        
        // Try the header approach first
        let response;
        try {
          console.log('Trying header approach...');
          response = await teamsApi.getTeams();
          console.log('Header approach successful:', response);
        } catch (error) {
          // Fallback to query parameter approach
          console.log('Header approach failed, trying query parameter approach:', error);
          response = await teamsApi.getTeamsWithQuery();
          console.log('Query parameter approach successful:', response);
        }
        
        if (response && response.success) {
          console.log('Setting teams:', response.teams);
          actions.setTeams(response.teams);
        } else {
          console.error('Failed to load teams - no success response:', response);
          actions.addFlashMessage('Failed to load teams', 'error');
        }
      } catch (error) {
        console.error('Error loading teams:', error);
        actions.addFlashMessage(`Error loading teams: ${error.message}`, 'error');
      } finally {
        actions.setLoading(false);
      }
    };

    // Load teams on mount
    loadTeams();
  }, []);

  // Note: Removed automatic team restoration from localStorage
  // This ensures that when visiting the app, users see team selection cards
  // unless they explicitly select a team during their session

  const handleTeamSelect = async (teamId) => {
    const team = state.teams.find(t => t.id === teamId);
    if (team) {
      try {
        console.log('Selecting team:', team);
        
        // Set team in frontend state first
        actions.selectTeam(team);
        console.log('Team set in frontend state:', team);
        
        // Set team in backend session
        const response = await fetch('/select-team', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          credentials: 'include',
          body: JSON.stringify({ team_id: teamId })
        });
        
        if (response.ok) {
          const data = await response.json();
          console.log('Backend team selection response:', data);
          actions.addFlashMessage(`Team "${team.name}" selected successfully!`, 'success');
        } else {
          console.error('Failed to set team in backend session');
          actions.addFlashMessage('Team selected in frontend but backend session update failed', 'warning');
        }
      } catch (error) {
        console.error('Error setting team in backend session:', error);
        actions.addFlashMessage('Team selected in frontend but backend session update failed', 'warning');
      }
      
      setDropdownOpen(false);
      
      // Force a re-render by updating the state
      setTimeout(() => {
        console.log('Current selected team state:', state.selectedTeam);
      }, 100);
    }
  };

  const handleClearSelection = async () => {
    try {
      // Clear team from frontend state
      actions.selectTeam(null);
      localStorage.removeItem('selectedTeamId');
      
      // Clear team from backend session by setting it to null
      const response = await fetch('/select-team', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include',
        body: JSON.stringify({ team_id: null })
      });
      
      if (response.ok) {
        actions.addFlashMessage('Team selection cleared', 'info');
      } else {
        console.error('Failed to clear team from backend session');
        actions.addFlashMessage('Team cleared from frontend but backend session update failed', 'warning');
      }
    } catch (error) {
      console.error('Error clearing team from backend session:', error);
      actions.addFlashMessage('Team cleared from frontend but backend session update failed', 'warning');
    }
    
    setDropdownOpen(false);
  };

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownOpen && !event.target.closest('.team-dropdown')) {
        setDropdownOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [dropdownOpen]);

  // Auto-dismiss flash messages after 3 seconds
  useEffect(() => {
    if (state.flashMessages.length > 0) {
      const timers = state.flashMessages.map((message, index) => {
        return setTimeout(() => {
          actions.removeFlashMessage(message.id);
        }, 3000 + (index * 500)); // 3 seconds + 500ms delay for each subsequent message
      });

      return () => {
        timers.forEach(timer => clearTimeout(timer));
      };
    }
  }, [state.flashMessages, actions]);

  if (state.loading) {
    return (
      <div className="loading-container" style={{ 
        display: 'flex', 
        justifyContent: 'center', 
        alignItems: 'center', 
        height: '100vh' 
      }}>
        <div>Loading...</div>
      </div>
    );
  }

  // Show error state if no teams loaded and not loading
  if (state.teams.length === 0 && !state.loading) {
    return (
      <div style={{ padding: '0rem' }}>
        <div style={{ 
          padding: '1rem', 
          backgroundColor: '#ffebee', 
          border: '1px solid #f44336',
          borderRadius: '4px',
          maxWidth: '600px',
          margin: '0 auto'
        }}>
          <strong>Connection Error</strong>
          <p style={{ margin: '0.5rem 0 0 0' }}>
            Unable to load teams from the server. Please ensure the Flask backend server is running and you have teams configured in the database.
          </p>
          <button 
            onClick={() => window.location.reload()}
            style={{ 
              marginTop: '1rem',
              padding: '0.5rem 1rem',
              backgroundColor: '#f44336',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer'
            }}
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="main-layout">
      {/* Header - Full Width */}
      <header style={{ 
        backgroundColor: '#161616', 
        color: 'white', 
        padding: '0 1rem',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        height: '60px',
        position: 'fixed',
        left: 0,
        top: 0,
        width: '100vw',
        zIndex: 101
      }}>
        <div style={{ display: 'flex', alignItems: 'center' }}>
          <span style={{ fontSize: '1.5rem', marginRight: '0.5rem' }}>📈</span>
          <h1 style={{ margin: 0, fontSize: '1.25rem' }}>
            Performance Insights
          </h1>
          </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          {/* Team Selector Dropdown */}
          <div className="team-dropdown" style={{ position: 'relative' }}>
            <button
              onClick={() => setDropdownOpen(!dropdownOpen)}
              style={{
                padding: '0.5rem 1rem',
                backgroundColor: 'transparent',
                color: 'white',
                border: '1px solid #525252',
                borderRadius: '4px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '0.5rem'
              }}
            >
              <span style={{ fontSize: '1rem' }}>👥</span>
              {state.selectedTeam ? state.selectedTeam.name : 'Select Team'}
              <span>▼</span>
            </button>
            
            {dropdownOpen && (
              <div style={{
                position: 'absolute',
                top: '100%',
                right: 0,
                backgroundColor: '#262626',
                border: '1px solid #525252',
                borderRadius: '4px',
                minWidth: '200px',
                zIndex: 1000,
                marginTop: '0.25rem'
              }}>
                {state.teams.map(team => (
                  <button
                    key={team.id}
                    onClick={() => handleTeamSelect(team.id)}
                    style={{
                      width: '100%',
                      padding: '0.75rem 1rem',
                      backgroundColor: 'transparent',
                      color: 'white',
                      border: 'none',
                      textAlign: 'left',
                      cursor: 'pointer',
                      borderBottom: '1px solid #525252',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '0.5rem'
                    }}
                    onMouseEnter={(e) => e.target.style.backgroundColor = '#393939'}
                    onMouseLeave={(e) => e.target.style.backgroundColor = 'transparent'}
                  >
                    <span style={{ fontSize: '1rem' }}>👥</span>
                    {team.name}
                  </button>
                ))}
                {state.selectedTeam && (
                  <button
                    onClick={handleClearSelection}
                    style={{
                      width: '100%',
                      padding: '0.75rem 1rem',
                      backgroundColor: 'transparent',
                      color: '#ff6b6b',
                      border: 'none',
                      textAlign: 'left',
                      cursor: 'pointer',
                      borderTop: '2px solid #525252',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '0.5rem'
                    }}
                    onMouseEnter={(e) => e.target.style.backgroundColor = '#393939'}
                    onMouseLeave={(e) => e.target.style.backgroundColor = 'transparent'}
                  >
                    <span style={{ fontSize: '1rem' }}>✕</span>
                    Clear Selection
                  </button>
                )}
            </div>
            )}
          </div>
          
          <button
            onClick={() => navigate('/teams')}
            style={{
              padding: '0.5rem',
              backgroundColor: 'transparent',
              color: 'white',
              border: '1px solid #525252',
              borderRadius: '4px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}
            title="Manage Teams"
          >
            <span style={{ fontSize: '1.2rem' }}>➕</span>
          </button>
        </div>
      </header>

      {/* Fixed Sidebar */}
        <nav style={{ 
        width: '220px',
        backgroundColor: '#161616', 
          color: 'white',
        padding: 0,
        margin: 0,
        border: 'none',
        position: 'fixed',
        left: 0,
        top: 0,
        height: '100vh',
        zIndex: 100,
        boxSizing: 'border-box',
        overflow: 'hidden',
      }}>
        <div style={{ padding: 0, margin: 0, marginTop: '60px', boxSizing: 'border-box' }}>
          {/* Sidebar Links */}
            <NavLink
              to="/metrics"
              style={({ isActive }) => {
                const opacity = state.selectedTeam ? 1 : 0.5;
                return {
                display: 'flex',
                alignItems: 'center',
                flexDirection: 'row',
                padding: '0.75rem 0 0.75rem 1rem',
                  color: 'white',
                  textDecoration: 'none',
                  backgroundColor: isActive ? '#0f62fe' : 'transparent',
                  borderRadius: '4px',
                  marginBottom: '0.5rem',
                  opacity: opacity,
                cursor: state.selectedTeam ? 'pointer' : 'not-allowed',
                whiteSpace: 'normal',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                justifyContent: 'flex-start',
                fontWeight: 500,
                fontSize: '1rem',
                lineHeight: 1.2,
                width: '100%',
                boxSizing: 'border-box',
                paddingRight: '0.5rem',
                maxWidth: '100%'
                };
              }}
            >
            <span style={{ fontSize: '1.2rem', flexShrink: 0, textAlign: 'left', margin: 0, padding: 0 }}>📊</span>
            <span style={{ textAlign: 'left', wordBreak: 'break-word', width: '100%', margin: 0, padding: 0 }}>Metrics Dashboard</span>
              </NavLink>
            
            <NavLink
              to="/insights"
              style={({ isActive }) => ({
              display: 'flex',
              alignItems: 'center',
              flexDirection: 'row',
              padding: '0.75rem 0 0.75rem 1rem',
                color: 'white',
                textDecoration: 'none',
                backgroundColor: isActive ? '#0f62fe' : 'transparent',
                borderRadius: '4px',
                marginBottom: '0.5rem',
              opacity: state.selectedTeam ? 1 : 0.5,
              whiteSpace: 'normal',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              justifyContent: 'flex-start',
              fontWeight: 500,
              fontSize: '1rem',
              lineHeight: 1.2,
              width: '100%',
              boxSizing: 'border-box',
              paddingRight: '0.5rem',
              maxWidth: '100%'
              })}
            >
            <span style={{ fontSize: '1.2rem', flexShrink: 0, textAlign: 'left', margin: 0, padding: 0 }}>💡</span>
            <span style={{ textAlign: 'left', wordBreak: 'break-word', width: '100%', margin: 0, padding: 0 }}>Performance Insights</span>
              </NavLink>
            
            <NavLink
              to="/teams"
              style={({ isActive }) => ({
              display: 'flex',
              alignItems: 'center',
              flexDirection: 'row',
              padding: '0.75rem 0 0.75rem 1rem',
                color: 'white',
                textDecoration: 'none',
                backgroundColor: isActive ? '#0f62fe' : 'transparent',
                borderRadius: '4px',
              marginBottom: '0.5rem',
              whiteSpace: 'normal',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              justifyContent: 'flex-start',
              fontWeight: 500,
              fontSize: '1rem',
              lineHeight: 1.2,
              width: '100%',
              boxSizing: 'border-box',
              paddingRight: '0.5rem',
              maxWidth: '100%'
              })}
            >
            <span style={{ fontSize: '1.2rem', flexShrink: 0, textAlign: 'left', margin: 0, padding: 0 }}>⚙️</span>
            <span style={{ textAlign: 'left', wordBreak: 'break-word', width: '100%', margin: 0, padding: 0 }}>Team Configuration</span>
              </NavLink>
            
            <NavLink
              to="/batch-jobs"
              style={({ isActive }) => ({
              display: 'flex',
              alignItems: 'center',
              flexDirection: 'row',
              padding: '0.75rem 0 0.75rem 1rem',
                color: 'white',
                textDecoration: 'none',
                backgroundColor: isActive ? '#0f62fe' : 'transparent',
                borderRadius: '4px',
                marginBottom: '0.5rem',
              opacity: state.selectedTeam ? 1 : 0.5,
              whiteSpace: 'normal',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              justifyContent: 'flex-start',
              fontWeight: 500,
              fontSize: '1rem',
              lineHeight: 1.2,
              width: '100%',
              boxSizing: 'border-box',
              paddingRight: '0.5rem',
              maxWidth: '100%'
              })}
            >
            <span style={{ fontSize: '1.2rem', flexShrink: 0, textAlign: 'left', margin: 0, padding: 0 }}>⏰</span>
            <span style={{ textAlign: 'left', wordBreak: 'break-word', width: '100%', margin: 0, padding: 0 }}>Batch Jobs</span>
              </NavLink>
          </div>
        </nav>

      {/* Main Content Area */}
        <main style={{ 
        marginLeft: '220px',
        marginTop: '60px',
        width: 'calc(100vw - 220px)',
        minHeight: 'calc(100vh - 60px)',
        backgroundColor: '#23272f',
        border: 'none',
        padding: 0,
        overflowX: 'hidden',
        position: 'relative',
        boxSizing: 'border-box'
        }}>
          {/* Flash Messages */}
          {state.flashMessages.length > 0 && (
        <div style={{ marginBottom: '0rem' }}>
              {state.flashMessages.map((message) => (
                <div
                  key={message.id}
                  style={{
                    padding: '0.75rem 1rem',
                    marginBottom: '0.5rem',
                    borderRadius: '4px',
                    border: '1px solid',
                    backgroundColor: 
                      message.type === 'error' ? '#ffebee' :
                      message.type === 'success' ? '#e8f5e8' :
                      message.type === 'warning' ? '#fff3e0' :
                      '#e3f2fd',
                    borderColor:
                      message.type === 'error' ? '#f44336' :
                      message.type === 'success' ? '#4caf50' :
                      message.type === 'warning' ? '#ff9800' :
                      '#2196f3',
                    color:
                      message.type === 'error' ? '#c62828' :
                      message.type === 'success' ? '#2e7d32' :
                      message.type === 'warning' ? '#ef6c00' :
                      '#1565c0',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center'
                  }}
                >
                  <span>{message.message}</span>
                  <button
                    onClick={() => actions.removeFlashMessage(message.id)}
                    style={{
                      background: 'none',
                      border: 'none',
                      color: 'inherit',
                      cursor: 'pointer',
                      fontSize: '1.2rem',
                      padding: '0',
                      marginLeft: '1rem'
                    }}
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
          )}
          <Outlet />
        </main>

      {/* Footer */}
      <footer style={{
        backgroundColor: '#161616',
        color: 'white',
        padding: '1rem 0',
        marginTop: 'auto',
        marginLeft: '200px',
        width: 'auto',
        minWidth: 0
      }}>
        <div style={{ 
          maxWidth: '1200px', 
          margin: '0 auto', 
          padding: '0 1rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '1rem'
        }}>
          <div>
            <h6 style={{ margin: '0 0 0.5rem 0', fontSize: '1rem' }}>Performance Insights</h6>
            <p style={{ margin: 0, color: '#8d8d8d', fontSize: '0.875rem' }}>
              Comprehensive team performance analytics and insights.
            </p>
          </div>
          <div style={{ textAlign: 'right' }}>
            <small style={{ color: '#8d8d8d', fontSize: '0.75rem' }}>
              © 2024 Performance Insights. Built with React & IBM Carbon.
            </small>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default MainLayout;