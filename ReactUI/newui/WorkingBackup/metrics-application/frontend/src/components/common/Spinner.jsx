import React from 'react';
import { Loading } from '@carbon/react';

const Spinner = ({ message = 'Loading...' }) => (
  <div style={{ 
    display: 'flex', 
    flexDirection: 'column',
    justifyContent: 'center', 
    alignItems: 'center', 
    padding: '2rem',
    gap: '1rem'
  }}>
    <Loading description={message} />
  </div>
);

export default Spinner; 