import React, { useEffect, useState } from 'react';
import {
  DataTable, Table, TableHead, TableRow, TableHeader, TableBody, TableCell, Button, TextInput, InlineNotification, Modal, Grid, Row, Column, Dropdown, InlineLoading
} from '@carbon/react';
import '../../assets/carbon-overrides.css';
import { UserMultiple, TrashCan, Add, Information } from '@carbon/icons-react';
import { teamsApi } from '../../api/teamsApi';
import { useAppContext } from '../../store/AppContext';
import { useParams, useNavigate } from 'react-router-dom';

const TECHNOLOGIES = [
  'Java', 'Python', 'JavaScript', 'React', 'Angular', 'Node.js', 'C#', 'PHP', 'DevOps', 'QA', 'UI/UX', 'Project Management'
];
const BANDS = ['6G', '6A', '6B', '7A', '7B', '8', '9', '10'];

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

const guidelinesCard = (
  <div style={{ background: '#23272f', borderRadius: 12, padding: '1.5rem', color: '#fff', minHeight: 320, display: 'flex', flexDirection: 'column', gap: 8 }}>
    <h6 style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 600 }}><Information size={20} /> Guidelines</h6>
    <div>
      <strong>Name:</strong> Enter the full name of the team member.
    </div>
    <div>
      <strong>Technology:</strong> Select the primary technology or role for this team member.
    </div>
    <div>
      <strong>Band:</strong> Choose the technical grade level (6G, 6A, 6B, 7A, 7B, 8, 9, 10).
    </div>
    <div>
      <strong>Cost per Hour:</strong> Enter the hourly rate for this team member.
    </div>
    <div style={{ marginTop: 8, background: '#393939', borderRadius: 8, padding: 8, display: 'flex', alignItems: 'center', gap: 8 }}>
      <Information size={16} />
      <span style={{ fontSize: 13 }}>You can add multiple entries for the same technology with different bands.</span>
    </div>
  </div>
);

const TeamMembersManagePage = () => {
  const { teamId } = useParams();
  const navigate = useNavigate();
  const { state } = useAppContext();
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showAdd, setShowAdd] = useState(false);
  const [addForm, setAddForm] = useState({ name: '', technology: '', band: '', cost_per_hour: '' });
  const [addStatus, setAddStatus] = useState(null);
  const [deleteId, setDeleteId] = useState(null);
  const [deleteStatus, setDeleteStatus] = useState(null);

  const fetchMembers = async () => {
    if (!teamId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await teamsApi.getTeam(teamId);
      if (res.success && res.team && res.team.members) {
        setMembers(res.team.members);
      } else {
        setError(res.error || 'Failed to load team members');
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

  // Calculate totals for footer
  const totalMembers = members.length;
  const totalCost = members.reduce((sum, m) => sum + (parseFloat(m.cost_per_hour) || 0), 0);

  return (
    <div style={{ width: '100%', maxWidth: 1440, margin: '0 auto', padding: '2rem 0' }}>
      <Button kind="ghost" size="sm" style={{ marginBottom: 24 }} onClick={() => navigate('/teams')}>
        &larr; Back to Teams
      </Button>
      <Grid fullWidth className="team-manage-grid">
        <Row className="cds--row" style={{ gap: 24, flexWrap: 'nowrap' }}>
          {/* Left: Table */}
          <Column lg={8} md={8} sm={12} style={{ minWidth: 0, flex: 1, display: 'flex', flexDirection: 'column' }}>
            <div style={{ background: '#23272f', borderRadius: 12, padding: '1.5rem', boxShadow: '0 2px 8px rgba(0,0,0,0.08)', minHeight: 320, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
              <h3 style={{ display: 'flex', alignItems: 'center', gap: 10, fontWeight: 700, fontSize: '1.5rem', margin: 0, marginBottom: 24 }}><UserMultiple size={24} /> Team Members</h3>
              {loading ? (
                <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: 200 }}>
                  <InlineLoading description="Loading team members..." />
                </div>
              ) : members.length === 0 ? (
                <div style={{ textAlign: 'center', color: '#fff', padding: '3rem 0' }}>
                  <UserMultiple size={48} style={{ opacity: 0.3 }} />
                  <h6 className="mt-2">No team members added yet</h6>
                  <p className="text-muted">Add team members to track their technologies, bands, and costs.</p>
                </div>
              ) : (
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
                          {headers.map(header => {
                            const headerProps = getHeaderProps({ header });
                            const { key, ...otherProps } = headerProps;
                            return (
                              <TableHeader key={key} {...otherProps} style={{ color: '#fff', background: '#23272f' }}>{header.header}</TableHeader>
                            );
                          })}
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
                      {/* Table Footer */}
                      <tfoot>
                        <tr style={{ background: '#393939', color: '#fff' }}>
                          <td colSpan={3}><strong>Total Team Members: {totalMembers}</strong></td>
                          <td colSpan={2}><strong>Total Cost: ${totalCost.toFixed(2)}/hour</strong></td>
                        </tr>
                      </tfoot>
                    </Table>
                  )}
                </DataTable>
              )}
              <Modal open={showAdd} onRequestClose={() => setShowAdd(false)} modalHeading="Add Team Member" primaryButtonText="Add" secondaryButtonText="Cancel" onRequestSubmit={handleAdd}>
                <form onSubmit={handleAdd} style={{ background: '#23272f', color: '#fff' }}>
                  <TextInput id="name" labelText="Name" value={addForm.name} onChange={e => setAddForm(f => ({ ...f, name: e.target.value }))} required style={inputStyle} />
                  <Dropdown
                    id="technology"
                    titleText="Technology"
                    label="Select Technology"
                    items={TECHNOLOGIES}
                    selectedItem={addForm.technology || null}
                    onChange={({ selectedItem }) => setAddForm(f => ({ ...f, technology: selectedItem }))}
                    required
                    style={{ ...inputStyle, marginBottom: 16 }}
                  />
                  <Dropdown
                    id="band"
                    titleText="Band"
                    label="Select Band"
                    items={BANDS}
                    selectedItem={addForm.band || null}
                    onChange={({ selectedItem }) => setAddForm(f => ({ ...f, band: selectedItem }))}
                    required
                    style={{ ...inputStyle, marginBottom: 16 }}
                  />
                  <TextInput id="cost_per_hour" labelText="Cost per Hour" type="number" value={addForm.cost_per_hour} onChange={e => setAddForm(f => ({ ...f, cost_per_hour: e.target.value }))} required style={inputStyle} min={0} step={0.01} />
                  {addStatus && <InlineNotification kind={addStatus.success ? 'success' : 'error'} title={addStatus.message} lowContrast style={{ marginBottom: '1rem' }} />}
                </form>
              </Modal>
              <Modal open={!!deleteId} onRequestClose={() => setDeleteId(null)} modalHeading="Remove Member" primaryButtonText="Remove" secondaryButtonText="Cancel" onRequestSubmit={handleDelete} danger>
                <p>Are you sure you want to remove this member?</p>
                {deleteStatus && <InlineNotification kind={deleteStatus.success ? 'success' : 'error'} title={deleteStatus.message} lowContrast style={{ marginBottom: '1rem' }} />}
              </Modal>
            </div>
          </Column>
          {/* Right: Add form and guidelines */}
          <Column lg={4} md={4} sm={12} style={{ minWidth: 320, maxWidth: '100%', flex: '0 0 320px', display: 'flex', flexDirection: 'column', justifyContent: 'flex-start' }}>
            <div style={{ background: '#23272f', borderRadius: 12, padding: '1.5rem', marginBottom: 24 }}>
              <h6 style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 600, marginBottom: 16 }}><Add size={20} /> Add Team Member</h6>
              <form onSubmit={handleAdd} style={{ background: '#23272f', color: '#fff' }}>
                <TextInput id="name" labelText="Name" value={addForm.name} onChange={e => setAddForm(f => ({ ...f, name: e.target.value }))} required style={inputStyle} />
                <Dropdown
                  id="technology"
                  titleText="Technology"
                  label="Select Technology"
                  items={TECHNOLOGIES}
                  selectedItem={addForm.technology || null}
                  onChange={({ selectedItem }) => setAddForm(f => ({ ...f, technology: selectedItem }))}
                  required
                  style={{ ...inputStyle, marginBottom: 16 }}
                />
                <Dropdown
                  id="band"
                  titleText="Band"
                  label="Select Band"
                  items={BANDS}
                  selectedItem={addForm.band || null}
                  onChange={({ selectedItem }) => setAddForm(f => ({ ...f, band: selectedItem }))}
                  required
                  style={{ ...inputStyle, marginBottom: 16 }}
                />
                <TextInput id="cost_per_hour" labelText="Cost per Hour" type="number" value={addForm.cost_per_hour} onChange={e => setAddForm(f => ({ ...f, cost_per_hour: e.target.value }))} required style={inputStyle} min={0} step={0.01} />
                <Button kind="success" type="submit" renderIcon={Add} style={{ marginTop: 8, width: '100%' }}>Add Member</Button>
                {addStatus && <InlineNotification kind={addStatus.success ? 'success' : 'error'} title={addStatus.message} lowContrast style={{ marginTop: '1rem' }} />}
              </form>
            </div>
            {guidelinesCard}
          </Column>
        </Row>
      </Grid>
    </div>
  );
};

export default TeamMembersManagePage; 