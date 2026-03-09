import React, { useState, useEffect } from 'react';
import { Grid, Column, Heading, Tile, Tag } from '@carbon/react';
import { Code, User, Renew, ChartBar, Folder } from '@carbon/icons-react';
import Card from '../../../components/common/Card';
import LOCByTechnologyChart from './LOCByTechnologyChart';
import RepositoryMetricsTable from './RepositoryMetricsTable';
import ActiveContributors from './ActiveContributors';
import { useAppContext } from '../../../store/AppContext';

const GithubMetrics = ({ data, dashboardData }) => {
  const [repositoryMetrics, setRepositoryMetrics] = useState([]);
  const [loadingRepositories, setLoadingRepositories] = useState(false);
  const { state } = useAppContext();

  // Add debugging to understand what data is being passed
  console.log("DEBUG: GithubMetrics - data:", data);
  console.log("DEBUG: GithubMetrics - dashboardData:", dashboardData);
  console.log("DEBUG: GithubMetrics - data.repositories:", data?.repositories);
  console.log("DEBUG: GithubMetrics - data.repositories.length:", data?.repositories?.length);
  console.log("DEBUG: GithubMetrics - selectedTeam:", state.selectedTeam);

  // Fetch detailed repository metrics
  useEffect(() => {
    const fetchRepositoryMetrics = async () => {
      if (!data?.repositories || data.repositories.length === 0) {
        console.log("DEBUG: No repositories to fetch metrics for");
        return;
      }

      try {
        setLoadingRepositories(true);
        console.log("DEBUG: Fetching repository metrics...");
        
        // Get the team ID from the team object in the data, or fallback to selected team from context
        let teamId = data.team?.id;
        if (!teamId) {
          // Try to get team ID from the first repository's team_id (if available)
          teamId = data.repositories[0]?.team_id;
        }
        if (!teamId) {
          // Fallback to selected team from context
          teamId = state.selectedTeam?.id;
        }
        
        if (!teamId) {
          console.log("DEBUG: No team ID found in data.team, repositories, or context");
          console.log("DEBUG: data.team:", data.team);
          console.log("DEBUG: data.repositories[0]:", data.repositories[0]);
          console.log("DEBUG: state.selectedTeam:", state.selectedTeam);
          return;
        }

        console.log("DEBUG: Using team ID:", teamId);
        const response = await fetch(`/api/repository-metrics/${teamId}?page=1&per_page=50`);
        const result = await response.json();
        
        if (result.success) {
          console.log("DEBUG: Repository metrics loaded:", result.data);
          setRepositoryMetrics(result.data);
        } else {
          console.error("DEBUG: Failed to load repository metrics:", result.error);
        }
      } catch (error) {
        console.error("DEBUG: Error fetching repository metrics:", error);
      } finally {
        setLoadingRepositories(false);
      }
    };

    fetchRepositoryMetrics();
  }, [data?.repositories, data?.team?.id, state.selectedTeam]);

  // Handle case when no data is available
  if (!data && !dashboardData) {
    console.log('GithubMetrics data loaded:', data);
    return (
      <div style={{ 
        padding: '1rem', 
        backgroundColor: '#23272f', 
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

  const summary = [
    {
      icon: <span role="img" aria-label="loc" style={{ fontSize: 24, marginRight: 4 }}>🧑‍💻</span>,
      title: 'Total Lines of Code',
      value: dashboardData?.total_lines_of_code?.toLocaleString() || '0',
      subtitle: `Across ${dashboardData?.repositories_analyzed || 0} repositories`,
    },
    {
      icon: <span role="img" aria-label="contributors" style={{ fontSize: 24, marginRight: 4 }}>👥</span>,
      title: 'Active Contributors',
      value: dashboardData?.active_contributors?.toLocaleString() || '0',
      subtitle: 'Unique developers',
    },
    {
      icon: <span role="img" aria-label="prs" style={{ fontSize: 24, marginRight: 4 }}>🔀</span>,
      title: 'Pull Requests',
      value: dashboardData?.total_pull_requests?.toLocaleString() || '0',
      subtitle: `${dashboardData?.avg_lines_per_pr || 0} avg lines/PR`,
    },
    {
      icon: <span role="img" aria-label="commits" style={{ fontSize: 24, marginRight: 4 }}>📝</span>,
      title: 'Total Commits',
      value: dashboardData?.total_commits?.toLocaleString() || '0',
      subtitle: 'All repositories',
    },
  ];

  return (
    <>
      {/* Summary Cards */}
      <Grid fullWidth style={{ marginBottom: '1.5rem' }}>
        {summary.map((card, idx) => (
          <Column key={idx} lg={4} md={8} sm={4}>
            <Tile style={{ minHeight: 120, display: 'flex', alignItems: 'center', gap: 16, background: 'linear-gradient(90deg, #4f8cff 0%, #2563eb 100%)', color: '#fff' }}>
              {card.icon}
              <div>
                <div style={{ fontSize: 12, color: '#e0e0e0' }}>{card.title}</div>
                <div style={{ fontSize: 28, fontWeight: 700 }}>{card.value}</div>
                <div style={{ fontSize: 12 }}>{card.subtitle}</div>
              </div>
            </Tile>
        </Column>
        ))}
      </Grid>

      {/* LOC Chart & Active Contributors */}
      <Grid fullWidth style={{ marginBottom: '1.5rem' }}>
        <Column lg={8} md={8} sm={4} style={{ height: '100%' }}>
          <LOCByTechnologyChart data={data?.chartData?.locByTech || {}} minHeight={300} />
        </Column>
        <Column lg={8} md={8} sm={4} style={{ height: '100%' }}>
          <ActiveContributors contributors={dashboardData?.contributor_names || []} minHeight={300} />
        </Column>
      </Grid>

      {/* PR Status & Top Committers */}
      <Grid fullWidth style={{ marginBottom: '1.5rem' }}>
        <Column lg={8} md={8} sm={4} style={{ height: '100%' }}>
          <Tile style={{ minHeight: 180, display: 'flex', flexDirection: 'column', justifyContent: 'space-between', height: '100%', background: '#23272f', color: '#fff' }}>
            <div style={{ display: 'flex', alignItems: 'center', marginBottom: '1rem' }}>
              <Folder size={20} style={{ marginRight: '0.5rem' }} />
              <h6 style={{ margin: 0 }}>Pull Request Status</h6>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-around', alignItems: 'center', marginBottom: '1rem' }}>
              <div style={{ textAlign: 'center' }}>
                <h3 style={{ color: '#24a148', margin: 0 }}>{dashboardData?.approved_prs || 0}</h3>
                <small>Approved/Merged</small>
              </div>
              <div style={{ textAlign: 'center' }}>
                <h3 style={{ color: '#fa4d56', margin: 0 }}>{dashboardData?.rejected_prs || 0}</h3>
                <small>Changes Requested</small>
              </div>
              <div style={{ textAlign: 'center' }}>
                <h3 style={{ color: '#f1c21b', margin: 0 }}>
                  {(dashboardData?.total_pull_requests || 0) - (dashboardData?.approved_prs || 0) - (dashboardData?.rejected_prs || 0)}
                </h3>
                <small>Pending</small>
              </div>
            </div>
          </Tile>
          </Column>
        <Column lg={8} md={8} sm={4} style={{ height: '100%' }}>
          <Tile style={{ minHeight: 180, display: 'flex', flexDirection: 'column', justifyContent: 'space-between', height: '100%', background: '#23272f', color: '#fff' }}>
            <div style={{ display: 'flex', alignItems: 'center', marginBottom: '1rem' }}>
              <User size={20} style={{ marginRight: '0.5rem' }} />
              <h6 style={{ margin: 0 }}>Top Committers</h6>
            </div>
            <div>
              {dashboardData?.top_committers && Object.entries(dashboardData.top_committers).length > 0 ? (
                Object.entries(dashboardData.top_committers).map(([committer, count]) => (
                  <div key={committer} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                    <span>{committer}</span>
                    <Tag type="green">{count} commits</Tag>
                  </div>
                ))
              ) : (
                <span style={{ color: '#8d8d8d' }}>No committers data</span>
              )}
            </div>
          </Tile>
          </Column>
        </Grid>

      {/* Repository Metrics Table */}
      {data?.repositories && data.repositories.length > 0 && (
        <Grid fullWidth>
          <Column lg={16} md={8} sm={4}>
            <RepositoryMetricsTable repositories={repositoryMetrics} />
          </Column>
        </Grid>
      )}
    </>
  );
};

export default GithubMetrics; 