import React from 'react';
import { Tile } from '@carbon/react';

export default function TestGrid() {
  return (
    <div style={{
      display: 'flex',
      flexDirection: 'row',
      gap: '1rem',
      width: '100%',
      padding: '1rem'
    }}>
      <div style={{ flex: '1 1 33.333%' }}>
        <Tile>One</Tile>
      </div>
      <div style={{ flex: '1 1 33.333%' }}>
        <Tile>Two</Tile>
      </div>
      <div style={{ flex: '1 1 33.333%' }}>
        <Tile>Three</Tile>
      </div>
    </div>
  );
}