import React from 'react';

const Card = ({ title, value, icon, className = '', children }) => (
  <div className={`card shadow-sm mb-3 ${className}`}>
    <div className="card-body d-flex align-items-center">
      {icon && <span className="me-3 fs-2">{icon}</span>}
      <div>
        <h6 className="card-title mb-1">{title}</h6>
        <h3 className="card-text mb-0">{value}</h3>
        {children}
      </div>
    </div>
  </div>
);

export default Card; 