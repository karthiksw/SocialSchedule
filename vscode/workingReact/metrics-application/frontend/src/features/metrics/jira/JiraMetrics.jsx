import React from 'react';
import Card from '../../../components/common/Card';

const JiraMetrics = ({ data }) => {
  return (
    <div>
      <h3>Jira Metrics</h3>
      <div className="row mb-3">
        <div className="col-md-4">
          <Card title="Total Issues" value={data?.totalIssues ?? '-'} icon={<i className="bi bi-kanban" />} />
        </div>
        <div className="col-md-4">
          <Card title="Completed Sprints" value={data?.completedSprints ?? '-'} icon={<i className="bi bi-flag" />} />
        </div>
        <div className="col-md-4">
          <Card title="Story Points" value={data?.storyPoints ?? '-'} icon={<i className="bi bi-graph-up" />} />
        </div>
      </div>
      {/* TODO: Add charts and sprint metrics table */}
      <p>Charts and sprint metrics table will go here.</p>
    </div>
  );
};

export default JiraMetrics; 