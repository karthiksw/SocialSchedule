import React, { useState } from 'react';
import { Tile, Button } from '@carbon/react';
import { User, Grid as GridIcon, List } from '@carbon/icons-react';

const ActiveContributors = ({ contributors = [], minHeight = 300 }) => {
  const [viewMode, setViewMode] = useState('grid'); // 'grid' or 'list'

  const formatContributorName = (name) => {
    return name.includes('@') ? name.split('@')[0] : name;
  };

  const renderGridView = () => (
    <div style={{ 
      height: '200px', 
      overflowY: 'auto',
      padding: '0.5rem'
    }}>
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(2, 1fr)',
        gap: '0.5rem'
      }}>
        {contributors.map((contributor, idx) => (
          <div key={idx} style={{
            backgroundColor: '#6c757d',
            color: 'white',
            padding: '0.5rem',
            borderRadius: '4px',
            fontSize: '0.875rem',
            textAlign: 'center',
            border: '1px solid #6c757d',
            transition: 'all 0.2s',
            cursor: 'pointer',
            fontWeight: '500',
            textShadow: 'none'
          }}
          onMouseEnter={(e) => {
            e.target.style.backgroundColor = '#5a6268';
            e.target.style.transform = 'translateY(-1px)';
          }}
          onMouseLeave={(e) => {
            e.target.style.backgroundColor = '#6c757d';
            e.target.style.transform = 'translateY(0)';
          }}
          >
            {formatContributorName(contributor)}
          </div>
        ))}
      </div>
    </div>
  );

  const renderListView = () => (
    <div style={{ 
      height: '200px', 
      overflowY: 'auto',
      padding: '0.5rem'
    }}>
      {contributors.map((contributor, idx) => (
        <div key={idx} style={{
          display: 'flex',
          alignItems: 'center',
          padding: '0.75rem',
          borderBottom: '1px solid #393939',
          backgroundColor: '#23272f',
          color: '#fff',
          transition: 'background-color 0.2s, color 0.2s'
        }}
        onMouseEnter={e => {
          e.currentTarget.style.backgroundColor = '#393939';
          e.currentTarget.style.color = '#fff';
        }}
        onMouseLeave={e => {
          e.currentTarget.style.backgroundColor = '#23272f';
          e.currentTarget.style.color = '#fff';
        }}
        >
          <div style={{
            backgroundColor: '#6c757d',
            borderRadius: '50%',
            width: '32px',
            height: '32px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            marginRight: '0.75rem',
            flexShrink: 0
          }}>
            <User size={16} style={{ color: 'white' }} />
          </div>
          <div style={{ flex: 1 }}>
            <div style={{ 
              fontWeight: 500, 
              fontSize: '0.875rem',
              color: '#fff'
            }}>
              {formatContributorName(contributor)}
            </div>
            <small style={{ color: '#b0b0b0' }}>Active Developer</small>
          </div>
        </div>
      ))}
    </div>
  );

  return (
    <Tile style={{ minHeight, display: 'flex', flexDirection: 'column', height: '100%', background: '#23272f', color: '#fff' }}>
      <div style={{ 
        display: 'flex', 
        justifyContent: 'space-between', 
        alignItems: 'center', 
        padding: '0 1rem',
        backgroundColor: '#23272f',
        borderBottom: 'none',
      }}>
        <div style={{ display: 'flex', alignItems: 'center' }}>
          <User size={20} style={{ marginRight: '0.5rem' }} />
          <h6 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 600, color: '#fff', letterSpacing: '-0.01em' }}>Active Contributors</h6>
        </div>
        
        <div style={{ display: 'flex', gap: '0.25rem' }}>
          <Button
            kind={viewMode === 'grid' ? 'primary' : 'secondary'}
            size="sm"
            onClick={() => setViewMode('grid')}
            renderIcon={GridIcon}
            iconDescription="Grid View"
            hasIconOnly
            style={{ fontSize: '0.75rem', padding: '0.2rem 0.4rem' }}
          />
          <Button
            kind={viewMode === 'list' ? 'primary' : 'secondary'}
            size="sm"
            onClick={() => setViewMode('list')}
            renderIcon={List}
            iconDescription="List View"
            hasIconOnly
            style={{ fontSize: '0.75rem', padding: '0.2rem 0.4rem' }}
          />
        </div>
      </div>
      
      <div style={{ height: '200px', position: 'relative' }}>
        {viewMode === 'grid' ? renderGridView() : renderListView()}
      </div>
    </Tile>
  );
};

export default ActiveContributors; 