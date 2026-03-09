import React, { useState } from 'react';
import { Grid, Column, Tile, Button, Heading, Select, SelectItem, TextInput, Accordion, AccordionItem, InlineNotification } from '@carbon/react';
import { UserMultiple, Information, Checkmark } from '@carbon/icons-react';

const InsightsPage = () => {
  const [aiModel, setAiModel] = useState('gpt-4o');
  const [apiKey, setApiKey] = useState('');
  const [chatInput, setChatInput] = useState('');
  const [chatHistory, setChatHistory] = useState([]);
  const [insights, setInsights] = useState(null);
  const [loading, setLoading] = useState(false);
  const [notification, setNotification] = useState(null);

  // Handlers (stubbed for now)
  const handleGenerateInsights = () => {
    setLoading(true);
    setNotification({ kind: 'info', title: 'Generating Insights...', subtitle: 'Analyzing team performance data...' });
    setTimeout(() => {
      setInsights('AI-generated insights will appear here.');
      setLoading(false);
      setNotification(null);
    }, 2000);
  };

  const handleSendChat = () => {
    if (!chatInput.trim()) return;
    setChatHistory([...chatHistory, { sender: 'user', text: chatInput }]);
    setChatInput('');
    // Simulate AI response
    setTimeout(() => {
      setChatHistory(h => [...h, { sender: 'ai', text: 'AI response to: ' + chatInput }]);
    }, 1000);
  };

  const handleQuickQuestion = (q) => {
    setChatInput(q);
    handleSendChat();
  };

  return (
    <Grid fullWidth>
      <Column lg={16} md={8} sm={4}>
        {/* Breadcrumb */}
        <div style={{ margin: '1rem 0' }}>
          <span style={{ color: '#0f62fe', cursor: 'pointer' }} onClick={() => window.location.href = '/'}>🏠 Home</span> / <span>AI Insights</span>
        </div>
        {/* Header */}
        <Tile style={{ marginBottom: '2rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <Heading style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <span role="img" aria-label="lightbulb">💡</span> AI Performance Insights
            </Heading>
            <div style={{ color: '#8d8d8d', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <UserMultiple size={20} /> Team: <b>team1</b>
            </div>
          </div>
        </Tile>
        {/* Generate Insights Section */}
        <Tile style={{ marginBottom: '2rem' }}>
          <Heading as="h5" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
            <span role="img" aria-label="robot">🤖</span> AI-Powered Analysis
          </Heading>
          <p style={{ color: '#8d8d8d' }}>
            Get comprehensive performance insights based on your team's metrics, composition, and historical data.
          </p>
          <Button kind="primary" disabled={loading} onClick={handleGenerateInsights}>
            <span role="img" aria-label="lightbulb">💡</span> Generate Performance Insights
          </Button>
          {notification && (
            <InlineNotification
              kind={notification.kind}
              title={notification.title}
              subtitle={notification.subtitle}
              lowContrast
              style={{ marginTop: '1rem' }}
            />
          )}
          {insights && (
            <Tile style={{ marginTop: '1rem', background: '#262626', color: 'white' }}>
              <Heading as="h6" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
                <span role="img" aria-label="brain">🧠</span> AI Performance Analysis
              </Heading>
              <div>{insights}</div>
            </Tile>
          )}
        </Tile>
        {/* Chat Interface */}
        <Tile style={{ marginBottom: '2rem' }}>
          <Heading as="h5" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
            <span role="img" aria-label="chat">💬</span> Ask AI About Your Team
          </Heading>
          <p style={{ color: '#8d8d8d' }}>
            Have specific questions about your team's performance? Chat with our AI assistant for detailed insights.
          </p>
          <div style={{ border: '1px solid #e0e0e0', borderRadius: '8px', height: '300px', overflowY: 'auto', background: '#f4f4f4', marginBottom: '1rem', padding: '1rem' }}>
            {chatHistory.length === 0 ? (
              <div style={{ textAlign: 'center', color: '#8d8d8d', marginTop: '4rem' }}>
                <span style={{ fontSize: '2rem' }}>💬</span>
                <p>Start a conversation to get insights about your team's performance</p>
              </div>
            ) : (
              chatHistory.map((msg, idx) => (
                <div key={idx} style={{ marginBottom: '0.5rem', textAlign: msg.sender === 'user' ? 'right' : 'left' }}>
                  <span style={{ background: msg.sender === 'user' ? '#0f62fe' : '#e0e0e0', color: msg.sender === 'user' ? 'white' : '#161616', borderRadius: '12px', padding: '0.5rem 1rem', display: 'inline-block' }}>{msg.text}</span>
                </div>
              ))
            )}
          </div>
          <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '0.5rem' }}>
            <TextInput
              id="chatInput"
              value={chatInput}
              onChange={e => setChatInput(e.target.value)}
              placeholder="Ask about team performance, metrics, or specific concerns..."
              onKeyDown={e => { if (e.key === 'Enter') handleSendChat(); }}
              style={{ flex: 1 }}
            />
            <Button kind="primary" onClick={handleSendChat}>
              Send
            </Button>
          </div>
          <div style={{ marginTop: '0.5rem' }}>
            <small style={{ color: '#8d8d8d' }}>Quick questions:</small>
            <div style={{ marginTop: '0.5rem', display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
              <Button kind="ghost" size="sm" onClick={() => handleQuickQuestion("What are our team's biggest strengths?")}>Team Strengths</Button>
              <Button kind="ghost" size="sm" onClick={() => handleQuickQuestion('What areas need improvement?')}>Areas for Improvement</Button>
              <Button kind="ghost" size="sm" onClick={() => handleQuickQuestion('How is our code quality?')}>Code Quality</Button>
              <Button kind="ghost" size="sm" onClick={() => handleQuickQuestion('Which developers are most productive?')}>Developer Productivity</Button>
              <Button kind="ghost" size="sm" onClick={() => handleQuickQuestion('What are our velocity trends?')}>Velocity Trends</Button>
            </div>
          </div>
        </Tile>
        {/* AI Model Configuration and How It Works */}
        <Grid fullWidth>
          <Column lg={8} md={8} sm={4}>
            <Tile style={{ marginBottom: '1rem' }}>
              <Heading as="h6" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
                <span role="img" aria-label="gear">⚙️</span> AI Configuration
              </Heading>
              <div style={{ marginBottom: '1rem' }}>
                <label htmlFor="aiModel">AI Model</label>
                <Select id="aiModel" value={aiModel} onChange={e => setAiModel(e.target.value)}>
                  <SelectItem value="gpt-4o" text="GPT-4o (Recommended)" />
                  <SelectItem value="gpt-4" text="GPT-4" />
                  <SelectItem value="gpt-3.5-turbo" text="GPT-3.5 Turbo" />
                </Select>
              </div>
              <div style={{ marginBottom: '1rem' }}>
                <label htmlFor="apiKey">OpenAI API Key</label>
                <TextInput
                  id="apiKey"
                  type="password"
                  value={apiKey}
                  onChange={e => setApiKey(e.target.value)}
                  placeholder="Optional: Override default API key"
                />
                <div style={{ color: '#8d8d8d', fontSize: '0.85rem' }}>Leave blank to use configured API key</div>
              </div>
              <Button kind="ghost" size="sm" style={{ marginTop: '0.5rem' }}>
                <Checkmark size={16} style={{ marginRight: '0.5rem' }} /> Test AI Connection
              </Button>
            </Tile>
          </Column>
          <Column lg={8} md={8} sm={4}>
            <Tile style={{ marginBottom: '1rem' }}>
              <Heading as="h6" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
                <Information size={16} /> How It Works
              </Heading>
              <div style={{ marginBottom: '1rem' }}>
                <ul style={{ paddingLeft: '1.2rem', margin: 0 }}>
                  <li><Checkmark size={16} style={{ color: 'green', marginRight: '0.5rem' }} /> Team composition analysis</li>
                  <li><Checkmark size={16} style={{ color: 'green', marginRight: '0.5rem' }} /> Performance trend identification</li>
                  <li><Checkmark size={16} style={{ color: 'green', marginRight: '0.5rem' }} /> Code quality assessment</li>
                  <li><Checkmark size={16} style={{ color: 'green', marginRight: '0.5rem' }} /> Developer productivity insights</li>
                  <li><Checkmark size={16} style={{ color: 'green', marginRight: '0.5rem' }} /> Risk area identification</li>
                  <li><Checkmark size={16} style={{ color: 'green', marginRight: '0.5rem' }} /> Actionable recommendations</li>
                </ul>
              </div>
              <InlineNotification
                kind="info"
                title="Your data is processed securely and not stored by the AI service."
                lowContrast
              />
            </Tile>
          </Column>
        </Grid>
      </Column>
    </Grid>
  );
};

export default InsightsPage; 