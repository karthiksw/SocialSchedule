import React from 'react';

const RepositoryMetricsTable = ({ repositories = [] }) => {
  if (!repositories || repositories.length === 0) {
    return (
      <div className="alert alert-info">
        <i className="bi bi-info-circle"></i> No repository data available.
      </div>
    );
  }

  return (
    <div className="card">
      <div className="card-header">
        <h5><i className="bi bi-folder"></i> Repository Metrics</h5>
        <small className="text-muted">Repository-wise breakdown of all metrics</small>
      </div>
      <div className="card-body">
        <div className="table-responsive" style={{ maxHeight: '500px', overflowY: 'auto' }}>
          <table className="table table-hover table-striped">
            <thead className="table-dark sticky-top">
              <tr>
                <th>Repository</th>
                <th>Lines of Code</th>
                <th>Active Contributors</th>
                <th>Total Commits</th>
                <th>Pull Requests</th>
                <th>Issues</th>
                <th>Last Updated</th>
              </tr>
            </thead>
            <tbody>
              {repositories.map((repo, index) => (
                <tr key={repo.id || index}>
                  <td>
                    <strong>{repo.name}</strong>
                    {repo.description && (
                      <div className="text-muted small">{repo.description}</div>
                    )}
                  </td>
                  <td>
                    <span className="badge bg-primary">{repo.linesOfCode?.toLocaleString() || 'N/A'}</span>
                    {repo.languages && (
                      <div className="small text-muted">
                        {Object.entries(repo.languages).slice(0, 3).map(([lang, lines]) => (
                          <span key={lang} className="badge bg-light text-dark me-1">
                            {lang}: {lines.toLocaleString()}
                          </span>
                        ))}
                      </div>
                    )}
                  </td>
                  <td>
                    <span className="badge bg-success">{repo.activeContributors || 0}</span>
                    {repo.topContributors && (
                      <div className="small text-muted">
                        {repo.topContributors.slice(0, 3).map(contributor => (
                          <div key={contributor.name}>{contributor.name}</div>
                        ))}
                      </div>
                    )}
                  </td>
                  <td>
                    <span className="badge bg-info">{repo.totalCommits?.toLocaleString() || 0}</span>
                    {repo.commitFrequency && (
                      <div className="small text-muted">
                        {repo.commitFrequency} commits/week
                      </div>
                    )}
                  </td>
                  <td>
                    <div>
                      <span className="badge bg-primary">{repo.pullRequests?.total || 0}</span>
                      <span className="badge bg-success ms-1">{repo.pullRequests?.merged || 0} merged</span>
                    </div>
                    {repo.pullRequests && (
                      <div className="small text-muted">
                        Avg review time: {repo.pullRequests.avgReviewTime || 'N/A'}
                      </div>
                    )}
                  </td>
                  <td>
                    <div>
                      <span className="badge bg-warning">{repo.issues?.total || 0}</span>
                      <span className="badge bg-danger ms-1">{repo.issues?.open || 0} open</span>
                    </div>
                    {repo.issues && (
                      <div className="small text-muted">
                        Resolution time: {repo.issues.avgResolutionTime || 'N/A'}
                      </div>
                    )}
                  </td>
                  <td>
                    <small className="text-muted">
                      {repo.lastUpdated ? new Date(repo.lastUpdated).toLocaleDateString() : 'N/A'}
                    </small>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default RepositoryMetricsTable; 