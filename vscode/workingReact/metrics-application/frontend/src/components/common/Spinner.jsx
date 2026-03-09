import React from 'react';

const Spinner = ({ message = 'Loading...' }) => (
  <div className="d-flex flex-column align-items-center justify-content-center py-5">
    <div className="spinner-border text-primary mb-2" role="status">
      <span className="visually-hidden">{message}</span>
    </div>
    <div>{message}</div>
  </div>
);

export default Spinner; 