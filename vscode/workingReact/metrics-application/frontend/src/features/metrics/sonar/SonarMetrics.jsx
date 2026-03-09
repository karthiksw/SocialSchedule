import React from 'react';

const SonarMetrics = ({ data }) => {
  return (
    <div className="sonar-metrics">
      <div className="alert alert-info">
        <i className="bi bi-info-circle me-2"></i>
        SonarQube metrics will be implemented here with code quality data, quality gates, and language analysis.
      </div>
      
      <div className="row">
        <div className="col-md-6 mb-3">
          <div className="card">
            <div className="card-header">
              <h6 className="card-title mb-0">Code Quality Overview</h6>
            </div>
            <div className="card-body">
              <p>Sample data will be displayed here</p>
            </div>
          </div>
        </div>
        
        <div className="col-md-6 mb-3">
          <div className="card">
            <div className="card-header">
              <h6 className="card-title mb-0">Quality Gates</h6>
            </div>
            <div className="card-body">
              <p>Quality gate status will be shown here</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SonarMetrics; 