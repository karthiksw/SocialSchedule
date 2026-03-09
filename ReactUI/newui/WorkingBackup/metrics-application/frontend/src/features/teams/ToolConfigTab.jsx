import React, { useState, useEffect } from 'react';
import { Grid, Row, Column, Tile, TextInput, PasswordInput, Button, InlineNotification } from '@carbon/react';
import { Settings, Security, Wifi, CheckmarkFilled, LogoGithub } from '@carbon/icons-react';

// Custom SVG for Jira (Kanban board icon)
const JiraIcon = () => (
  <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
    <rect x="3" y="5" width="18" height="3" rx="1" fill="#24a148" />
    <rect x="3" y="10.5" width="12" height="3" rx="1" fill="#24a148" />
    <rect x="3" y="16" width="6" height="3" rx="1" fill="#24a148" />
  </svg>
);

const initialStatus = { github: null, jira: null, sonar: null };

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

const helpTextStyle = {
  fontSize: '0.95rem',
  color: '#b0b0b0',
  marginBottom: '0.5rem'
};

const codeStyle = {
  color: '#ee5396',
  fontWeight: 600
};

const ToolConfigTab = ({ configs }) => {
  const [github, setGithub] = useState({ url: '', token: '' });
  const [jira, setJira] = useState({ url: '', username: '', token: '' });
  const [sonar, setSonar] = useState({ url: '', projectKey: '', token: '' });
  const [status, setStatus] = useState(initialStatus);
  const [saveStatus, setSaveStatus] = useState(null);
  const [testLoading, setTestLoading] = useState(false);
  const [errors, setErrors] = useState({});

  useEffect(() => {
    if (configs) {
      setGithub({
        url: configs.github?.url || '',
        token: configs.github?.api_token || ''
      });
      setJira({
        url: configs.jira?.url || '',
        username: configs.jira?.username || '',
        token: configs.jira?.api_token || ''
      });
      setSonar({
        url: configs.sonar?.url || '',
        projectKey: configs.sonar?.project_key || '',
        token: configs.sonar?.api_token || ''
      });
    }
  }, [configs]);

  const validate = () => {
    const errs = {};
    if (!github.url) {
      errs.githubUrl = 'GitHub URL is required.';
    } else if (!/^https:\/\/(github\.ibm\.com|github\.com)\/[\w-]+/.test(github.url)) {
      errs.githubUrl = 'GitHub URL must include organization. Example: https://github.ibm.com/YOUR_ORG';
    }
    if (!github.token) errs.githubToken = 'GitHub token is required.';
    return errs;
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaveStatus(null);
    setStatus(initialStatus);
    const errs = validate();
    setErrors(errs);
    if (Object.keys(errs).length > 0) return;
    try {
      const formData = new FormData();
      formData.append('github_url', github.url);
      formData.append('github_token', github.token);
      formData.append('jira_url', jira.url);
      formData.append('jira_username', jira.username);
      formData.append('jira_token', jira.token);
      formData.append('sonar_url', sonar.url);
      formData.append('sonar_project_key', sonar.projectKey);
      formData.append('sonar_token', sonar.token);
      setSaveStatus({ loading: true });
      const res = await fetch('/save_configurations', {
        method: 'POST',
        credentials: 'include',
        body: formData
      });
      if (res.ok) {
        setSaveStatus({ success: true, message: 'Configurations saved!' });
      } else {
        setSaveStatus({ success: false, message: 'Failed to save configurations' });
      }
    } catch (e) {
      setSaveStatus({ success: false, message: e.message });
    }
  };

  const handleTest = async () => {
    setTestLoading(true);
    setStatus(initialStatus);
    setSaveStatus(null);
    try {
      const formData = new FormData();
      formData.append('github_url', github.url);
      formData.append('github_token', github.token);
      formData.append('jira_url', jira.url);
      formData.append('jira_username', jira.username);
      formData.append('jira_token', jira.token);
      formData.append('sonar_url', sonar.url);
      formData.append('sonar_project_key', sonar.projectKey);
      formData.append('sonar_token', sonar.token);
      const res = await fetch('/test-connections', {
        method: 'POST',
        credentials: 'include',
        body: formData
      });
      if (res.ok) {
        const data = await res.json();
        setStatus({
          github: data.github ? { success: data.github.status === 'success', message: data.github.message, details: data.github.details } : null,
          jira: data.jira ? { success: data.jira.status === 'success', message: data.jira.message, details: data.jira.details } : null,
          sonar: data.sonar ? { success: data.sonar.status === 'success', message: data.sonar.message, details: data.sonar.details } : null
        });
      } else {
        setSaveStatus({ success: false, message: 'Failed to test connections' });
      }
    } catch (e) {
      setSaveStatus({ success: false, message: e.message });
    } finally {
      setTestLoading(false);
    }
  };

  return (
    <form onSubmit={handleSave}>
      <Grid fullWidth condensed className="team-config-grid">
        <Row style={{ display: 'flex', alignItems: 'stretch', minHeight: 0 }}>
          <Column lg={4} md={4} sm={12} style={{ minWidth: 0, flex: '1 1 0', display: 'flex' }}>
            <Tile style={{ display: 'flex', flexDirection: 'column', flex: '1 1 auto', minHeight: 0, borderRadius: '12px', background: '#23272f', boxShadow: '0 2px 8px rgba(0,0,0,0.08)', padding: 0 }}>
              <div style={{ background: '#0f62fe', color: 'white', borderTopLeftRadius: '12px', borderTopRightRadius: '12px', padding: '0.75rem 1rem', display: 'flex', alignItems: 'center', gap: '0.5rem', flexShrink: 0 }}>
                <LogoGithub size={22} />
                <span style={{ fontWeight: 600 }}>GitHub</span>
              </div>
              <div style={{ padding: '1rem', display: 'flex', flexDirection: 'column', flex: '1 1 auto', minHeight: 0 }}>
                <TextInput
                  id="github-url"
                  labelText={<span>GitHub URL <span style={{ color: '#da1e28' }}>*</span></span>}
                  placeholder="https://github.ibm.com/YOUR_ORGANIZATION"
                  value={github.url}
                  onChange={e => setGithub({ ...github, url: e.target.value })}
                  required
                  invalid={!!errors.githubUrl}
                  invalidText={errors.githubUrl}
                  style={inputStyle}
                />
                <PasswordInput
                  id="github-token"
                  labelText={<span>Access Token <span style={{ color: '#da1e28' }}>*</span></span>}
                  placeholder="ghp_xxxxxxxxxxxxxxxxxxxx"
                  value={github.token}
                  onChange={e => setGithub({ ...github, token: e.target.value })}
                  required
                  invalid={!!errors.githubToken}
                  invalidText={errors.githubToken}
                  style={inputStyle}
                />
                <div style={{ ...helpTextStyle, flex: '1 1 auto' }}>
                  <strong>Required:</strong> Complete URL with organization<br />
                  <strong>Examples:</strong> <br />
                  • Enterprise: <code style={codeStyle}>https://github.ibm.com/YOUR_ORG</code><br />
                  • Public: <code style={codeStyle}>https://github.com/YOUR_ORG</code><br />
                  <br />
                  <strong>How to generate:</strong><br />
                  1. Go to GitHub Settings &gt; Developer settings<br />
                  2. Select "Personal access tokens"<br />
                  3. Generate token with repo permissions
                </div>
                <div style={{ minHeight: 32, flexShrink: 0 }}>
                  {status.github && (
                    <InlineNotification
                      kind={status.github.success ? 'success' : 'error'}
                      title={status.github.message}
                      subtitle={status.github.details || ''}
                      lowContrast
                      style={{ marginTop: '0.5rem' }}
                    />
                  )}
                </div>
              </div>
            </Tile>
          </Column>
          <Column lg={4} md={4} sm={12} style={{ minWidth: 0, flex: '1 1 0', display: 'flex' }}>
            <Tile style={{ display: 'flex', flexDirection: 'column', flex: '1 1 auto', minHeight: 0, borderRadius: '12px', background: '#23272f', boxShadow: '0 2px 8px rgba(0,0,0,0.08)', padding: 0 }}>
              <div style={{ background: '#24a148', color: 'white', borderTopLeftRadius: '12px', borderTopRightRadius: '12px', padding: '0.75rem 1rem', display: 'flex', alignItems: 'center', gap: '0.5rem', flexShrink: 0 }}>
                <JiraIcon />
                <span style={{ fontWeight: 600 }}>Jira</span>
              </div>
              <div style={{ padding: '1rem', display: 'flex', flexDirection: 'column', flex: '1 1 auto', minHeight: 0 }}>
                <TextInput
                  id="jira-url"
                  labelText="Jira URL"
                  placeholder="https://your-company.atlassian.net"
                  value={jira.url}
                  onChange={e => setJira({ ...jira, url: e.target.value })}
                  style={inputStyle}
                />
                <TextInput
                  id="jira-username"
                  labelText="Username"
                  placeholder="Your Jira username or email"
                  value={jira.username}
                  onChange={e => setJira({ ...jira, username: e.target.value })}
                  style={inputStyle}
                />
                <PasswordInput
                  id="jira-token"
                  labelText="API Token"
                  placeholder="ATxxxxxxxxxxxxxxxxxxxxxx"
                  value={jira.token}
                  onChange={e => setJira({ ...jira, token: e.target.value })}
                  style={inputStyle}
                />
                <div style={{ ...helpTextStyle, flex: '1 1 auto' }}>
                  <strong>Format:</strong> Complete Jira instance URL<br />
                  <strong>Examples:</strong> <br />
                  • Cloud: <code style={codeStyle}>https://company.atlassian.net</code><br />
                  • Server: <code style={codeStyle}>https://jira.company.com</code><br />
                  <br />
                  <strong>How to generate:</strong><br />
                  1. Go to Atlassian Account Settings<br />
                  2. Select "Security" &gt; "API tokens"<br />
                  3. Create and label new token
                </div>
                <div style={{ minHeight: 32, flexShrink: 0 }}>
                  {status.jira && (
                    <InlineNotification
                      kind={status.jira.success ? 'success' : 'error'}
                      title={status.jira.message}
                      subtitle={status.jira.details || ''}
                      lowContrast
                      style={{ marginTop: '0.5rem' }}
                    />
                  )}
                </div>
              </div>
            </Tile>
          </Column>
          <Column lg={4} md={4} sm={12} style={{ minWidth: 0, flex: '1 1 0', display: 'flex' }}>
            <Tile style={{ display: 'flex', flexDirection: 'column', flex: '1 1 auto', minHeight: 0, borderRadius: '12px', background: '#23272f', boxShadow: '0 2px 8px rgba(0,0,0,0.08)', padding: 0 }}>
              <div style={{ background: '#f1c21b', color: '#393939', borderTopLeftRadius: '12px', borderTopRightRadius: '12px', padding: '0.75rem 1rem', display: 'flex', alignItems: 'center', gap: '0.5rem', flexShrink: 0 }}>
                <Security size={22} />
                <span style={{ fontWeight: 600 }}>SonarQube</span>
              </div>
              <div style={{ padding: '1rem', display: 'flex', flexDirection: 'column', flex: '1 1 auto', minHeight: 0 }}>
                <TextInput
                  id="sonar-url"
                  labelText="SonarQube URL"
                  placeholder="https://sonar.your-company.com"
                  value={sonar.url}
                  onChange={e => setSonar({ ...sonar, url: e.target.value })}
                  style={inputStyle}
                />
                <TextInput
                  id="sonar-project-key"
                  labelText="Project Key"
                  placeholder="your-project-key"
                  value={sonar.projectKey}
                  onChange={e => setSonar({ ...sonar, projectKey: e.target.value })}
                  style={inputStyle}
                />
                <PasswordInput
                  id="sonar-token"
                  labelText="User Token"
                  placeholder="squ_xxxxxxxxxxxxxxxxxxxxxxxx"
                  value={sonar.token}
                  onChange={e => setSonar({ ...sonar, token: e.target.value })}
                  style={inputStyle}
                />
                <div style={{ ...helpTextStyle, flex: '1 1 auto' }}>
                  <strong>Format:</strong> Complete SonarQube server URL<br />
                  <strong>Examples:</strong> <br />
                  • Cloud: <code style={codeStyle}>https://sonarcloud.io</code><br />
                  • Server: <code style={codeStyle}>https://sonar.company.com</code><br />
                  <br />
                  <strong>How to generate:</strong><br />
                  1. Go to SonarQube User Account<br />
                  2. Select "Security" &gt; "Tokens"<br />
                  3. Generate new user token
                </div>
                <div style={{ minHeight: 32, flexShrink: 0 }}>
                  {status.sonar && (
                    <InlineNotification
                      kind={status.sonar.success ? 'success' : 'error'}
                      title={status.sonar.message}
                      subtitle={status.sonar.details || ''}
                      lowContrast
                      style={{ marginTop: '0.5rem' }}
                    />
                  )}
                </div>
              </div>
            </Tile>
          </Column>
        </Row>
      </Grid>
      <div style={{ display: 'flex', gap: '1rem', marginTop: '2rem', justifyContent: 'flex-end' }}>
        <Button kind="primary" renderIcon={CheckmarkFilled} type="submit" disabled={saveStatus?.loading}>
          {saveStatus?.loading ? 'Saving...' : 'Save Tool Configurations'}
        </Button>
        <Button kind="secondary" renderIcon={Wifi} type="button" onClick={handleTest} disabled={testLoading}>
          {testLoading ? 'Testing...' : 'Test Connections'}
        </Button>
    </div>
      {saveStatus && !saveStatus.loading && (
        <InlineNotification kind={saveStatus.success ? 'success' : 'error'} title={saveStatus.message} lowContrast style={{ marginTop: '1rem' }} />
      )}
    </form>
  );
};

export default ToolConfigTab; 