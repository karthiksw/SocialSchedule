import React from 'react';
import { Tile } from '@carbon/react';

const Card = ({ title, value, icon, className = '', children }) => (
  <Tile className={className}>
    <div style={{ display: 'flex', alignItems: 'center' }}>
      {icon && <span style={{ marginRight: '1rem', fontSize: '1.5rem' }}>{icon}</span>}
      <div>
        <h6 style={{ margin: '0 0 0.25rem 0', fontSize: '0.875rem', color: '#6f6f6f' }}>{title}</h6>
        <h3 style={{ margin: '0 0 0.5rem 0', fontSize: '1.5rem', fontWeight: '600' }}>{value}</h3>
        {children}
      </div>
    </div>
  </Tile>
);

export default Card; 