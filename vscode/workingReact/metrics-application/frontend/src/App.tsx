// @ts-nocheck
import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AppProvider } from './store/AppContext';
import MainLayout from './layouts/MainLayout';
import TeamsPage from './pages/TeamsPage';
import MetricsPage from './pages/MetricsPage';
import './App.css';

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
    <AppProvider>
      <Router>
        <Routes>
          <Route path="/" element={<MainLayout />}>
            {/* Redirect root to metrics */}
            <Route index element={<Navigate to="/metrics" replace />} />
            
            {/* Main application routes */}
            <Route path="metrics" element={<MetricsPage />} />
            <Route path="insights" element={<InsightsPage />} />
            <Route path="teams" element={<TeamsPage />} />
            <Route path="batch-jobs" element={<BatchJobsPage />} />
            
            {/* Catch all route - redirect to metrics */}
            <Route path="*" element={<Navigate to="/metrics" replace />} />
          </Route>
        </Routes>
      </Router>
    </AppProvider>
  );
}

export default App;
