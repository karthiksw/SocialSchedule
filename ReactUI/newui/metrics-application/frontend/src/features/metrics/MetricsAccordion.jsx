import React from 'react';
import { Accordion, AccordionItem, Tag } from '@carbon/react';
import { LogoGithub, Application, Checkmark } from '@carbon/icons-react';
import GithubMetrics from './github/GithubMetrics';
import JiraMetrics from './jira/JiraMetrics';
import SonarMetrics from './sonar/SonarMetrics';

const MetricsAccordion = ({ metricsData }) => {
  return (
    <Accordion>
      {/* GitHub Metrics Panel */}
      <AccordionItem title={
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <LogoGithub size={20} />
          <strong>GitHub Metrics</strong>
          <Tag type="blue">Code Quality & Collaboration</Tag>
        </div>
      }>
        <GithubMetrics data={metricsData?.github} />
      </AccordionItem>
      
      {/* Jira Metrics Panel */}
      <AccordionItem title={
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Application size={20} />
          <strong>Jira Metrics</strong>
          <Tag type="cyan">Agile Delivery</Tag>
        </div>
      }>
        <JiraMetrics data={metricsData?.jira} />
      </AccordionItem>
      
      {/* SonarQube Metrics Panel */}
      <AccordionItem title={
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Checkmark size={20} />
          <strong>SonarQube Metrics</strong>
          <Tag type="green">Code Health</Tag>
        </div>
      }>
        <SonarMetrics data={metricsData?.sonar} />
      </AccordionItem>
    </Accordion>
  );
};

export default MetricsAccordion; 