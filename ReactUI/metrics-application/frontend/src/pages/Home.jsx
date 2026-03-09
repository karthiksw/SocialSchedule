import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Grid,
  Column,
  Tile,
  Button,
  ButtonSet,
  Dropdown,
  Tag
} from '@carbon/react';
import {
  Dashboard,
  UserMultiple,
  ArrowRight,
  Settings,
  Folder,
  ChartLine,
  Information,
  UserFollow,
  Camera,
  Renew,
  Edit,
  ArrowLeft,
  Add,
  CheckmarkFilled
} from '@carbon/icons-react';
import './Home.css';
import { useNavigate } from 'react-router-dom';

const Home = () => {
  const [teams, setTeams] = useState([]);
  const [selectedTeam, setSelectedTeam] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  const [alert, setAlert] = useState(null);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    // Fetch teams
    fetch('/api/teams')
      .then(res => res.json())
      .then(data => {
        setTeams(data.teams);
        setLoading(false);
      });

    // Fetch selected team
    fetch('/api/selected_team')
      .then(res => res.json())
      .then(data => {
        setSelectedTeam(data.selected_team);
      });
  }, []);

  // Helper for formatting dates
  const formatDate = (dateStr) => {
    const d = new Date(dateStr);
    return d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
  };
  const formatDateTime = (dateStr) => {
    const d = new Date(dateStr);
    return d.toLocaleString(undefined, { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  };

  // --- No Teams State ---
  if (!teams || teams.length === 0) {
    return (
      <Grid className="home-container">
        <Column lg={16} md={8} sm={4}>
          <div className="dashboard-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
            <h1><Dashboard size={32} className="dashboard-icon" /> Performance Insights Dashboard</h1>
            <Button kind="primary" renderIcon={Add} onClick={() => navigate('/teams')}>Manage Teams</Button>
          </div>
          <Tile style={{ textAlign: 'center', padding: '3rem 1rem' }}>
            <UserMultiple size={48} className="dashboard-icon" />
            <h3 style={{ marginTop: '1rem' }}>No Teams Found</h3>
            <p style={{ color: 'var(--cds-text-secondary)' }}>Get started by creating your first team to track performance insights.</p>
            <Button kind="primary" renderIcon={Add} style={{ marginTop: '1rem' }} onClick={() => navigate('/teams/new')}>Create First Team</Button>
          </Tile>
        </Column>
      </Grid>
    );
  }

  // --- Team Selection State ---
  if (!selectedTeam) {
    return (
      <Grid className="home-container">
        <Column lg={16} md={8} sm={4}>
          <div className="dashboard-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
            <h1><Dashboard size={32} className="dashboard-icon" /> Performance Insights Dashboard</h1>
            <Button kind="primary" renderIcon={Add} onClick={() => navigate('/teams')}>Manage Teams</Button>
          </div>
          <Tile style={{ marginBottom: '2rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
              <ArrowRight size={20} /> <span style={{ fontWeight: 600 }}>Select a Team</span>
            </div>
            <p style={{ color: 'var(--cds-text-secondary)' }}>Choose a team to view performance insights and analytics.</p>
            <Grid>
              {teams.map((team) => (
                <Column key={team.id} lg={5} md={4} sm={4} style={{ marginBottom: '1rem' }}>
                  <Tile style={{ background: 'var(--cds-layer-01)', textAlign: 'center' }}>
                    <UserMultiple size={32} className="dashboard-icon" />
                    <h6 style={{ marginTop: '0.5rem' }}>{team.name}</h6>
                    <Tag type="gray" style={{ margin: '0.5rem 0' }}>Created: {formatDate(team.created_at)}</Tag>
                    <a
                      href={`/select_team/${team.id}`}
                      className="cds--btn cds--btn--primary cds--btn--sm"
                      style={{ display: 'inline-flex', alignItems: 'center', gap: 4, textDecoration: 'none' }}
                    >
                      <span className="cds--btn__icon"><CheckmarkFilled size={16} /></span>
                      Select Team
                    </a>
                  </Tile>
                </Column>
              ))}
            </Grid>
          </Tile>
        </Column>
      </Grid>
    );
  }

  // --- Selected Team Dashboard State ---
  return (
    <Grid className="home-container">
      <Column lg={16} md={8} sm={4}>
        <div className="dashboard-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
          <h1><Dashboard size={32} className="dashboard-icon" /> {selectedTeam.name} - Team Dashboard</h1>
          <Button kind="primary" renderIcon={Add} onClick={() => navigate('/teams')}>Manage Teams</Button>
        </div>
        {/* Four main dashboard cards */}
        <Grid style={{ marginBottom: '2rem' }}>
          <Column lg={4} md={4} sm={4}>
            <Tile as={Link} to="/teams#tools-tab" style={{ textAlign: 'center', background: 'var(--cds-layer-01)', textDecoration: 'none' }}>
              <Settings size={32} className="dashboard-icon" />
              <h6 style={{ marginTop: '0.5rem' }}>Configurations</h6>
              <p style={{ color: 'var(--cds-text-secondary)', fontSize: '0.95rem' }}>Setup GitHub, Jira, SonarCube</p>
            </Tile>
          </Column>
          <Column lg={4} md={4} sm={4}>
            <Tile as={Link} to="/repositories" style={{ textAlign: 'center', background: 'var(--cds-layer-01)', textDecoration: 'none' }}>
              <Folder size={32} className="dashboard-icon" />
              <h6 style={{ marginTop: '0.5rem' }}>Repositories</h6>
              <p style={{ color: 'var(--cds-text-secondary)', fontSize: '0.95rem' }}>Manage code repositories</p>
            </Tile>
          </Column>
          <Column lg={4} md={4} sm={4}>
            <Tile as={Link} to="/metrics" style={{ textAlign: 'center', background: 'var(--cds-layer-01)', textDecoration: 'none' }}>
              <ChartLine size={32} className="dashboard-icon" />
              <h6 style={{ marginTop: '0.5rem' }}>Team Metrics</h6>
              <p style={{ color: 'var(--cds-text-secondary)', fontSize: '0.95rem' }}>View performance data</p>
            </Tile>
          </Column>
          <Column lg={4} md={4} sm={4}>
            <Tile as={Link} to="/insights" style={{ textAlign: 'center', background: 'var(--cds-layer-01)', textDecoration: 'none' }}>
              <Information size={32} className="dashboard-icon" />
              <h6 style={{ marginTop: '0.5rem' }}>AI Insights</h6>
              <p style={{ color: 'var(--cds-text-secondary)', fontSize: '0.95rem' }}>Get intelligent analysis</p>
            </Tile>
          </Column>
        </Grid>
        {/* Quick Actions and Team Info */}
        <Grid style={{ marginBottom: '2rem' }}>
          <Column lg={8} md={4} sm={4}>
            <Tile>
              <div style={{ marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <Information size={20} /> <span>Quick Actions</span>
              </div>
              <ButtonSet orientation="vertical">
                <Button kind="secondary" renderIcon={UserFollow} onClick={() => navigate(`/teams/${selectedTeam.id}/members`)}>Manage Team Members</Button>
                <Button kind="secondary" renderIcon={Camera} onClick={() => navigate('/snapshots')}>View Snapshots</Button>
                <Button
                  kind="secondary"
                  renderIcon={Renew}
                  disabled={refreshing}
                  onClick={async () => {
                    setRefreshing(true);
                    setAlert(null);
                    try {
                      const resp = await fetch(`/refresh-data/${selectedTeam.id}`, { method: 'POST', headers: { 'Content-Type': 'application/json' } });
                      if (resp.ok) {
                        window.location.reload();
                      } else {
                        setAlert({ type: 'error', message: 'Refresh failed. Please try again.' });
                      }
                    } catch {
                      setAlert({ type: 'error', message: 'Refresh failed. Please try again.' });
                    }
                    setRefreshing(false);
                  }}
                >
                  Refresh Data
                </Button>
              </ButtonSet>
            </Tile>
          </Column>
          <Column lg={8} md={4} sm={4}>
            <Tile>
              <div style={{ marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <Information size={20} /> <span>Team Information</span>
              </div>
              <p><strong>Team Name:</strong> {selectedTeam.name}</p>
              <p><strong>Created:</strong> {formatDate(selectedTeam.created_at)}</p>
              <p><strong>Last Updated:</strong> {formatDateTime(selectedTeam.updated_at)}</p>
              <ButtonSet>
                <Button kind="primary" size="sm" renderIcon={Edit} onClick={() => navigate(`/teams/${selectedTeam.id}/edit`)}>Edit Team</Button>
                <Button
                  kind="secondary"
                  size="sm"
                  renderIcon={ArrowLeft}
                  onClick={() => {
                    fetch('/api/select_team/', { method: 'POST' }).then(() => window.location.reload());
                  }}
                >
                  Change Team
                </Button>
              </ButtonSet>
            </Tile>
          </Column>
        </Grid>
        {/* Alert feedback */}
        {alert && <div style={{ margin: '1rem 0', color: alert.type === 'error' ? 'red' : 'green' }}>{alert.message}</div>}
      </Column>
    </Grid>
  );
};

export default Home; 