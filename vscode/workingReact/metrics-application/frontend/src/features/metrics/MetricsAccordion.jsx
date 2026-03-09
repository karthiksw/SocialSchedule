import React from 'react';
import GithubMetrics from './github/GithubMetrics';
import JiraMetrics from './jira/JiraMetrics';
import SonarMetrics from './sonar/SonarMetrics';

const MetricsAccordion = ({ metricsData }) => {
  return (
    <div className="accordion" id="metricsAccordion">
      {/* GitHub Metrics Panel */}
      <div className="accordion-item">
        <h2 className="accordion-header" id="githubHeading">
          <button className="accordion-button" type="button" data-bs-toggle="collapse" data-bs-target="#githubCollapse" aria-expanded="true" aria-controls="githubCollapse">
            <i className="bi bi-github me-2"></i>
            <strong>GitHub Metrics</strong>
            <span className="badge bg-primary ms-2">Code Quality & Collaboration</span>
          </button>
        </h2>
        <div id="githubCollapse" className="accordion-collapse collapse show" aria-labelledby="githubHeading" data-bs-parent="#metricsAccordion">
          <div className="accordion-body">
            <GithubMetrics data={metricsData?.github} />
          </div>
        </div>
      </div>
      {/* Jira Metrics Panel */}
      <div className="accordion-item">
        <h2 className="accordion-header" id="jiraHeading">
          <button className="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#jiraCollapse" aria-expanded="false" aria-controls="jiraCollapse">
            <i className="bi bi-kanban me-2"></i>
            <strong>Jira Metrics</strong>
            <span className="badge bg-info ms-2">Agile Delivery</span>
          </button>
        </h2>
        <div id="jiraCollapse" className="accordion-collapse collapse" aria-labelledby="jiraHeading" data-bs-parent="#metricsAccordion">
          <div className="accordion-body">
            <JiraMetrics data={metricsData?.jira} />
          </div>
        </div>
      </div>
      {/* SonarQube Metrics Panel */}
      <div className="accordion-item">
        <h2 className="accordion-header" id="sonarHeading">
          <button className="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#sonarCollapse" aria-expanded="false" aria-controls="sonarCollapse">
            <i className="bi bi-shield-check me-2"></i>
            <strong>SonarQube Metrics</strong>
            <span className="badge bg-success ms-2">Code Health</span>
          </button>
        </h2>
        <div id="sonarCollapse" className="accordion-collapse collapse" aria-labelledby="sonarHeading" data-bs-parent="#metricsAccordion">
          <div className="accordion-body">
            <SonarMetrics data={metricsData?.sonar} />
          </div>
        </div>
      </div>
    </div>
  );
};

export default MetricsAccordion; 