import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppContext } from '../store/AppContext';
import { 
  Grid, 
  Column, 
  Select, 
  SelectItem, 
  Button, 
  Heading, 
  Tile, 
  Tag,
  Accordion,
  AccordionItem,
  Table,
  TableHead,
  TableRow,
  TableHeader,
  TableBody,
  TableCell,
  ProgressBar,
  Checkbox,
  InlineNotification
} from '@carbon/react';
import Card from '../components/common/Card';
import Spinner from '../components/common/Spinner';
import LOCByTechnologyChart from '../features/metrics/github/LOCByTechnologyChart';
import GithubMetrics from '../features/metrics/github/GithubMetrics';
import { 
  User, 
  UserMultiple, 
  ChartBar, 
  Folder, 
  Renew, 
  Code 
} from '@carbon/icons-react';
import ActiveContributors from '../features/metrics/github/ActiveContributors';
import RepositoryMetricsTable from '../features/metrics/github/RepositoryMetricsTable';

const MetricsPage = () => {
  const { state, actions } = useAppContext();
  const [dateRange, setDateRange] = useState(30);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [metricsData, setMetricsData] = useState(null);
  const [selectedView, setSelectedView] = useState('teamSnapshot');
  const [selectedRepositories, setSelectedRepositories] = useState([]);
  const [repositories, setRepositories] = useState([]);
  const [githubMetrics, setGithubMetrics] = useState([]);
  const [jiraMetrics, setJiraMetrics] = useState([]);
  const [sonarMetrics, setSonarMetrics] = useState([]);
  const [dashboardData, setDashboardData] = useState(null);
  const [teamData, setTeamData] = useState(null);
  const navigate = useNavigate();

  // Load metrics data when team is selected
  useEffect(() => {
    if (state.selectedTeam) {
      loadMetricsData();
      loadRepositories();
    }
  }, [state.selectedTeam, dateRange]);

  const loadMetricsData = async () => {
    if (!state.selectedTeam) return;

    try {
      setLoading(true);
      setError(null);
      
      console.log(`Loading metrics for team ${state.selectedTeam.id} with date range ${dateRange} days`);
      
      // Fetch metrics from the new endpoint that uses session-based team selection
      const response = await fetch(`/metrics/data?days=${dateRange}`);
      const data = await response.json();
      
      if (data.success) {
        console.log('Metrics data loaded:', data);
        setMetricsData(data.metrics);
        setDashboardData(data.dashboard_data);
        setTeamData(data.team);
        
        // Separate metrics by source
        const github = data.metrics.filter(m => m.source === 'github');
        const jira = data.metrics.filter(m => m.source === 'jira');
        const sonar = data.metrics.filter(m => m.source === 'sonar');
        
        setGithubMetrics(github);
        setJiraMetrics(jira);
        setSonarMetrics(sonar);
      } else {
        console.error('Failed to load metrics:', data.error);
        setError(data.error);
        actions.addFlashMessage(`Error loading metrics: ${data.error}`, 'error');
      }
    } catch (error) {
      console.error('Error loading metrics:', error);
      setError('Failed to load metrics. Please try again.');
      actions.addFlashMessage('Error loading metrics', 'error');
    } finally {
      setLoading(false);
    }
  };

  const loadRepositories = async () => {
    if (!state.selectedTeam) return;

    try {
      // Fetch repositories from the correct endpoint (without /api prefix)
      const response = await fetch(`/teams/${state.selectedTeam.id}/repositories`);
      const data = await response.json();
      
      if (data.success) {
        setRepositories(data.repositories);
        setSelectedRepositories(data.repositories.filter(repo => repo.selected).map(repo => repo.id));
      } else {
        console.error('Failed to load repositories:', data.error);
        setError('Failed to load repositories');
      }
    } catch (error) {
      console.error('Error loading repositories:', error);
      setError('Failed to load repositories');
    }
  };

  const handleDateRangeChange = (newRange) => {
    setDateRange(newRange);
    actions.setDateRange(newRange);
  };

  const handleRepositoryToggle = (repoId) => {
    setSelectedRepositories(prev => 
      prev.includes(repoId) 
        ? prev.filter(id => id !== repoId)
        : [...prev, repoId]
    );
  };

  const handleRefreshData = async () => {
    if (!state.selectedTeam) return;

    try {
      setLoading(true);
      actions.addFlashMessage('Refreshing data...', 'info');
      
      // Use the same API endpoint as the HTML template
      const formData = new FormData();
      formData.append('days', dateRange);
      
      const response = await fetch(`/refresh-data/${state.selectedTeam.id}`, {
        method: 'POST',
        body: formData
      });
      
      if (response.ok) {
        actions.addFlashMessage('Data refreshed successfully', 'success');
        loadMetricsData(); // Reload data after refresh
      } else {
        throw new Error('PostgreSQL refresh failed');
      }
    } catch (error) {
      console.error('Error refreshing data:', error);
      setError('Failed to refresh data. Please try again.');
      actions.addFlashMessage('Error refreshing data', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleTriggerCollection = async () => {
    if (!state.selectedTeam) return;

    if (window.confirm('This will fetch fresh data from external tools (GitHub, Jira, SonarCube). This may take a few minutes. Continue?')) {
      try {
        setLoading(true);
        actions.addFlashMessage('Triggering data collection...', 'info');
        
        // Use the same API endpoint as the HTML template
        const formData = new FormData();
        formData.append('days', dateRange);
        formData.append('trigger_batch', 'true');
        
        const response = await fetch(`/refresh-data/${state.selectedTeam.id}`, {
          method: 'POST',
          body: formData
        });
        
        if (response.ok) {
          actions.addFlashMessage('Data collection triggered successfully', 'success');
          loadMetricsData(); // Reload data after collection
        } else {
          throw new Error('Collection failed');
        }
      } catch (error) {
        console.error('Error triggering collection:', error);
        actions.addFlashMessage('Failed to trigger data collection', 'error');
      } finally {
        setLoading(false);
      }
    }
  };

  // Helper function to parse JSON values
  const parseMetricValue = (value) => {
    try {
      return typeof value === 'string' ? JSON.parse(value) : value;
    } catch {
      return value;
    }
  };

  // Helper function to get repository metrics
  const getRepositoryMetrics = () => {
    const repoMetrics = {};
    
    githubMetrics.forEach(metric => {
      const value = parseMetricValue(metric.value);
      const repoName = metric.metric_name?.split('_')[0] || 'unknown';
      
      if (!repoMetrics[repoName]) {
        repoMetrics[repoName] = {};
      }
      
      repoMetrics[repoName][metric.metric_type] = { ...metric, parsed_value: value };
    });
    
    return repoMetrics;
  };

  // Add this helper function to build the data object for GithubMetrics
  const getGithubDashboardData = () => {
    if (!dashboardData) {
      return null;
    }
    return {
      team: teamData,
      totalPRs: dashboardData.total_pull_requests,
      activeContributors: dashboardData.active_contributors,
      totalCommits: dashboardData.total_commits,
      chartData: {
        locByTech: {
          labels: [...Object.keys(dashboardData.lines_by_technology || {})],
          values: [...Object.values(dashboardData.lines_by_technology || {})]
        },
        prActivity: dashboardData.pr_activity ? { ...dashboardData.pr_activity } : {}
      },
      repositories: repositories ? [...repositories] : []
    };
  };

  const renderPRStatusAndTopCommitters = () => {
    if (!dashboardData) return null;
    const pending = dashboardData.total_pull_requests - dashboardData.approved_prs - dashboardData.rejected_prs;
    return (
      <Grid fullWidth style={{ marginBottom: '2rem' }}>
        <Column lg={8} md={8} sm={4}>
          <Card title="Pull Request Status">
            <div style={{ display: 'flex', justifyContent: 'space-around', alignItems: 'center' }}>
              <div style={{ textAlign: 'center' }}>
                <h3 style={{ color: '#24a148' }}>{dashboardData.approved_prs}</h3>
                <small>Approved/Merged</small>
              </div>
              <div style={{ textAlign: 'center' }}>
                <h3 style={{ color: '#fa4d56' }}>{dashboardData.rejected_prs}</h3>
                <small>Changes Requested</small>
              </div>
              <div style={{ textAlign: 'center' }}>
                <h3 style={{ color: '#f1c21b' }}>{pending}</h3>
                <small>Pending</small>
              </div>
            </div>
          </Card>
        </Column>
        <Column lg={8} md={8} sm={4}>
          <Card title="Top Committers">
            {dashboardData.top_committers && Object.entries(dashboardData.top_committers).length > 0 ? (
              Object.entries(dashboardData.top_committers).map(([committer, count]) => (
                <div key={committer} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                  <span><strong>{committer}</strong></span>
                  <span className="badge bg-success">{count} commits</span>
                </div>
              ))
            ) : (
              <span>No committers data</span>
            )}
          </Card>
        </Column>
      </Grid>
    );
  };

  const renderLOCByTechnology = () => {
    if (!dashboardData || !dashboardData.lines_by_technology) return null;
    const locData = {
      labels: Object.keys(dashboardData.lines_by_technology),
      values: Object.values(dashboardData.lines_by_technology)
    };
    return (
      <Grid fullWidth style={{ marginBottom: '2rem' }}>
        <Column lg={16} md={8} sm={4}>
          <LOCByTechnologyChart data={locData} />
        </Column>
      </Grid>
    );
  };

  // If no teams exist
  if (state.teams.length === 0) {
    return (
      <Grid fullWidth>
        <Column lg={16} md={8} sm={4}>
          <Tile style={{ 
            padding: '2rem', 
            textAlign: 'center',
            backgroundColor: '#23272f',
            borderRadius: '8px',
            marginTop: '2rem'
          }}>
            <UserMultiple size={48} style={{ color: '#6f6f6f', marginBottom: '1rem' }} />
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
                  backgroundColor: '#23272f',
                  border: '1px solid #525252'
                }}>
                  <UserMultiple size={24} style={{ color: '#0f62fe', marginBottom: '1rem' }} />
                  <Heading style={{ fontSize: '1.25rem', marginBottom: '0.5rem' }}>
                    {team.name}
                  </Heading>
                  <p style={{ color: '#8d8d8d', fontSize: '0.875rem', marginBottom: '1.5rem' }}>
                    Created: {new Date(team.created_at).toLocaleDateString()}
                  </p>
                  <Button 
                    kind="primary" 
                    size="sm"
                    onClick={() => actions.selectTeam(team)}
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

  // Dashboard View Selection
  const renderDashboardViewSelection = () => (
    <Grid fullWidth style={{ marginBottom: '0rem' }}>
      <Column lg={16} md={8} sm={4}>
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexWrap: 'nowrap',
            gap: '1.5rem',
            minHeight: '2.5rem',
            padding: '0.5rem 0',
          }}
        >
          <h3
            style={{
              margin: 0,
              fontSize: '1.1rem',
              fontWeight: 700,
              display: 'flex',
              alignItems: 'center',
              whiteSpace: 'nowrap',
              color: '#ffffff',
              letterSpacing: '-0.01em',
              maxWidth: '350px',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
            }}
          >
            <span style={{ fontSize: '1.2rem' }}>📊</span>
            Metrics Dashboard
          </h3>
          <div style={{ display: 'flex', flexShrink: 0 }}>
            {[
              { id: 'teamSnapshot', label: 'Team', emoji: '👥' },
              { id: 'individualSnapshot', label: 'Individual', emoji: '👤' },
              { id: 'summarySnapshot', label: 'Summary', emoji: '📈' },
              { id: 'releaseSnapshot', label: 'Release', emoji: '📦' },
              { id: 'sprintSnapshot', label: 'Sprint', emoji: '⚡' },
              { id: 'repositoryView', label: 'Repository', emoji: '📁' }
            ].map(view => (
              <Button
                key={view.id}
                kind={selectedView === view.id ? 'primary' : 'ghost'}
                size="sm"
                onClick={() => setSelectedView(view.id)}
                style={{ 
                  minWidth: 'auto', 
                  padding: '0.3rem 0.7rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.2rem',
                  fontSize: '0.95rem',
                  whiteSpace: 'nowrap',
                  fontWeight: 600
                }}
              >
                <span>{view.emoji}</span>
                {view.label}
              </Button>
            ))}
          </div>
        </div>
      </Column>
    </Grid>
  );

  // Repository and Time Period Filters
  const renderFilters = () => (
    <Grid fullWidth style={{ marginBottom: '0rem' }}>
      <Column lg={16} md={8} sm={4}>
        <div
          style={{
            background: '#23272f',
            borderRadius: '12px',
            padding: '1.5rem 1.5rem 1rem 1.5rem',
            marginBottom: '1.5rem',
            boxShadow: '0 2px 8px rgba(0,0,0,0.10)',
            color: '#fff',
            overflow: 'auto',
            minHeight: '80px',
            border: '1.5px solid #393939',
            fontSize: '1rem',
            position: 'relative',
            scrollbarWidth: 'thin',
            scrollbarColor: '#6c757d #23272f',
          }}
          className="custom-scrollbar"
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '2rem', flexWrap: 'wrap' }}>
            {/* Repository Filter */}
            <div style={{ display: 'flex', alignItems: 'center', flexGrow: 1, minWidth: 0, marginRight: '2rem' }}>
              <Heading style={{ fontSize: '1rem', margin: '0 1rem 0 0', display: 'flex', alignItems: 'center', gap: '0.5rem', whiteSpace: 'nowrap', color: '#fff' }}>
                <span role="img" aria-label="folder" style={{ fontSize: '1.1rem' }}>📁</span>
                Selected Repository
              </Heading>
              <div style={{ flexGrow: 1, minWidth: 0 }}>
                {repositories.length > 0 ? (
                  <div style={{ 
                    width: '300px', 
                    height: '60px', 
                    overflowY: 'auto', 
                    backgroundColor: '#0d6efd',
                    padding: '0.5rem',
                    borderRadius: '6px',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'center',
                    color: '#fff',
                    scrollbarWidth: 'thin',
                    scrollbarColor: '#6c757d #0d6efd',
                  }}
                  className="custom-scrollbar"
                  >
                    {repositories.map(repo => (
                      <div key={repo.id} style={{ display: 'flex', alignItems: 'center', marginBottom: '0.5rem' }}>
                        <Checkbox
                          id={`repo-${repo.id}`}
                          checked={selectedRepositories.includes(repo.id)}
                          onChange={() => handleRepositoryToggle(repo.id)}
                          labelText={repo.name}
                        />
                      </div>
                    ))}
                  </div>
                ) : (
                  <div style={{ backgroundColor: '#1a237e', padding: '0.5rem', borderRadius: '6px', display: 'flex', alignItems: 'center', minHeight: '60px', color: '#fff' }}>
                    No repositories available
                  </div>
                )}
              </div>
            </div>

            {/* Time Period Filter */}
            <div style={{ display: 'flex', alignItems: 'center', minWidth: 0 }}>
              <Heading style={{ fontSize: '1rem', margin: '0 1rem 0 0', display: 'flex', alignItems: 'center', gap: '0.5rem', whiteSpace: 'nowrap', color: '#fff' }}>
                <span role="img" aria-label="calendar" style={{ fontSize: '1.1rem' }}>🗓️</span>
                Time Period
              </Heading>
              <div style={{ display: 'flex', alignItems: 'center', minWidth: 0 }}>
                <label style={{ marginRight: '0.5rem', whiteSpace: 'nowrap', color: '#fff' }}>Show last:</label>
                <div style={{ position: 'relative' }}>
                <Select
                  value={dateRange}
                  onChange={e => handleDateRangeChange(Number(e.target.value))}
                    style={{ width: 'auto', background: '#23272f', color: '#fff', border: '1px solid #393939', borderRadius: '6px' }}
                    className="custom-scrollbar no-carbon-label"
                    label=""
                    aria-label="Time Period"
                >
                  <SelectItem value={7} text="7 days" />
                  <SelectItem value={14} text="14 days" />
                  <SelectItem value={30} text="30 days" />
                  <SelectItem value={60} text="60 days" />
                  <SelectItem value={180} text="180 days" />
                  <SelectItem value={360} text="360 days" />
                </Select>
                  {/* Remove Carbon label by targeting .cds--label in CSS */}
                  <style>{`.no-carbon-label .cds--label { display: none !important; }`}</style>
              </div>
            </div>
          </div>
          </div>
        </div>
      </Column>
    </Grid>
  );

  // Metrics Accordion Panel System
  const renderMetricsAccordion = () => (
    <Grid fullWidth style={{ marginBottom: '0rem' }}>
      <Column lg={16} md={8} sm={4}>
        <Accordion>
          {/* GitHub Metrics Panel */}
          <AccordionItem title={
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', maxWidth: '350px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              <Code size={20} />
              <strong>GitHub Metrics</strong>
              <Tag type="blue">Code Quality & Collaboration</Tag>
            </div>
          }>
            <GithubMetrics data={getGithubDashboardData()} dashboardData={dashboardData} />
          </AccordionItem>
          
          {/* Jira Metrics Panel */}
          <AccordionItem title={
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', maxWidth: '350px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              <ChartBar size={20} />
              <strong>Jira Metrics</strong>
              <Tag type="cyan">Project Management & Agile</Tag>
            </div>
          }>
            <div style={{ padding: '1rem' }}>
              {jiraMetrics.length > 0 ? (
                <Grid fullWidth>
                  {/* Story Points per Release */}
                  <Column lg={12} md={8} sm={4}>
                    <Tile style={{ marginBottom: '1rem' }}>
                      <div style={{ display: 'flex', justifyContent: 'between', alignItems: 'center', marginBottom: '1rem' }}>
                        <h6>Story Points per Release</h6>
                        <Select size="sm" style={{ width: 'auto' }}>
                          <SelectItem value="all" text="All Releases" />
                          <SelectItem value="v1.0" text="v1.0" />
                          <SelectItem value="v1.1" text="v1.1" />
                        </Select>
                      </div>
                      <Table>
                        <TableHead>
                          <TableRow>
                            <TableHeader>Developer</TableHeader>
                            <TableHeader>Story Points</TableHeader>
                            <TableHeader>% of Release</TableHeader>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {jiraMetrics
                            .filter(m => m.metric_type === 'story_points_completed')
                            .slice(0, 5)
                            .map((metric, index) => {
                              const data = parseMetricValue(metric.value);
                              return Object.entries(data || {}).map(([dev, devData]) => (
                                <TableRow key={`${dev}-${index}`}>
                                  <TableCell>{dev}</TableCell>
                                  <TableCell>{devData.total_points || 0}</TableCell>
                                  <TableCell>{(devData.total_points || 0) > 0 ? '100%' : '0%'}</TableCell>
                                </TableRow>
                              ));
                            })}
                        </TableBody>
                      </Table>
                    </Tile>
                  </Column>

                  {/* Metrics Summary Cards */}
                  <Column lg={3} md={4} sm={4}>
                    <Tile>
                      <h6>Sprint Completion Rate</h6>
                      {(() => {
                        const metric = jiraMetrics.find(m => m.metric_type === 'sprint_completion_rate');
                        const data = metric ? parseMetricValue(metric.value) : { average_rate: 0 };
                        return (
                          <>
                            <h3>{data.average_rate?.toFixed(1) || 0}%</h3>
                            <small style={{ color: '#6f6f6f' }}>Issues completed vs committed</small>
                          </>
                        );
                      })()}
                    </Tile>
                  </Column>

                  <Column lg={3} md={4} sm={4}>
                    <Tile>
                      <h6>Average Cycle Time</h6>
                      {(() => {
                        const metric = jiraMetrics.find(m => m.metric_type === 'cycle_time');
                        const data = metric ? parseMetricValue(metric.value) : { average_cycle_times: { story: 0 } };
                        return (
                          <>
                            <h3>{data.average_cycle_times?.story?.toFixed(1) || 0} days</h3>
                            <small style={{ color: '#6f6f6f' }}>From creation to Done</small>
                          </>
                        );
                      })()}
                    </Tile>
                  </Column>

                  <Column lg={3} md={4} sm={4}>
                    <Tile>
                      <h6>Sprint Velocity</h6>
                      {(() => {
                        const metric = jiraMetrics.find(m => m.metric_type === 'velocity');
                        const data = metric ? parseMetricValue(metric.value) : { average_velocity: 0 };
                        return (
                          <>
                            <h3>{data.average_velocity?.toFixed(1) || 0} pts</h3>
                            <small style={{ color: '#6f6f6f' }}>Story points per sprint</small>
                          </>
                        );
                      })()}
                    </Tile>
                  </Column>

                  <Column lg={3} md={4} sm={4}>
                    <Tile>
                      <h6>Bug Classification</h6>
                      {(() => {
                        const metric = jiraMetrics.find(m => m.metric_type === 'bug_classification');
                        const data = metric ? parseMetricValue(metric.value) : { internal_bugs: 0, user_reported_bugs: 0, total_bugs: 0 };
                        return (
                          <>
                            <div>Internal Bugs: <strong>{data.internal_bugs || 0}</strong></div>
                            <div>User Reported: <strong>{data.user_reported_bugs || 0}</strong></div>
                            <div>Total Bugs: <strong>{data.total_bugs || 0}</strong></div>
                          </>
                        );
                      })()}
                    </Tile>
                  </Column>

                  {/* Issues by Type Table */}
                  <Column lg={12} md={8} sm={4}>
                    <Tile>
                      <h6>Issues by Type</h6>
                      {(() => {
                        const metric = jiraMetrics.find(m => m.metric_type === 'issues_by_type');
                        const data = metric ? parseMetricValue(metric.value) : { by_type: {} };
                        const issueTypes = data.by_type || {};
                        
                        return (
                          <Table>
                            <TableHead>
                              <TableRow>
                                <TableHeader>Type</TableHeader>
                                <TableHeader style={{ textAlign: 'center' }}>Completed</TableHeader>
                                <TableHeader style={{ textAlign: 'center' }}>To Do</TableHeader>
                                <TableHeader style={{ textAlign: 'center' }}>In Progress</TableHeader>
                                <TableHeader style={{ textAlign: 'center' }}>Total</TableHeader>
                              </TableRow>
                            </TableHead>
                            <TableBody>
                              {Object.entries(issueTypes).map(([type, counts]) => (
                                <TableRow key={type}>
                                  <TableCell>{type}</TableCell>
                                  <TableCell style={{ textAlign: 'center' }}>{counts.completed || 0}</TableCell>
                                  <TableCell style={{ textAlign: 'center' }}>{counts.open || 0}</TableCell>
                                  <TableCell style={{ textAlign: 'center' }}>{counts.in_progress || 0}</TableCell>
                                  <TableCell style={{ textAlign: 'center' }}><strong>{counts.total || 0}</strong></TableCell>
                                </TableRow>
                              ))}
                            </TableBody>
                          </Table>
                        );
                      })()}
                    </Tile>
                  </Column>
                </Grid>
              ) : (
                <div style={{ textAlign: 'center', padding: '2rem' }}>
                  <Folder size={48} style={{ color: '#6f6f6f', marginBottom: '1rem' }} />
                  <h6>No Jira metrics available</h6>
                  <p style={{ color: '#6f6f6f' }}>
                    Configure Jira settings to collect issue and project metrics.
                  </p>
                  <Button kind="primary" onClick={() => navigate('/teams')}>
                    ⚙️ Configure Jira
                  </Button>
                </div>
              )}
            </div>
          </AccordionItem>
          
          {/* SonarQube Metrics Panel */}
          <AccordionItem title={
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', maxWidth: '350px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              <Renew size={20} />
              <strong>SonarQube Metrics</strong>
              <Tag type="green">Code Quality & Security</Tag>
            </div>
          }>
            <div style={{ padding: '1rem' }}>
              {sonarMetrics.length > 0 ? (
                <Grid fullWidth>
                  {/* Quality Overview Cards */}
                  <Column lg={3} md={4} sm={4}>
                    <Tile style={{ textAlign: 'center', marginBottom: '1rem', border: '1px solid #e0e0e0' }}>
                      <div style={{ fontSize: '2rem', color: '#0f62fe', marginBottom: '0.5rem' }}>
                        <Code size={32} />
                      </div>
                      <Heading style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>
                        Total Lines of Code
                      </Heading>
                      <Tag type="blue" style={{ fontSize: '1.25rem', marginBottom: '0.5rem' }}>529</Tag>
                      <small>Across 12 repositories</small>
                    </Tile>
                  </Column>

                  <Column lg={3} md={4} sm={4}>
                    <Tile>
                      <div style={{ backgroundColor: '#28a745', color: 'white', padding: '1rem', margin: '-1rem -1rem 1rem -1rem' }}>
                        <h5 style={{ margin: 0 }}>Code Smells</h5>
                        <small>Maintainability issues</small>
                      </div>
                      <div style={{ textAlign: 'center' }}>
                        {(() => {
                          const metric = sonarMetrics.find(m => m.metric_type === 'summary' && m.metric_name?.includes('code_smells'));
                          const data = metric ? parseMetricValue(metric.value) : { value: 0 };
                          const value = data.value || 0;
                          return (
                            <>
                              <div style={{ fontSize: '2rem', fontWeight: 'bold', color: '#28a745' }}>{value}</div>
                              <div style={{ color: '#6f6f6f' }}>Total Issues</div>
                              <Tag type={value <= 50 ? 'green' : value <= 100 ? 'yellow' : 'red'} style={{ marginTop: '0.5rem' }}>
                                {value <= 50 ? 'Good' : value <= 100 ? 'Moderate' : 'High'}
                              </Tag>
                            </>
                          );
                        })()}
                      </div>
                    </Tile>
                  </Column>

                  <Column lg={3} md={4} sm={4}>
                    <Tile>
                      <div style={{ backgroundColor: '#17a2b8', color: 'white', padding: '1rem', margin: '-1rem -1rem 1rem -1rem' }}>
                        <h5 style={{ margin: 0 }}>Code Coverage</h5>
                        <small>Test coverage percentage</small>
                      </div>
                      <div style={{ textAlign: 'center' }}>
                        {(() => {
                          const metric = sonarMetrics.find(m => m.metric_type === 'summary' && m.metric_name?.includes('coverage'));
                          const data = metric ? parseMetricValue(metric.value) : { value: 0 };
                          const value = data.value || 0;
                          return (
                            <>
                              <div style={{ fontSize: '2rem', fontWeight: 'bold', color: '#17a2b8' }}>{value.toFixed(1)}%</div>
                              <div style={{ color: '#6f6f6f' }}>Coverage</div>
                              <ProgressBar value={value} style={{ marginTop: '0.5rem' }} />
                            </>
                          );
                        })()}
                      </div>
                    </Tile>
                  </Column>

                  <Column lg={3} md={4} sm={4}>
                    <Tile>
                      <div style={{ backgroundColor: '#dc3545', color: 'white', padding: '1rem', margin: '-1rem -1rem 1rem -1rem' }}>
                        <h5 style={{ margin: 0 }}>Vulnerabilities</h5>
                        <small>Security issues</small>
                      </div>
                      <div style={{ textAlign: 'center' }}>
                        {(() => {
                          const metric = sonarMetrics.find(m => m.metric_type === 'summary' && m.metric_name?.includes('vulnerabilities'));
                          const data = metric ? parseMetricValue(metric.value) : { value: 0 };
                          const value = data.value || 0;
                          return (
                            <>
                              <div style={{ fontSize: '2rem', fontWeight: 'bold', color: '#dc3545' }}>{value}</div>
                              <div style={{ color: '#6f6f6f' }}>Issues</div>
                              <Tag type={value === 0 ? 'green' : value <= 5 ? 'yellow' : 'red'} style={{ marginTop: '0.5rem' }}>
                                {value === 0 ? 'Secure' : value <= 5 ? 'Minor' : 'Critical'}
                              </Tag>
                            </>
                          );
                        })()}
                      </div>
                    </Tile>
                  </Column>

                  <Column lg={3} md={4} sm={4}>
                    <Tile>
                      <div style={{ backgroundColor: '#ffc107', color: 'black', padding: '1rem', margin: '-1rem -1rem 1rem -1rem' }}>
                        <h5 style={{ margin: 0 }}>Technical Debt</h5>
                        <small>Time to fix issues</small>
                      </div>
                      <div style={{ textAlign: 'center' }}>
                        {(() => {
                          const metric = sonarMetrics.find(m => m.metric_type === 'summary' && m.metric_name?.includes('technical_debt'));
                          const data = metric ? parseMetricValue(metric.value) : { value: 0 };
                          const value = data.value || 0;
                          return (
                            <>
                              <div style={{ fontSize: '2rem', fontWeight: 'bold', color: '#ffc107' }}>{value}</div>
                              <div style={{ color: '#6f6f6f' }}>Hours</div>
                              <Tag type={value <= 40 ? 'green' : value <= 120 ? 'yellow' : 'red'} style={{ marginTop: '0.5rem' }}>
                                {value <= 40 ? 'Low' : value <= 120 ? 'Moderate' : 'High'}
                              </Tag>
                            </>
                          );
                        })()}
                      </div>
                    </Tile>
                  </Column>

                  {/* Project Breakdown Table */}
                  <Column lg={12} md={8} sm={4}>
                    <Tile>
                      <h6>Project Quality Breakdown</h6>
                      {(() => {
                        const metric = sonarMetrics.find(m => m.metric_type === 'detailed' && m.metric_name?.includes('projects_breakdown'));
                        const projects = metric ? parseMetricValue(metric.value) : [];
                        
                        if (projects.length > 0) {
                          return (
                            <Table>
                              <TableHead>
                                <TableRow>
                                  <TableHeader>Project</TableHeader>
                                  <TableHeader>Code Smells</TableHeader>
                                  <TableHeader>Coverage</TableHeader>
                                  <TableHeader>Vulnerabilities</TableHeader>
                                  <TableHeader>Technical Debt</TableHeader>
                                  <TableHeader>Security Rating</TableHeader>
                                  <TableHeader>Duplicated Lines</TableHeader>
                                </TableRow>
                              </TableHead>
                              <TableBody>
                                {projects.map((project, index) => (
                                  <TableRow key={index}>
                                    <TableCell>
                                      <Tag type="green">{project.name}</Tag>
                                    </TableCell>
                                    <TableCell>
                                      <div style={{ display: 'flex', alignItems: 'center' }}>
                                        <Tag type="gray" style={{ marginRight: '0.5rem' }}>{project.code_smells || 0}</Tag>
                                        {project.code_smells <= 10 ? 'Good' : project.code_smells <= 50 ? 'Moderate' : 'High'}
                                      </div>
                                    </TableCell>
                                    <TableCell>
                                      <div style={{ display: 'flex', alignItems: 'center' }}>
                                        <ProgressBar value={project.coverage || 0} style={{ width: '100px', marginRight: '0.5rem' }} />
                                        <Tag type="cyan">{project.coverage?.toFixed(1) || 0}%</Tag>
                                      </div>
                                    </TableCell>
                                    <TableCell>
                                      <div style={{ display: 'flex', alignItems: 'center' }}>
                                        <Tag type={project.vulnerabilities === 0 ? 'green' : 'red'} style={{ marginRight: '0.5rem' }}>
                                          {project.vulnerabilities || 0}
                                        </Tag>
                                        {project.vulnerabilities === 0 ? 'Secure' : 'Critical'}
                                      </div>
                                    </TableCell>
                                    <TableCell>
                                      <Tag type="yellow">{project.technical_debt || 0}h</Tag>
                                    </TableCell>
                                    <TableCell>
                                      <Tag type={['A', 'B'].includes(project.security_rating) ? 'green' : project.security_rating === 'C' ? 'yellow' : 'red'}>
                                        {project.security_rating || 'E'}
                                      </Tag>
                                    </TableCell>
                                    <TableCell>
                                      <Tag type="gray">{project.duplicated_lines || 0}</Tag>
                                    </TableCell>
                                  </TableRow>
                                ))}
                              </TableBody>
                            </Table>
                          );
                        } else {
                          return (
                            <div style={{ textAlign: 'center', padding: '2rem' }}>
                              <Folder size={48} style={{ color: '#6f6f6f', marginBottom: '1rem' }} />
                              <h6>No project breakdown available</h6>
                              <p style={{ color: '#6f6f6f' }}>SonarQube project analysis data will appear here.</p>
                            </div>
                          );
                        }
                      })()}
                    </Tile>
                  </Column>
                </Grid>
              ) : (
                <div style={{ textAlign: 'center', padding: '2rem' }}>
                  <Renew size={48} style={{ color: '#6f6f6f', marginBottom: '1rem' }} />
                  <h6>No SonarQube metrics available</h6>
                  <p style={{ color: '#6f6f6f' }}>
                    Configure SonarQube settings to collect code quality and security metrics.
                  </p>
                  <Button kind="primary" onClick={() => navigate('/teams')}>
                    Configure SonarQube
                  </Button>
                </div>
              )}
            </div>
          </AccordionItem>
        </Accordion>
      </Column>
    </Grid>
  );

  // Data Management Section (moved to end)
  const renderDataManagement = () => (
    <Grid fullWidth>
      <Column lg={16} md={8} sm={4}>
        <Tile>
          <Heading style={{ fontSize: '1rem', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Renew size={20} />
            Data Management
          </Heading>
          <Grid fullWidth>
            <Column lg={8} md={8} sm={4}>
              <Button 
                kind="primary" 
                onClick={handleRefreshData}
                disabled={loading}
                style={{ width: '100%', marginBottom: '0.5rem' }}
              >
                <Renew size={16} style={{ marginRight: '0.5rem' }} />
                Refresh Dashboard
              </Button>
              <small style={{ color: '#6f6f6f' }}>
                Refreshes data from PostgreSQL with current filters applied
              </small>
            </Column>
            <Column lg={8} md={8} sm={4}>
              <Button 
                kind="secondary" 
                onClick={handleTriggerCollection}
                disabled={loading}
                style={{ width: '100%', marginBottom: '0.5rem' }}
              >
                <ChartBar size={16} style={{ marginRight: '0.5rem' }} />
                Trigger Collection
              </Button>
              <small style={{ color: '#6f6f6f' }}>
                Fetch fresh data from external tools
              </small>
            </Column>
          </Grid>
          <div style={{ textAlign: 'center', marginTop: '1rem' }}>
            <small style={{ color: '#6f6f6f' }}>
              Data Flow: External Tools → Batch Job → PostgreSQL → Dashboard
            </small>
          </div>
        </Tile>
      </Column>
    </Grid>
  );

  
  console.log("DEBUG: dashboardData in MetricsPage.jsx", dashboardData);
  console.log("DEBUG: Rendering MetricsPage");

  return (
    <div style={{ background: '#23272f', minHeight: '100vh', padding: 0, overflowX: 'hidden' }}>
      <Grid fullWidth style={{ width: '100%', margin: 0, padding: 0, minWidth: 0 }}>
        <Column lg={16} md={8} sm={4} style={{ padding: 0, margin: 0, minWidth: 0 }}>
          {renderDashboardViewSelection()}
          {renderFilters()}
          {renderMetricsAccordion()}
          {renderDataManagement()}
      </Column>
    </Grid>
    </div>
  );
};

export default MetricsPage; 