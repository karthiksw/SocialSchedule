import React from 'react';
import { DataTable, Table, TableHead, TableRow, TableHeader, TableBody, TableCell, Tile, Tag } from '@carbon/react';
import { Folder } from '@carbon/icons-react';

const RepositoryMetricsTable = ({ repositories = [] }) => {
  if (!repositories || repositories.length === 0) {
    return (
      <div style={{ 
        padding: '1rem', 
        backgroundColor: '#e5f6ff', 
        border: '1px solid #0043ce',
        borderRadius: '4px',
        marginBottom: '1rem'
      }}>
        <strong>No Data</strong>
        <p style={{ margin: '0.5rem 0 0 0' }}>
          No repository data available.
        </p>
      </div>
    );
  }

  const headers = [
    { key: 'repository', header: 'Repository' },
    { key: 'linesOfCode', header: 'Lines of Code' },
    { key: 'activeContributors', header: 'Active Contributors' },
    { key: 'totalCommits', header: 'Total Commits' },
    { key: 'pullRequests', header: 'Pull Requests' },
    { key: 'issues', header: 'Issues' },
    { key: 'lastUpdated', header: 'Last Updated' },
  ];

  const rows = repositories.map((repo, index) => ({
    id: repo.id || index,
    repository: (
      <div>
        <strong>{repo.name}</strong>
        {repo.description && (
          <div style={{ fontSize: '0.875rem', color: '#6f6f6f' }}>{repo.description}</div>
        )}
      </div>
    ),
    linesOfCode: (
      <div>
        <Tag type="blue">{repo.linesOfCode?.toLocaleString() || 'N/A'}</Tag>
        {repo.languages && (
          <div style={{ fontSize: '0.875rem', marginTop: '0.25rem' }}>
            {Object.entries(repo.languages).slice(0, 3).map(([lang, lines]) => (
              <Tag key={lang} type="gray" style={{ marginRight: '0.25rem', marginBottom: '0.25rem' }}>
                {lang}: {lines.toLocaleString()}
              </Tag>
            ))}
          </div>
        )}
      </div>
    ),
    activeContributors: (
      <div>
        <Tag type="green">{repo.activeContributors || 0}</Tag>
        {repo.topContributors && (
          <div style={{ fontSize: '0.875rem', marginTop: '0.25rem' }}>
            {repo.topContributors.slice(0, 3).map(contributor => (
              <div key={contributor.name}>{contributor.name}</div>
            ))}
          </div>
        )}
      </div>
    ),
    totalCommits: (
      <div>
        <Tag type="cyan">{repo.totalCommits?.toLocaleString() || 0}</Tag>
        {repo.commitFrequency && (
          <div style={{ fontSize: '0.875rem', marginTop: '0.25rem' }}>
            {repo.commitFrequency} commits/week
          </div>
        )}
      </div>
    ),
    pullRequests: (
      <div>
        <div>
          <Tag type="blue">{repo.pullRequests?.total || 0}</Tag>
          <Tag type="green" style={{ marginLeft: '0.25rem' }}>{repo.pullRequests?.merged || 0} merged</Tag>
        </div>
        {repo.pullRequests && (
          <div style={{ fontSize: '0.875rem', marginTop: '0.25rem' }}>
            Avg review time: {repo.pullRequests.avgReviewTime || 'N/A'}
          </div>
        )}
      </div>
    ),
    issues: (
      <div>
        <div>
          <Tag type="warm-gray">{repo.issues?.total || 0}</Tag>
          <Tag type="red" style={{ marginLeft: '0.25rem' }}>{repo.issues?.open || 0} open</Tag>
        </div>
        {repo.issues && (
          <div style={{ fontSize: '0.875rem', marginTop: '0.25rem' }}>
            Resolution time: {repo.issues.avgResolutionTime || 'N/A'}
          </div>
        )}
      </div>
    ),
    lastUpdated: (
      <div style={{ fontSize: '0.875rem', color: '#6f6f6f' }}>
        {repo.lastUpdated ? new Date(repo.lastUpdated).toLocaleDateString() : 'N/A'}
      </div>
    ),
  }));

  return (
    <Tile>
      <div style={{ display: 'flex', alignItems: 'center', marginBottom: '1rem' }}>
        <Folder size={20} style={{ marginRight: '0.5rem' }} />
        <h5 style={{ margin: 0 }}>Repository Metrics</h5>
      </div>
      <small style={{ color: '#6f6f6f', display: 'block', marginBottom: '1rem' }}>
        Repository-wise breakdown of all metrics
      </small>
      <DataTable rows={rows} headers={headers}>
        {({ rows, headers, getTableProps, getHeaderProps, getRowProps }) => (
          <Table {...getTableProps()} size="sm">
            <TableHead>
              <TableRow>
                {headers.map((header) => (
                  <TableHeader {...getHeaderProps({ header })} key={header.key}>
                    {header.header}
                  </TableHeader>
                ))}
              </TableRow>
            </TableHead>
            <TableBody>
              {rows.map((row) => (
                <TableRow {...getRowProps({ row })} key={row.id}>
                  {row.cells.map((cell) => (
                    <TableCell key={cell.id}>{cell.value}</TableCell>
                  ))}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </DataTable>
    </Tile>
  );
};

export default RepositoryMetricsTable; 