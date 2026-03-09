import React, { useEffect, useState } from 'react';
import { DataTable, Table, TableHead, TableRow, TableHeader, TableBody, TableCell, Button, TextInput, InlineNotification, Modal, Grid, Row, Column } from '@carbon/react';
import { UserMultiple, TrashCan, Add } from '@carbon/icons-react';
import { teamsApi } from '../../api/teamsApi';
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

const TeamMembersTab = () => {
  const { state } = useAppContext();
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showAdd, setShowAdd] = useState(false);
  const [addForm, setAddForm] = useState({ name: '', technology: '', band: '', cost_per_hour: '' });
  const [addStatus, setAddStatus] = useState(null);
  const [deleteId, setDeleteId] = useState(null);
  const [deleteStatus, setDeleteStatus] = useState(null);

  const teamId = state.selectedTeam?.id;

  const fetchMembers = async () => {
    if (!teamId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await teamsApi.getTeam(teamId);
      if (res.success && res.team && res.team.members) {
        setMembers(res.team.members);
      } else {
        setError('Failed to load team members');
      }
    } catch (e) {
      setError(e.message || 'Error loading team members');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMembers();
    // eslint-disable-next-line
  }, [teamId]);

  const handleAdd = async (e) => {
    e.preventDefault();
    setAddStatus(null);
    try {
      const formData = new FormData();
      Object.entries(addForm).forEach(([k, v]) => formData.append(k, v));
      const res = await fetch(`/teams/${teamId}/members/add`, {
        method: 'POST',
        credentials: 'include',
        body: formData
      });
      if (res.ok) {
        setAddStatus({ success: true, message: 'Member added!' });
        setAddForm({ name: '', technology: '', band: '', cost_per_hour: '' });
        fetchMembers();
      } else {
        setAddStatus({ success: false, message: 'Failed to add member' });
      }
    } catch (e) {
      setAddStatus({ success: false, message: e.message });
    }
  };

  const handleDelete = async () => {
    setDeleteStatus(null);
    try {
      const res = await fetch(`/teams/${teamId}/members/${deleteId}/delete`, {
        method: 'POST',
        credentials: 'include'
      });
      if (res.ok) {
        setDeleteStatus({ success: true, message: 'Member removed!' });
        setDeleteId(null);
        fetchMembers();
      } else {
        setDeleteStatus({ success: false, message: 'Failed to remove member' });
      }
    } catch (e) {
      setDeleteStatus({ success: false, message: e.message });
    }
  };

  return (
    <Grid fullWidth>
      <Row style={{ display: 'flex', alignItems: 'stretch', minHeight: 0 }}>
        <Column lg={4} md={4} sm={12} style={{ minWidth: 0, flex: '1 1 0', display: 'flex' }}>
          <div style={{ overflowX: 'auto', maxWidth: '100%' }}>
            <div
              style={{
                width: '100%',
                background: '#23272f',
                borderRadius: 16,
                padding: '2.5rem 2rem',
                boxSizing: 'border-box',
                color: '#fff'
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
                <UserMultiple size={24} />
                <h2 style={{ margin: 0, color: '#fff' }}>Team Members</h2>
                <Button kind="primary" renderIcon={Add} size="sm" style={{ marginLeft: 'auto', borderRadius: 8 }} onClick={() => setShowAdd(true)}>
                  Add Member
                </Button>
              </div>
              {error && <InlineNotification kind="error" title={error} lowContrast style={{ marginBottom: '1rem' }} />}
              <div style={{ background: '#23272f', borderRadius: 8, padding: 0 }}>
                <DataTable rows={members} headers={[
                  { key: 'name', header: 'Name' },
                  { key: 'technology', header: 'Technology' },
                  { key: 'band', header: 'Band' },
                  { key: 'cost_per_hour', header: 'Cost per Hour' },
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
                        {rows.map(row => (
                          <TableRow {...getRowProps({ row })} style={{ background: '#23272f', color: '#fff' }}>
                            {row.cells.map(cell => (
                              <TableCell key={cell.id} style={{ color: '#fff', background: '#23272f' }}>{cell.value}</TableCell>
                            ))}
                            <TableCell style={{ background: '#23272f' }}>
                              <Button kind="danger--ghost" size="sm" renderIcon={TrashCan} iconDescription="Remove" onClick={() => setDeleteId(row.id)} style={{ borderRadius: 8 }} />
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  )}
                </DataTable>
              </div>
              <Modal open={showAdd} onRequestClose={() => setShowAdd(false)} modalHeading="Add Team Member" primaryButtonText="Add" secondaryButtonText="Cancel" onRequestSubmit={handleAdd}>
                <form onSubmit={handleAdd} style={{ background: '#23272f', color: '#fff' }}>
                  <TextInput id="name" labelText="Name" value={addForm.name} onChange={e => setAddForm(f => ({ ...f, name: e.target.value }))} required style={inputStyle} />
                  <TextInput id="technology" labelText="Technology" value={addForm.technology} onChange={e => setAddForm(f => ({ ...f, technology: e.target.value }))} required style={inputStyle} />
                  <TextInput id="band" labelText="Band" value={addForm.band} onChange={e => setAddForm(f => ({ ...f, band: e.target.value }))} required style={inputStyle} />
                  <TextInput id="cost_per_hour" labelText="Cost per Hour" type="number" value={addForm.cost_per_hour} onChange={e => setAddForm(f => ({ ...f, cost_per_hour: e.target.value }))} required style={inputStyle} />
                  {addStatus && <InlineNotification kind={addStatus.success ? 'success' : 'error'} title={addStatus.message} lowContrast style={{ marginBottom: '1rem' }} />}
                </form>
              </Modal>
              <Modal open={!!deleteId} onRequestClose={() => setDeleteId(null)} modalHeading="Remove Member" primaryButtonText="Remove" secondaryButtonText="Cancel" onRequestSubmit={handleDelete} danger>
                <p>Are you sure you want to remove this member?</p>
                {deleteStatus && <InlineNotification kind={deleteStatus.success ? 'success' : 'error'} title={deleteStatus.message} lowContrast style={{ marginBottom: '1rem' }} />}
              </Modal>
            </div>
          </div>
        </Column>
      </Row>
    </Grid>
  );
};

export default TeamMembersTab; 