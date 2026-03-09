import React, { useEffect, useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAppContext } from '../store/AppContext';
import { teamsApi } from '../api/teamsApi';
import './MainLayout.css'; // Import CSS for styling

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

    if (state.teams.length === 0) {
      loadTeams();
    }
  }, []);

  // Load saved team from localStorage on mount
  useEffect(() => {
    const savedTeamId = localStorage.getItem('selectedTeamId');
    if (savedTeamId && state.teams.length > 0) {
      const team = state.teams.find(t => t.id === parseInt(savedTeamId));
      if (team) {
        actions.selectTeam(team);
      }
    }
  }, [state.teams]);

  const handleTeamSelect = (teamId) => {
    const team = state.teams.find(t => t.id === teamId);
    if (team) {
      actions.selectTeam(team);
      actions.addFlashMessage(`Selected team: ${team.name}`, 'success');
      setDropdownOpen(false);
      
      // Navigate to metrics page if not already there
      if (window.location.pathname === '/') {
        navigate('/metrics');
      }
    }
  };

  const toggleDropdown = () => {
    setDropdownOpen(!dropdownOpen);
  };

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownOpen && !event.target.closest('.dropdown')) {
        setDropdownOpen(false);
      }
    };

    document.addEventListener('click', handleClickOutside);
    return () => {
      document.removeEventListener('click', handleClickOutside);
    };
  }, [dropdownOpen]);

  if (state.loading) {
    return (
      <div className="loading-container">
        <div className="spinner-border text-primary" role="status">
          <span className="visually-hidden">Loading...</span>
        </div>
      </div>
    );
  }

  // Show error state if no teams loaded and not loading
  if (state.teams.length === 0 && !state.loading) {
    return (
      <div className="container mt-5">
        <div className="row justify-content-center">
          <div className="col-md-8">
            <div className="alert alert-danger">
              <h4 className="alert-heading">Connection Error</h4>
              <p>Unable to load teams from the server. Please ensure:</p>
              <ul>
                <li>The Flask backend server is running on <code>http://localhost:5000</code></li>
                <li>You have teams configured in the database</li>
                <li>There are no network connectivity issues</li>
              </ul>
              <hr />
              <p className="mb-0">
                <button 
                  className="btn btn-primary" 
                  onClick={() => window.location.reload()}
                >
                  Retry
                </button>
              </p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="main-layout">
      {/* Top Navigation */}
      <nav className="navbar navbar-expand-lg navbar-dark bg-dark fixed-top">
        <div className="container-fluid">
          <NavLink className="navbar-brand" to="/">
            <i className="bi bi-graph-up-arrow"></i> Performance Insights
          </NavLink>
          
          {/* Team Selection Dropdown - Top Right */}
          <div className="navbar-nav ms-auto">
            <div className="nav-item dropdown">
              <button 
                className="nav-link dropdown-toggle" 
                type="button" 
                onClick={toggleDropdown}
                aria-expanded={dropdownOpen}
              >
                <i className="bi bi-people-fill"></i> 
                {state.selectedTeam ? state.selectedTeam.name : 'Select Team'}
              </button>
              <ul className={`dropdown-menu dropdown-menu-end ${dropdownOpen ? 'show' : ''}`}>
                {state.teams.map((team) => (
                  <li key={team.id}>
                    <button 
                      className="dropdown-item" 
                      onClick={() => handleTeamSelect(team.id)}
                    >
                      <i className="bi bi-people"></i> {team.name}
                    </button>
                  </li>
                ))}
                <li><hr className="dropdown-divider" /></li>
                <li>
                  <NavLink className="dropdown-item" to="/teams" onClick={() => setDropdownOpen(false)}>
                    <i className="bi bi-plus-circle"></i> Manage Teams
                  </NavLink>
                </li>
              </ul>
            </div>
          </div>
        </div>
      </nav>

      {/* Main Layout Container */}
      <div className="container-fluid" style={{ marginTop: '60px' }}>
        <div className="row">
          {/* Sidebar Navigation */}
          <nav className="col-md-3 col-lg-2 d-md-block sidebar bg-dark">
            <div className="position-sticky pt-3">
              <ul className="nav flex-column">
                <li className="nav-item">
                  <NavLink 
                    className={({ isActive }) => 
                      `nav-link ${isActive ? 'active' : ''} ${!state.selectedTeam ? 'disabled' : ''}`
                    }
                    to={state.selectedTeam ? "/metrics" : "#"}
                    onClick={(e) => {
                      if (!state.selectedTeam) {
                        e.preventDefault();
                        actions.addFlashMessage('Please select a team first', 'warning');
                      }
                    }}
                  >
                    <i className="bi bi-graph-up"></i> Metrics Dashboard
                  </NavLink>
                </li>
                <li className="nav-item">
                  <NavLink 
                    className={({ isActive }) => 
                      `nav-link ${isActive ? 'active' : ''} ${!state.selectedTeam ? 'disabled' : ''}`
                    }
                    to={state.selectedTeam ? "/insights" : "#"}
                    onClick={(e) => {
                      if (!state.selectedTeam) {
                        e.preventDefault();
                        actions.addFlashMessage('Please select a team first', 'warning');
                      }
                    }}
                  >
                    <i className="bi bi-lightbulb"></i> Performance Insights
                  </NavLink>
                </li>
                <li className="nav-item">
                  <NavLink 
                    className={({ isActive }) => 
                      `nav-link ${isActive ? 'active' : ''} ${!state.selectedTeam ? 'disabled' : ''}`
                    }
                    to={state.selectedTeam ? "/teams" : "#"}
                    onClick={(e) => {
                      if (!state.selectedTeam) {
                        e.preventDefault();
                        actions.addFlashMessage('Please select a team first', 'warning');
                      }
                    }}
                  >
                    <i className="bi bi-gear"></i> Team Configuration
                  </NavLink>
                </li>
                <li className="nav-item">
                  <NavLink 
                    className={({ isActive }) => 
                      `nav-link ${isActive ? 'active' : ''} ${!state.selectedTeam ? 'disabled' : ''}`
                    }
                    to={state.selectedTeam ? "/batch-jobs" : "#"}
                    onClick={(e) => {
                      if (!state.selectedTeam) {
                        e.preventDefault();
                        actions.addFlashMessage('Please select a team first', 'warning');
                      }
                    }}
                  >
                    <i className="bi bi-clock-history"></i> Batch Jobs
                  </NavLink>
                </li>
              </ul>
            </div>
          </nav>

          {/* Main Content Area */}
          <main className="col-md-9 ms-sm-auto col-lg-10 px-md-4">
            {/* Flash Messages */}
            {state.flashMessages.length > 0 && (
              <div className="mt-3">
                {state.flashMessages.map((message) => (
                  <div 
                    key={message.id}
                    className={`alert alert-${message.type === 'error' ? 'danger' : message.type} alert-dismissible fade show`} 
                    role="alert"
                  >
                    {message.message}
                    <button 
                      type="button" 
                      className="btn-close" 
                      onClick={() => actions.removeFlashMessage(message.id)}
                    ></button>
                  </div>
                ))}
              </div>
            )}

            {/* Team Selection Alert for users without a team */}
            {!state.selectedTeam && (
              <div className="row mb-4">
                <div className="col-12">
                  <div className="alert alert-info">
                    <i className="bi bi-info-circle"></i>
                    <strong>Select a Team:</strong> Please select a team from the dropdown in the top-right corner to view metrics and insights.
                  </div>
                </div>
              </div>
            )}

            {/* Debug info */}
            <div className="mb-3">
              <small className="text-muted">
                Debug: Teams loaded: {state.teams.length}, Selected team: {state.selectedTeam ? state.selectedTeam.name : 'None'}
                <br />
                Teams data: {JSON.stringify(state.teams.map(t => ({ id: t.id, name: t.name })))}
                <br />
                Dropdown open: {dropdownOpen ? 'Yes' : 'No'}
              </small>
            </div>

            {/* Main Content */}
            <div className="my-4">
              <Outlet context={{ selectedTeam: state.selectedTeam, addFlashMessage: actions.addFlashMessage }} />
            </div>
          </main>
        </div>
      </div>

      {/* Footer */}
      <footer className="bg-dark text-light py-4 mt-5">
        <div className="container">
          <div className="row">
            <div className="col-md-6">
              <h6>Performance Insights</h6>
              <p className="text-muted">Comprehensive team performance analytics and insights.</p>
            </div>
            <div className="col-md-6 text-md-end">
              <small className="text-muted">
                © 2024 Performance Insights. Built with React & Bootstrap.
              </small>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default MainLayout;