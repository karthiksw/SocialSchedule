// @ts-nocheck
import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Theme, Button } from '@carbon/react';
import { AppProvider } from './store/AppContext';
import MainLayout from './layouts/MainLayout';
import HomePage from './pages/HomePage';
import TeamsPage from './pages/TeamsPage';
import MetricsPage from './pages/MetricsPage';
import './App.css';
import TestGridPage from './pages/TestGridPage';
import TeamMembersManagePage from './features/teams/TeamMembersManagePage';

// Import pages (these will be created in the next phases)
// import MetricsPage from './pages/MetricsPage';
// import InsightsPage from './pages/InsightsPage';
// import TeamsPage from './pages/TeamsPage';
// import BatchJobsPage from './pages/BatchJobsPage';

// Placeholder components for now
const InsightsPage = () => (
  <div className="container">
    <h1>Performance Insights</h1>
    <p>Insights page content will be implemented in Phase 4</p>
  </div>
);

const BatchJobsPage = () => (
  <div className="container">
    <h1>Batch Jobs</h1>
    <p>Batch jobs page content will be implemented in Phase 4</p>
  </div>
);

function App() {
  return (
    <Theme theme="g100">
      <AppProvider>
        <Router>
          <Routes>
            <Route path="/" element={<MainLayout />}>
              {/* Home page - shows team selection and dashboard (matches original HTML) */}
              <Route index element={<HomePage />} />
              
              {/* Main application routes */}
              <Route path="metrics" element={<MetricsPage />} />
              <Route path="insights" element={<InsightsPage />} />
              <Route path="teams" element={<TeamsPage />} />
              <Route path="teams/:teamId/members" element={<TeamMembersManagePage />} />
              <Route path="batch-jobs" element={<BatchJobsPage />} />
              <Route path="test-grid" element={<TestGridPage />} />
              
              {/* Catch all route - redirect to home */}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </Router>
      </AppProvider>
    </Theme>
  );
}

export default App;
