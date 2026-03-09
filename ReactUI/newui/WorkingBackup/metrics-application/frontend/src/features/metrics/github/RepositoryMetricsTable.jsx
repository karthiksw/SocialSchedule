import React, { useState, useEffect } from 'react';
import { 
  Table, 
  TableHead, 
  TableRow, 
  TableHeader, 
  TableBody, 
  TableCell, 
  Tile, 
  Tag, 
  Button,
  Pagination
} from '@carbon/react';
import { Folder } from '@carbon/icons-react';

const RepositoryMetricsTable = ({ repositories = [], onRefresh }) => {
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [totalItems, setTotalItems] = useState(0);
  const [isExporting, setIsExporting] = useState(false);

  // Add debugging
  console.log("DEBUG: RepositoryMetricsTable - repositories:", repositories);
  console.log("DEBUG: RepositoryMetricsTable - repositories.length:", repositories.length);

  // Calculate pagination
  const totalPages = Math.ceil(totalItems / pageSize);
  const startIndex = (currentPage - 1) * pageSize;
  const endIndex = Math.min(startIndex + pageSize, totalItems);
  const currentRepositories = repositories.slice(startIndex, endIndex);

  useEffect(() => {
    setTotalItems(repositories.length);
  }, [repositories]);

  const handlePageChange = ({ page }) => {
    setCurrentPage(page);
  };

  const handlePageSizeChange = ({ pageSize }) => {
    setPageSize(pageSize);
    setCurrentPage(1);
  };

  const exportToPDF = () => {
    setIsExporting(true);
    
    // Simple PDF export functionality
    const { jsPDF } = window.jspdf;
    if (!jsPDF) {
      alert('PDF export library not loaded. Please refresh the page and try again.');
      setIsExporting(false);
      return;
    }

    try {
      const doc = new jsPDF();
      
      // Add title
      doc.setFontSize(16);
      doc.text('Repository Metrics Report', 14, 15);
      doc.setFontSize(10);
      doc.text(`Generated on ${new Date().toLocaleDateString()}`, 14, 22);
      
      // Add table headers
      const headers = ['Repository', 'Total Commits', 'Pull Requests', 'PR Status', 'Avg PR Time', 'Contributors', 'Languages', 'Last Activity'];
      let y = 30;
      
      headers.forEach((header, index) => {
        doc.text(header, 14 + (index * 25), y);
      });
      
      // Add data rows
      repositories.forEach((repo, rowIndex) => {
        y = 40 + (rowIndex * 10);
        if (y > 280) {
          doc.addPage();
          y = 20;
        }
        
        doc.text(repo.repository_name || 'N/A', 14, y);
        doc.text((repo.total_commits || 0).toString(), 39, y);
        doc.text((repo.total_prs || 0).toString(), 64, y);
        doc.text(`${repo.merged_prs || 0} merged`, 89, y);
        doc.text(repo.avg_pr_time ? `${repo.avg_pr_time}h` : 'N/A', 114, y);
        doc.text((repo.total_contributors || 0).toString(), 139, y);
        doc.text(repo.languages?.slice(0, 2).map(l => l.name).join(', ') || 'N/A', 164, y);
        doc.text(repo.last_activity ? new Date(repo.last_activity).toLocaleDateString() : 'N/A', 189, y);
      });
      
      doc.save('repository-metrics.pdf');
    } catch (error) {
      console.error('Error generating PDF:', error);
      alert('Error generating PDF. Please try again.');
    } finally {
      setIsExporting(false);
    }
  };

  const handleRefresh = () => {
    if (onRefresh) {
      onRefresh();
    }
  };

  if (!repositories || repositories.length === 0) {
    return (
      <Tile style={{ minHeight: 200, display: 'flex', flexDirection: 'column', height: '100%', background: '#23272f', color: '#fff' }}>
        <div style={{ 
          display: 'flex', 
          justifyContent: 'space-between', 
          alignItems: 'center', 
          marginBottom: '1rem',
          paddingBottom: '0.75rem',
          borderBottom: '1px solid #e0e0e0'
        }}>
          <div style={{ display: 'flex', alignItems: 'center' }}>
            <Folder size={20} style={{ marginRight: '0.5rem' }} />
            <h6 style={{ margin: 0, fontSize: '0.875rem', fontWeight: 600 }}>Repository Metrics</h6>
          </div>
        </div>
      <div style={{ 
          padding: '2rem', 
          textAlign: 'center',
          backgroundColor: '#f4f4f4',
          borderRadius: '4px'
        }}>
          <Folder size={48} style={{ color: '#8d8d8d', marginBottom: '1rem' }} />
          <h6 style={{ margin: '0 0 0.5rem 0', color: '#6f6f6f' }}>No Repository Data</h6>
          <p style={{ margin: 0, color: '#8d8d8d', fontSize: '0.875rem' }}>
            No repository metrics available for this team. Please ensure repositories are selected and have data.
        </p>
      </div>
      </Tile>
    );
  }

  return (
    <Tile style={{ minHeight: 200, display: 'flex', flexDirection: 'column', height: '100%', background: '#23272f', color: '#fff' }}>
      {/* Header with buttons */}
      <div style={{ 
        display: 'flex', 
        justifyContent: 'space-between', 
        alignItems: 'center', 
        marginBottom: '1rem',
        paddingBottom: '0.75rem',
        borderBottom: '1px solid #e0e0e0'
      }}>
        <div style={{ display: 'flex', alignItems: 'center' }}>
          <Folder size={20} style={{ marginRight: '0.5rem' }} />
          <h6 style={{ margin: 0, fontSize: '0.875rem', fontWeight: 600 }}>Repository Metrics</h6>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <Button
            kind="ghost"
            size="sm"
            onClick={exportToPDF}
            iconDescription="Export PDF"
            disabled={isExporting}
            style={{ fontSize: '0.75rem', padding: '0.2rem 0.4rem' }}
          >
            {isExporting ? 'Exporting...' : 'Export PDF'}
          </Button>
          <Button
            kind="ghost"
            size="sm"
            onClick={handleRefresh}
            iconDescription="Refresh"
            style={{ fontSize: '0.75rem', padding: '0.2rem 0.4rem' }}
          >
            Refresh
          </Button>
        </div>
      </div>

      {/* Table */}
      <div style={{ maxHeight: '500px', overflowY: 'auto' }}>
        <Table size="sm" useZebraStyles>
            <TableHead>
              <TableRow>
              <TableHeader style={{ paddingLeft: '1rem' }}>Repository</TableHeader>
              <TableHeader style={{ textAlign: 'right' }}>Total Commits</TableHeader>
              <TableHeader style={{ textAlign: 'right' }}>Pull Requests</TableHeader>
              <TableHeader style={{ textAlign: 'center' }}>PR Status</TableHeader>
              <TableHeader style={{ textAlign: 'right' }}>Avg PR Time</TableHeader>
              <TableHeader style={{ textAlign: 'right' }}>Contributors</TableHeader>
              <TableHeader>Languages</TableHeader>
              <TableHeader style={{ paddingRight: '1rem' }}>Last Activity</TableHeader>
              </TableRow>
            </TableHead>
            <TableBody>
            {currentRepositories.map((repo, index) => (
              <TableRow key={index}>
                {/* Repository name with link */}
                <TableCell style={{ paddingLeft: '1rem' }}>
                  <div>
                    <a 
                      href={repo.repository_url} 
                      target="_blank" 
                      rel="noopener noreferrer"
                      style={{ fontWeight: 600, textDecoration: 'none', color: '#0f62fe' }}
                    >
                      {repo.repository_name}
                    </a>
                  </div>
                </TableCell>
                
                {/* Total commits */}
                <TableCell style={{ textAlign: 'right' }}>
                  {repo.total_commits?.toLocaleString() || '0'}
                </TableCell>
                
                {/* Pull requests total */}
                <TableCell style={{ textAlign: 'right' }}>
                  {repo.total_prs?.toLocaleString() || '0'}
                </TableCell>
                
                {/* PR status */}
                <TableCell style={{ textAlign: 'center' }}>
                  <div style={{ display: 'flex', gap: '0.25rem', justifyContent: 'center' }}>
                    <Tag type="green" size="sm">{repo.merged_prs || 0} merged</Tag>
                    <Tag type="blue" size="sm">{repo.open_prs || 0} open</Tag>
                  </div>
                </TableCell>
                
                {/* Average PR time */}
                <TableCell style={{ textAlign: 'right' }}>
                  {repo.avg_pr_time ? `${repo.avg_pr_time} hours` : 'N/A'}
                </TableCell>
                
                {/* Contributors */}
                <TableCell style={{ textAlign: 'right' }}>
                  {repo.total_contributors?.toLocaleString() || '0'}
                </TableCell>
                
                {/* Languages */}
                <TableCell>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.25rem' }}>
                    {repo.languages && repo.languages.length > 0 ? (
                      repo.languages
                        .sort((a, b) => b.percentage - a.percentage)
                        .slice(0, 3)
                        .map((lang, langIndex) => (
                          <Tag key={langIndex} type="gray" size="sm">
                            {lang.name} {lang.percentage}%
                          </Tag>
                        ))
                    ) : (
                      <span style={{ color: '#8d8d8d' }}>No data</span>
                    )}
                  </div>
                </TableCell>
                
                {/* Last activity */}
                <TableCell style={{ paddingRight: '1rem' }}>
                  <div style={{ fontSize: '0.875rem', color: '#6f6f6f' }}>
                    {repo.last_activity ? new Date(repo.last_activity).toLocaleDateString() : 'N/A'}
                  </div>
                </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div style={{ marginTop: '1rem', display: 'flex', justifyContent: 'center' }}>
          <Pagination
            page={currentPage}
            pageSize={pageSize}
            totalItems={totalItems}
            pageSizes={[5, 10, 20, 50]}
            onChange={handlePageChange}
            onPageSizeChange={handlePageSizeChange}
          />
        </div>
      )}
    </Tile>
  );
};

export default RepositoryMetricsTable; 