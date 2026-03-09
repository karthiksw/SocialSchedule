import React, { useEffect, useState } from 'react';
import { DataTable, Table, TableHead, TableRow, TableHeader, TableBody, TableCell, Button, TextInput, InlineNotification, Modal, Grid, Row, Column } from '@carbon/react';
import '../../assets/carbon-overrides.css';
import { Folder, TrashCan, Add } from '@carbon/icons-react';
import { useAppContext } from '../../store/AppContext';

const inputStyle = {
  width: '100%',
  minWidth: 0,
  height: 44,
  fontSize: '1.1rem',
  marginBottom: '1rem',
  background: '#23272f',
  color: '#fff',
  borderRadius: 8,
  border: '2px solid #393939',
  paddingLeft: '1rem',
  boxSizing: 'border-box'
};

const RepositoriesTab = () => {
  const { state } = useAppContext();
  const [repos, setRepos] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showAdd, setShowAdd] = useState(false);
  const [addForm, setAddForm] = useState({ name: '', url: '' });
  const [addStatus, setAddStatus] = useState(null);
  const [deleteId, setDeleteId] = useState(null);
  const [deleteStatus, setDeleteStatus] = useState(null);

  const teamId = state.selectedTeam?.id;

  const fetchRepos = async () => {
    if (!teamId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/teams/${teamId}/repositories`);
      const data = await res.json();
      if (res.ok && data.success && data.repositories) {
        setRepos(data.repositories);
      } else {
        setError('Failed to load repositories');
      }
    } catch (e) {
      setError(e.message || 'Error loading repositories');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRepos();
    // eslint-disable-next-line
  }, [teamId]);

  const handleAdd = async (e) => {
    e.preventDefault();
    setAddStatus(null);
    try {
      const formData = new FormData();
      Object.entries(addForm).forEach(([k, v]) => formData.append(k, v));
      const res = await fetch(`/teams/${teamId}/repositories/add`, {
        method: 'POST',
        credentials: 'include',
        body: formData
      });
      if (res.ok) {
        setAddStatus({ success: true, message: 'Repository added!' });
        setAddForm({ name: '', url: '' });
        fetchRepos();
      } else {
        setAddStatus({ success: false, message: 'Failed to add repository' });
      }
    } catch (e) {
      setAddStatus({ success: false, message: e.message });
    }
  };

  const handleDelete = async () => {
    setDeleteStatus(null);
    try {
      const res = await fetch(`/teams/${teamId}/repositories/${deleteId}/delete`, {
        method: 'POST',
        credentials: 'include'
      });
      if (res.ok) {
        setDeleteStatus({ success: true, message: 'Repository removed!' });
        setDeleteId(null);
        fetchRepos();
      } else {
        setDeleteStatus({ success: false, message: 'Failed to remove repository' });
      }
    } catch (e) {
      setDeleteStatus({ success: false, message: e.message });
    }
  };

  return (
    <div style={{ width: '100%' }}>
      <Grid fullWidth className="team-config-grid">
        <Row className="cds--row" style={{ alignItems: 'center', marginBottom: 24 }}>
          <Column lg={8} md={8} sm={12} style={{ display: 'flex', alignItems: 'center' }}>
            <h3 style={{ display: 'flex', alignItems: 'center', gap: 10, fontWeight: 700, fontSize: '1.5rem', margin: 0 }}><Folder size={24} /> Repositories</h3>
          </Column>
          <Column lg={4} md={4} sm={12} style={{ display: 'flex', justifyContent: 'flex-end', alignItems: 'center' }}>
            <Button kind="primary" renderIcon={Add} onClick={() => setShowAdd(true)}>Add Repository</Button>
          </Column>
        </Row>
        {error && <InlineNotification kind="error" title={error} lowContrast style={{ marginBottom: 16 }} />}
        <Row className="cds--row">
          <Column lg={12} md={12} sm={12} style={{ minWidth: 0 }}>
            <div style={{ background: '#23272f', borderRadius: 12, padding: '1.5rem', boxShadow: '0 2px 8px rgba(0,0,0,0.08)' }}>
              <DataTable rows={repos} headers={[
                { key: 'name', header: 'Name' },
                { key: 'url', header: 'URL' },
                { key: 'selected', header: 'Selected' },
                { key: 'created_at', header: 'Created At' },
                { key: 'actions', header: 'Actions' }
              ]}>
                {({ rows, headers, getTableProps, getHeaderProps, getRowProps }) => (
                  <Table {...getTableProps()} size="sm" style={{ background: '#23272f', color: '#fff' }}>
                    <TableHead>
                      <TableRow>
                        {headers.map(header => (
                          <TableHeader {...getHeaderProps({ header })} style={{ color: '#fff', background: '#23272f' }}>{header.header}</TableHeader>
                        ))}
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {rows.map(row => {
                        const { key, ...rowProps } = getRowProps({ row });
                        return (
                          <TableRow key={key} {...rowProps} style={{ background: '#23272f', color: '#fff' }}>
                            {row.cells.map(cell => (
                              <TableCell key={cell.id} style={{ color: '#fff', background: '#23272f' }}>{cell.value}</TableCell>
                            ))}
                            <TableCell style={{ background: '#23272f' }}>
                              <Button kind="danger--ghost" size="sm" renderIcon={TrashCan} iconDescription="Remove" onClick={() => setDeleteId(row.id)} style={{ borderRadius: 8 }} />
                            </TableCell>
                          </TableRow>
                        );
                      })}
                    </TableBody>
                  </Table>
                )}
              </DataTable>
              <Modal open={showAdd} onRequestClose={() => setShowAdd(false)} modalHeading="Add Repository" primaryButtonText="Add" secondaryButtonText="Cancel" onRequestSubmit={handleAdd}>
                <form onSubmit={handleAdd} style={{ background: '#23272f', color: '#fff' }}>
                  <TextInput id="name" labelText="Name" value={addForm.name} onChange={e => setAddForm(f => ({ ...f, name: e.target.value }))} required style={inputStyle} />
                  <TextInput id="url" labelText="URL" value={addForm.url} onChange={e => setAddForm(f => ({ ...f, url: e.target.value }))} required style={inputStyle} />
                  {addStatus && <InlineNotification kind={addStatus.success ? 'success' : 'error'} title={addStatus.message} lowContrast style={{ marginBottom: '1rem' }} />}
                </form>
              </Modal>
              <Modal open={!!deleteId} onRequestClose={() => setDeleteId(null)} modalHeading="Remove Repository" primaryButtonText="Remove" secondaryButtonText="Cancel" onRequestSubmit={handleDelete} danger>
                <p>Are you sure you want to remove this repository?</p>
                {deleteStatus && <InlineNotification kind={deleteStatus.success ? 'success' : 'error'} title={deleteStatus.message} lowContrast style={{ marginBottom: '1rem' }} />}
              </Modal>
            </div>
          </Column>
        </Row>
      </Grid>
    </div>
  );
};

export default RepositoriesTab; 