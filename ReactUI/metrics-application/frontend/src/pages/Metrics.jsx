import React, { useEffect, useState } from 'react';
import { Grid, Column, Tile, Button, ButtonSet, Dropdown, Tag, Loading, Modal, NumberInput, MultiSelect, DataTable, Table, TableHead, TableRow, TableHeader, TableBody, TableCell } from '@carbon/react';
import { Pie, Line, Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend
} from 'chart.js';
ChartJS.register(ArcElement, Tooltip, Legend);
// import Chart.js or your chart library here when needed
// import { Chart } from 'chart.js';

// Helper to group GitHub metrics by repository
function groupGithubMetricsByRepo(githubMetrics) {
  const grouped = {};
  githubMetrics.forEach(metric => {
    const repo = metric.metadata?.repository || 'Unknown';
    if (!grouped[repo]) grouped[repo] = {};
    grouped[repo][metric.metric_type] = metric;
  });
  return grouped;
}

// Helper to format numbers with commas
function formatNumber(n) {
  if (typeof n !== 'number') return n;
  return n.toLocaleString();
}

// Helper to aggregate lines of code by language across all repos
function aggregateLOCByLanguage(githubMetrics) {
  const grouped = groupGithubMetricsByRepo(githubMetrics);
  const langTotals = {};
  Object.values(grouped).forEach(metrics => {
    if (metrics.languages && metrics.languages.value) {
      Object.entries(metrics.languages.value).forEach(([lang, lines]) => {
        langTotals[lang] = (langTotals[lang] || 0) + (typeof lines === 'number' ? lines : parseInt(lines, 10) || 0);
      });
    }
  });
  return langTotals;
}

function RepoCommitsByAuthorChart({ repoName, commits }) {
  if (!commits || !commits.developer_commits || Object.keys(commits.developer_commits).length === 0) {
    return <div className="text-center text-muted">No commit data available for chart.</div>;
  }
  const labels = Object.keys(commits.developer_commits);
  const data = Object.values(commits.developer_commits);
  const colors = [
    '#007bff', '#28a745', '#ffc107', '#dc3545', '#6f42c1', '#fd7e14', '#20c997', '#6c757d',
    '#17a2b8', '#6610f2', '#e83e8c', '#343a40', '#f8f9fa', '#adb5bd'
  ];
  return (
    <div style={{ maxWidth: 400, margin: '0 auto' }}>
      <Pie // Use Bar chart for commits by author
        data={{
          labels,
          datasets: [{
            data,
            backgroundColor: colors.slice(0, labels.length),
            borderColor: '#fff',
            borderWidth: 2
          }]
        }}
        options={{
          indexAxis: 'y',
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label: function(context) {
                  const label = context.label || '';
                  const value = context.parsed || 0;
                  return `${label}: ${formatNumber(value)} commits`;
                }
              }
            }
          },
          scales: {
            x: { beginAtZero: true }
          }
        }}
        type="bar"
      />
    </div>
  );
}

function RepoPRsByStateChart({ repoName, pullRequests }) {
  if (!pullRequests || !pullRequests.pr_details || pullRequests.pr_details.length === 0) {
    return <div className="text-center text-muted">No PR data available for chart.</div>;
  }
  // Count PRs by state
  const stateCounts = {};
  pullRequests.pr_details.forEach(pr => {
    const state = pr.state || 'unknown';
    stateCounts[state] = (stateCounts[state] || 0) + 1;
  });
  const labels = Object.keys(stateCounts);
  const data = Object.values(stateCounts);
  const colors = [
    '#28a745', '#dc3545', '#ffc107', '#007bff', '#6f42c1', '#fd7e14', '#20c997', '#6c757d'
  ];
  return (
    <div style={{ maxWidth: 400, margin: '0 auto' }}>
      <Pie
        data={{
          labels,
          datasets: [{
            data,
            backgroundColor: colors.slice(0, labels.length),
            borderColor: '#fff',
            borderWidth: 2
          }]
        }}
        options={{
          plugins: {
            legend: { position: 'bottom' },
            tooltip: {
              callbacks: {
                label: function(context) {
                  const label = context.label || '';
                  const value = context.parsed || 0;
                  return `${label}: ${formatNumber(value)} PRs`;
                }
              }
            }
          }
        }}
      />
    </div>
  );
}

function RepoLOCChart({ repoName, languages }) {
  const labels = Object.keys(languages || {});
  const data = Object.values(languages || {});
  const colors = [
    '#007bff', '#28a745', '#ffc107', '#dc3545', '#6f42c1', '#fd7e14', '#20c997', '#6c757d',
    '#17a2b8', '#6610f2', '#e83e8c', '#343a40', '#f8f9fa', '#adb5bd'
  ];
  if (labels.length === 0) {
    return <div className="text-center text-muted">No language data available for chart.</div>;
  }
  return (
    <div style={{ maxWidth: 400, margin: '0 auto' }}>
      <Pie
        data={{
          labels,
          datasets: [{
            data,
            backgroundColor: colors.slice(0, labels.length),
            borderColor: '#fff',
            borderWidth: 2
          }]
        }}
        options={{
          plugins: {
            legend: { position: 'bottom' },
            tooltip: {
              callbacks: {
                label: function(context) {
                  const label = context.label || '';
                  const value = context.parsed || 0;
                  return `${label}: ${formatNumber(value)} lines`;
                }
              }
            }
          }
        }}
      />
    </div>
  );
}

function RepoCommitsOverTimeChart({ repoName, commits }) {
  if (!commits || !commits.commit_details || commits.commit_details.length === 0) {
    return <div className="text-center text-muted">No commit data available for chart.</div>;
  }
  // Group commits by date
  const dateCounts = {};
  commits.commit_details.forEach(commit => {
    const date = commit.date ? commit.date.slice(0, 10) : 'unknown';
    dateCounts[date] = (dateCounts[date] || 0) + 1;
  });
  const labels = Object.keys(dateCounts).sort();
  const data = labels.map(date => dateCounts[date]);
  return (
    <div style={{ maxWidth: 500, margin: '0 auto' }}>
      <Line
        data={{
          labels,
          datasets: [{
            label: 'Commits',
            data,
            fill: false,
            borderColor: '#007bff',
            backgroundColor: 'rgba(0,123,255,0.2)',
            tension: 0.3
          }]
        }}
        options={{
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label: function(context) {
                  return `${context.parsed.y} commits`;
                }
              }
            }
          },
          scales: {
            x: { title: { display: true, text: 'Date' } },
            y: { beginAtZero: true, title: { display: true, text: 'Commits' } }
          }
        }}
      />
    </div>
  );
}

function RepoAddDelOverTimeChart({ repoName, commits }) {
  if (!commits || !commits.commit_details || commits.commit_details.length === 0) {
    return <div className="text-center text-muted">No commit data available for chart.</div>;
  }
  // Group additions/deletions by date
  const dateAdd = {}, dateDel = {};
  commits.commit_details.forEach(commit => {
    const date = commit.date ? commit.date.slice(0, 10) : 'unknown';
    dateAdd[date] = (dateAdd[date] || 0) + (commit.additions || 0);
    dateDel[date] = (dateDel[date] || 0) + (commit.deletions || 0);
  });
  const labels = Array.from(new Set([...Object.keys(dateAdd), ...Object.keys(dateDel)])).sort();
  const additions = labels.map(date => dateAdd[date] || 0);
  const deletions = labels.map(date => dateDel[date] || 0);
  return (
    <div style={{ maxWidth: 500, margin: '0 auto' }}>
      <Bar
        data={{
          labels,
          datasets: [
            {
              label: 'Additions',
              data: additions,
              backgroundColor: 'rgba(40,167,69,0.7)',
              stack: 'code',
            },
            {
              label: 'Deletions',
              data: deletions,
              backgroundColor: 'rgba(220,53,69,0.7)',
              stack: 'code',
            }
          ]
        }}
        options={{
          plugins: {
            legend: { position: 'bottom' },
            tooltip: {
              callbacks: {
                label: function(context) {
                  return `${context.dataset.label}: ${formatNumber(context.parsed.y)}`;
                }
              }
            }
          },
          responsive: true,
          scales: {
            x: { stacked: true, title: { display: true, text: 'Date' } },
            y: { stacked: true, beginAtZero: true, title: { display: true, text: 'Lines' } }
          }
        }}
      />
    </div>
  );
}

// GitHub Metrics Table Component
function GitHubMetricsTable({ githubMetrics }) {
  const grouped = groupGithubMetricsByRepo(githubMetrics);
  const repoNames = Object.keys(grouped);
  const [modalOpen, setModalOpen] = useState(false);
  const [modalRepo, setModalRepo] = useState(null);
  const [modalLanguages, setModalLanguages] = useState({});
  const [modalCommits, setModalCommits] = useState(null);
  const [modalPRs, setModalPRs] = useState(null);
  const [modalChartType, setModalChartType] = useState('loc'); // 'loc', 'commits', 'prs', 'commitsOverTime', 'addDelOverTime'

  if (repoNames.length === 0) {
    return (
      <div className="text-center py-4">
        <i className="bi bi-folder-x display-1 text-muted"></i>
        <h6 className="mt-2">No repository metrics available</h6>
        <p className="text-muted">Configure GitHub settings and scan repositories to collect metrics.</p>
        <a href="/teams" className="btn btn-outline-primary">
          <i className="bi bi-gear"></i> Configure GitHub
        </a>
      </div>
    );
  }

  const handleShowChart = (repoName, languages, commits, prs) => {
    setModalRepo(repoName);
    setModalLanguages(languages || {});
    setModalCommits(commits || null);
    setModalPRs(prs || null);
    setModalChartType('loc');
    setModalOpen(true);
  };

  // Chart type options for modal
  const chartTypeOptions = [
    { id: 'loc', label: 'Lines of Code by Language' },
    { id: 'commits', label: 'Commits by Author' },
    { id: 'prs', label: 'PRs by State' },
    { id: 'commitsOverTime', label: 'Commits Over Time' },
    { id: 'addDelOverTime', label: 'Additions/Deletions Over Time' }
  ];

  return (
    <>
      <div className="table-responsive" style={{ maxHeight: 500, overflowY: 'auto' }}>
        <table className="table table-hover github-content-table table-fixed">
          <thead>
            <tr>
              <th>Repository</th>
              <th>Lines of Code by Language</th>
              <th>Active Contributors</th>
              <th>Commits & Committers</th>
              <th>Pull Requests</th>
              <th>Last Updated</th>
              <th>Chart</th>
            </tr>
          </thead>
          <tbody>
            {repoNames.map(repoName => {
              const metrics = grouped[repoName];
              // Lines of Code by Language
              let locContent = <span className="text-muted">No data</span>;
              if (metrics.languages && metrics.languages.value && Object.keys(metrics.languages.value).length > 0) {
                locContent = Object.entries(metrics.languages.value).map(([lang, lines]) => (
                  <div key={lang} className="mb-1">
                    <strong>{lang}:</strong> <span className="badge bg-info">{formatNumber(lines)} lines</span>
                  </div>
                ));
              }
              // Contributors
              let contribContent = <span className="text-muted">No data</span>;
              if (metrics.contributors && metrics.contributors.value) {
                const contribData = metrics.contributors.value;
                contribContent = (
                  <>
                    <div><strong>{contribData.total_contributors} contributors</strong></div>
                    <div className="mt-2" style={{ maxHeight: 120, overflowY: 'auto' }}>
                      <div className="d-flex flex-wrap gap-1">
                        {contribData.contributors.map(contributor => (
                          <span key={contributor} className="badge bg-secondary contributor-badge" style={{ fontSize: '0.7rem' }}>
                            {contributor.split('@')[0]}
                          </span>
                        ))}
                      </div>
                    </div>
                  </>
                );
              }
              // Commits & Committers
              let commitsContent = <span className="text-muted">No data</span>;
              if (metrics.commits && metrics.commits.value) {
                const commitData = metrics.commits.value;
                commitsContent = (
                  <>
                    <div><strong>{formatNumber(commitData.total_commits)} commits</strong></div>
                    {commitData.developer_commits && (
                      <div className="mt-1">
                        {Object.entries(commitData.developer_commits).map(([dev, count]) => (
                          <small key={dev} className="d-block"><strong>{dev}:</strong> {formatNumber(count)} commits</small>
                        ))}
                      </div>
                    )}
                  </>
                );
              }
              // Pull Requests
              let prContent = <span className="text-muted">No data</span>;
              if (metrics.pull_requests && metrics.pull_requests.value) {
                const prData = metrics.pull_requests.value;
                prContent = (
                  <>
                    <div><strong>{formatNumber(prData.total_prs)} PRs</strong></div>
                    <div>
                      <span className="text-success">{formatNumber(prData.approved_prs || 0)} approved</span> |
                      <span className="text-danger">{formatNumber(prData.rejected_prs || 0)} rejected</span>
                    </div>
                    {prData.pr_details && prData.pr_details.length > 0 && (
                      <div className="mt-1">
                        {prData.pr_details.slice(0, 2).map(pr => (
                          <small key={pr.number} className="d-block"><strong>{pr.title?.slice(0, 30) || 'PR'}:</strong> {pr.state}</small>
                        ))}
                      </div>
                    )}
                  </>
                );
              }
              // Last Updated (for now, just show 'Recent')
              let lastUpdated = <span className="text-muted">Recent</span>;
              // Chart button
              let chartButton = (metrics.languages && metrics.languages.value && Object.keys(metrics.languages.value).length > 0) ? (
                <Button
                  kind="ghost"
                  size="sm"
                  onClick={() => handleShowChart(
                    repoName,
                    metrics.languages.value,
                    metrics.commits ? metrics.commits.value : null,
                    metrics.pull_requests ? metrics.pull_requests.value : null
                  )}
                >
                  <i className="bi bi-pie-chart-fill"></i> Chart
                </Button>
              ) : <span className="text-muted">-</span>;
              return (
                <tr key={repoName}>
                  <td><span className="badge bg-primary fs-6">{repoName}</span></td>
                  <td>{locContent}</td>
                  <td>{contribContent}</td>
                  <td>{commitsContent}</td>
                  <td>{prContent}</td>
                  <td>{lastUpdated}</td>
                  <td>{chartButton}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <Modal
        open={modalOpen}
        modalHeading={`Metrics Chart: ${modalRepo}`}
        primaryButtonText="Close"
        onRequestClose={() => setModalOpen(false)}
        onRequestSubmit={() => setModalOpen(false)}
        size="sm"
      >
        <div className="mb-3">
          <Dropdown
            id="chart-type-dropdown"
            label="Chart Type"
            titleText="Chart Type"
            items={chartTypeOptions}
            itemToString={item => item.label}
            selectedItem={chartTypeOptions.find(opt => opt.id === modalChartType)}
            onChange={({ selectedItem }) => setModalChartType(selectedItem.id)}
          />
        </div>
        {modalChartType === 'loc' && <RepoLOCChart repoName={modalRepo} languages={modalLanguages} />}
        {modalChartType === 'commits' && <RepoCommitsByAuthorChart repoName={modalRepo} commits={modalCommits} />}
        {modalChartType === 'prs' && <RepoPRsByStateChart repoName={modalRepo} pullRequests={modalPRs} />}
        {modalChartType === 'commitsOverTime' && <RepoCommitsOverTimeChart repoName={modalRepo} commits={modalCommits} />}
        {modalChartType === 'addDelOverTime' && <RepoAddDelOverTimeChart repoName={modalRepo} commits={modalCommits} />}
      </Modal>
    </>
  );
}

function GitHubMetricsPanel({ githubMetrics }) {
  const [view, setView] = useState('table'); // 'table' or 'chart'
  return (
    <>
      <div className="d-flex justify-content-end mb-3">
        <ButtonSet>
          <Button
            kind={view === 'table' ? 'primary' : 'secondary'}
            size="sm"
            onClick={() => setView('table')}
          >
            Table View
          </Button>
          <Button
            kind={view === 'chart' ? 'primary' : 'secondary'}
            size="sm"
            onClick={() => setView('chart')}
          >
            Chart View
          </Button>
        </ButtonSet>
      </div>
      {view === 'table' ? (
        <GitHubMetricsTable githubMetrics={githubMetrics} />
      ) : (
        <GitHubLOCChart githubMetrics={githubMetrics} />
      )}
    </>
  );
}

// Helper: Aggregate open PRs, open issues, active contributors
function aggregateDashboardStats(metrics) {
  let openPRs = 0, openIssues = 0, contributors = new Set();
  metrics.forEach(m => {
    if (m.metric_type === 'pull_requests' && m.value && m.value.pr_details) {
      openPRs += m.value.pr_details.filter(pr => pr.state === 'open').length;
    }
    if (m.metric_type === 'issues' && m.value && m.value.issue_details) {
      openIssues += m.value.issue_details.filter(issue => issue.state === 'open').length;
    }
    if (m.metric_type === 'commits' && m.value && m.value.developer_commits) {
      Object.keys(m.value.developer_commits).forEach(dev => contributors.add(dev));
    }
  });
  return { openPRs, openIssues, activeContributors: contributors.size };
}

// Helper: Aggregate time series for trends
function aggregateTimeSeries(metrics, type) {
  const dateCounts = {};
  metrics.filter(m => m.metric_type === type).forEach(m => {
    if (m.value && m.value.commit_details) {
      m.value.commit_details.forEach(commit => {
        const date = commit.date ? commit.date.slice(0, 10) : 'unknown';
        dateCounts[date] = (dateCounts[date] || 0) + 1;
      });
    }
    if (m.value && m.value.pr_details) {
      m.value.pr_details.forEach(pr => {
        const date = pr.created_at ? pr.created_at.slice(0, 10) : 'unknown';
        dateCounts[date] = (dateCounts[date] || 0) + 1;
      });
    }
    if (m.value && m.value.issue_details) {
      m.value.issue_details.forEach(issue => {
        const date = issue.created_at ? issue.created_at.slice(0, 10) : 'unknown';
        dateCounts[date] = (dateCounts[date] || 0) + 1;
      });
    }
  });
  const labels = Object.keys(dateCounts).sort();
  const data = labels.map(date => dateCounts[date]);
  return { labels, data };
}

// Helper: Leaderboard data
function getRepoLeaderboard(metrics) {
  const repoStats = {};
  metrics.forEach(m => {
    const repo = m.metadata?.repository || 'Unknown';
    if (!repoStats[repo]) repoStats[repo] = { commits: 0, prs: 0 };
    if (m.metric_type === 'commits' && m.value) repoStats[repo].commits += m.value.total_commits || 0;
    if (m.metric_type === 'pull_requests' && m.value) repoStats[repo].prs += m.value.total_prs || 0;
  });
  return Object.entries(repoStats).map(([repo, stats]) => ({ repo, ...stats }));
}

// Helper: Top contributors
function getTopContributors(metrics) {
  const devCounts = {};
  metrics.filter(m => m.metric_type === 'commits').forEach(m => {
    if (m.value && m.value.developer_commits) {
      Object.entries(m.value.developer_commits).forEach(([dev, count]) => {
        devCounts[dev] = (devCounts[dev] || 0) + count;
      });
    }
  });
  return Object.entries(devCounts).map(([dev, count]) => ({ dev, count })).sort((a, b) => b.count - a.count);
}

// Helper: Recent activity
function getRecentActivity(metrics) {
  const activity = [];
  metrics.forEach(m => {
    if (m.metric_type === 'commits' && m.value && m.value.commit_details) {
      m.value.commit_details.forEach(commit => {
        activity.push({ type: 'commit', ...commit });
      });
    }
    if (m.metric_type === 'pull_requests' && m.value && m.value.pr_details) {
      m.value.pr_details.forEach(pr => {
        activity.push({ type: 'pr', ...pr });
      });
    }
    if (m.metric_type === 'issues' && m.value && m.value.issue_details) {
      m.value.issue_details.forEach(issue => {
        activity.push({ type: 'issue', ...issue });
      });
    }
  });
  // Sort by date descending
  return activity.sort((a, b) => (b.created_at || b.date || '').localeCompare(a.created_at || a.date || ''));
}

const MetricsDashboard = () => {
  // --- State ---
  const [teams, setTeams] = useState([]);
  const [selectedTeam, setSelectedTeam] = useState(null);
  const [repositories, setRepositories] = useState([]);
  const [selectedRepos, setSelectedRepos] = useState([]);
  const [summary, setSummary] = useState(null);
  const [metrics, setMetrics] = useState([]);
  const [loading, setLoading] = useState(true);
  const [days, setDays] = useState(30);
  const [error, setError] = useState(null);

  // --- Fetch teams on mount ---
  useEffect(() => {
    fetch('/api/teams')
      .then(res => res.json())
      .then(data => setTeams(data.teams || []));
  }, []);

  // --- Fetch selected team ---
  useEffect(() => {
    fetch('/api/selected_team')
      .then(res => res.json())
      .then(data => {
        if (data.selected_team) setSelectedTeam(data.selected_team);
      });
  }, []);

  // --- Fetch summary and metrics when team/days changes ---
  useEffect(() => {
    if (!selectedTeam) return;
    setLoading(true);
    Promise.all([
      fetch(`/api/metrics/summary/${selectedTeam.id}?days=${days}`).then(r => r.json()),
      fetch(`/api/metrics/${selectedTeam.id}?days=${days}`).then(r => r.json())
    ]).then(([summaryData, metricsData]) => {
      setSummary(summaryData.summary || {});
      setMetrics(metricsData.metrics || []);
      setLoading(false);
    }).catch(e => {
      setError('Failed to load metrics');
      setLoading(false);
    });
  }, [selectedTeam, days]);

  // --- Fetch repositories for selected team ---
  useEffect(() => {
    if (!selectedTeam) return;
    fetch(`/repositories?team_id=${selectedTeam.id}`)
      .then(res => res.json())
      .then(data => setRepositories(data.repositories || []));
  }, [selectedTeam]);

  // --- Team selector handler ---
  const handleTeamChange = (team) => {
    fetch(`/api/select_team/${team.id}`, { method: 'POST' })
      .then(() => setSelectedTeam(team));
  };

  // --- Repo selector handler ---
  const handleRepoChange = (repos) => {
    setSelectedRepos(repos);
  };

  // --- Days filter handler ---
  const handleDaysChange = (val) => {
    setDays(val);
  };

  // --- Helper: Aggregate metrics for dashboard ---
  function getKPI(metricType, source) {
    if (!summary || !summary[source]) return 0;
    const found = (summary[source].metric_types || []).find(m => m.type === metricType);
    return found ? found.count : 0;
  }

  // --- Inside MetricsDashboard ---
  const { openPRs, openIssues, activeContributors } = aggregateDashboardStats(metrics);
  const commitsTrend = aggregateTimeSeries(metrics, 'commits');
  const prsTrend = aggregateTimeSeries(metrics, 'pull_requests');
  const issuesTrend = aggregateTimeSeries(metrics, 'issues');
  const leaderboard = getRepoLeaderboard(metrics);
  const topContribs = getTopContributors(metrics);
  const recentActivity = getRecentActivity(metrics).slice(0, 15);

  // --- Layout ---
  return (
    <Grid className="metrics-dashboard" fullWidth style={{ padding: '2rem 0' }}>
      <Column lg={16} md={8} sm={4}>
        <h2 style={{ marginBottom: 24 }}>Engineering Metrics Dashboard</h2>
        {/* Team/Repo selectors and days filter */}
        <Tile style={{ marginBottom: 32 }}>
          <Grid condensed>
            <Column lg={4} md={4} sm={4}>
              <Dropdown
                id="team-selector"
                label="Select Team"
                titleText="Team"
                items={teams}
                itemToString={item => item?.name || ''}
                selectedItem={selectedTeam}
                onChange={({ selectedItem }) => handleTeamChange(selectedItem)}
              />
            </Column>
            <Column lg={6} md={4} sm={4}>
              <MultiSelect
                id="repo-selector"
                titleText="Repositories"
                items={repositories}
                itemToString={item => item?.name || ''}
                onChange={({ selectedItems }) => handleRepoChange(selectedItems)}
              />
            </Column>
            <Column lg={2} md={2} sm={4}>
              <NumberInput
                id="days-filter"
                label="Days"
                min={7}
                max={180}
                value={days}
                onChange={e => handleDaysChange(Number(e.imaginaryTarget.value))}
              />
            </Column>
          </Grid>
        </Tile>
        {/* Summary Tiles */}
        <h4 style={{ margin: '32px 0 16px 0' }}>Key Metrics</h4>
        <Grid condensed style={{ marginBottom: 32 }}>
          <Column lg={3} md={4} sm={4}><Tile><div><b>Total Repositories</b><br />{getKPI('repositories', 'github')}</div></Tile></Column>
          <Column lg={3} md={4} sm={4}><Tile><div><b>Total Commits</b><br />{getKPI('commits', 'github')}</div></Tile></Column>
          <Column lg={3} md={4} sm={4}><Tile><div><b>Total PRs</b><br />{getKPI('pull_requests', 'github')}</div></Tile></Column>
          <Column lg={3} md={4} sm={4}><Tile><div><b>Open PRs</b><br />{openPRs}</div></Tile></Column>
          <Column lg={3} md={4} sm={4}><Tile><div><b>Open Issues</b><br />{openIssues}</div></Tile></Column>
          <Column lg={3} md={4} sm={4}><Tile><div><b>Active Contributors</b><br />{activeContributors}</div></Tile></Column>
        </Grid>
        <hr className="cds--divider" style={{ margin: '32px 0' }} />
        {/* Trends & Activity Graphs */}
        <h4 style={{ margin: '32px 0 16px 0' }}>Trends & Activity</h4>
        <Grid condensed style={{ marginBottom: 32 }}>
          <Column lg={5} md={8} sm={4}><Tile><b>Commits Over Time</b><Line data={{ labels: commitsTrend.labels, datasets: [{ label: 'Commits', data: commitsTrend.data, borderColor: '#007bff', backgroundColor: 'rgba(0,123,255,0.2)', tension: 0.3 }] }} options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: 'Date' } }, y: { beginAtZero: true, title: { display: true, text: 'Commits' } } } }} /></Tile></Column>
          <Column lg={5} md={8} sm={4}><Tile><b>PRs Opened Over Time</b><Line data={{ labels: prsTrend.labels, datasets: [{ label: 'PRs', data: prsTrend.data, borderColor: '#28a745', backgroundColor: 'rgba(40,167,69,0.2)', tension: 0.3 }] }} options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: 'Date' } }, y: { beginAtZero: true, title: { display: true, text: 'PRs' } } } }} /></Tile></Column>
          <Column lg={5} md={8} sm={4}><Tile><b>Issues Opened Over Time</b><Line data={{ labels: issuesTrend.labels, datasets: [{ label: 'Issues', data: issuesTrend.data, borderColor: '#dc3545', backgroundColor: 'rgba(220,53,69,0.2)', tension: 0.3 }] }} options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: 'Date' } }, y: { beginAtZero: true, title: { display: true, text: 'Issues' } } } }} /></Tile></Column>
        </Grid>
        <hr className="cds--divider" style={{ margin: '32px 0' }} />
        {/* Repository Leaderboard */}
        <h4 style={{ margin: '32px 0 16px 0' }}>Repository Leaderboard</h4>
        <Tile style={{ marginBottom: 32 }}>
          <b>Most Active Repositories</b>
          <DataTable rows={leaderboard} headers={[{ key: 'repo', header: 'Repository' }, { key: 'commits', header: 'Commits' }, { key: 'prs', header: 'PRs' }]}>
            {({ rows, headers, getHeaderProps, getRowProps }) => (
              <Table size="sm">
                <TableHead>
                  <TableRow>{headers.map(header => <TableHeader {...getHeaderProps({ header })}>{header.header}</TableHeader>)}</TableRow>
                </TableHead>
                <TableBody>{rows.map(row => <TableRow {...getRowProps({ row })}>{row.cells.map(cell => <TableCell key={cell.id}>{cell.value}</TableCell>)}</TableRow>)}</TableBody>
              </Table>
            )}
          </DataTable>
        </Tile>
        {/* Top Contributors */}
        <h4 style={{ margin: '32px 0 16px 0' }}>Top Contributors</h4>
        <Tile style={{ marginBottom: 32 }}>
          <b>Top Contributors</b>
          <DataTable rows={topContribs} headers={[{ key: 'dev', header: 'Contributor' }, { key: 'count', header: 'Commits' }]}>
            {({ rows, headers, getHeaderProps, getRowProps }) => (
              <Table size="sm">
                <TableHead>
                  <TableRow>{headers.map(header => <TableHeader {...getHeaderProps({ header })}>{header.header}</TableHeader>)}</TableRow>
                </TableHead>
                <TableBody>{rows.map(row => <TableRow {...getRowProps({ row })}>{row.cells.map(cell => <TableCell key={cell.id}>{cell.value}</TableCell>)}</TableRow>)}</TableBody>
              </Table>
            )}
          </DataTable>
        </Tile>
        {/* Recent Activity Feed */}
        <h4 style={{ margin: '32px 0 16px 0' }}>Recent Activity</h4>
        <Tile style={{ marginBottom: 32, maxHeight: 300, overflowY: 'auto' }}>
          <b>Recent Activity</b>
          <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {recentActivity.map((item, idx) => (
              <li key={idx} style={{ marginBottom: 8 }}>
                <span style={{ fontWeight: 600 }}>{item.type.toUpperCase()}</span> - {item.message || item.title || item.summary || 'No details'} <span style={{ color: '#888', fontSize: 12 }}>({item.created_at || item.date || ''})</span>
              </li>
            ))}
          </ul>
        </Tile>
        {/* Health/Status Indicators */}
        <h4 style={{ margin: '32px 0 16px 0' }}>Health & Status</h4>
        <Grid condensed style={{ marginBottom: 32 }}>
          <Column lg={4} md={8} sm={4}><Tile><div><b>PR Review Time (avg)</b><br />--</div></Tile></Column>
          <Column lg={4} md={8} sm={4}><Tile><div><b>Stale PRs</b><br />--</div></Tile></Column>
          <Column lg={4} md={8} sm={4}><Tile><div><b>Stale Issues</b><br />--</div></Tile></Column>
        </Grid>
        <hr className="cds--divider" style={{ margin: '32px 0' }} />
        {/* Existing GitHub visualizations */}
        <h4 style={{ margin: '32px 0 16px 0' }}>Detailed GitHub Visualizations</h4>
        <Tile style={{ marginBottom: 32 }}>
          <GitHubMetricsTable githubMetrics={metrics.filter(m => m.source === 'github')} />
        </Tile>
        {loading && <Loading />}
        {error && <div style={{ color: 'red' }}>{error}</div>}
      </Column>
    </Grid>
  );
};

export default MetricsDashboard; 