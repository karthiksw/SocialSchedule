import axios from 'axios';

// Base API configuration - using Vite's import.meta.env instead of process.env
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Metrics API service
export const metricsApi = {
  // Fetch team metrics
  getTeamMetrics: async (teamId, dateRange = 30) => {
    try {
      const response = await api.get(`/metrics/${teamId}?days=${dateRange}`);
      return response.data;
    } catch (error) {
      console.error('Error fetching team metrics:', error);
      throw error;
    }
  },

  // Fetch metrics summary
  getMetricsSummary: async (teamId) => {
    try {
      const response = await api.get(`/api/metrics/summary/${teamId}`);
      return response.data;
    } catch (error) {
      console.error('Error fetching metrics summary:', error);
      throw error;
    }
  },

  // Fetch GitHub metrics specifically
  getGitHubMetrics: async (teamId, dateRange = 30) => {
    try {
      const response = await api.get(`/api/metrics/${teamId}/github?days=${dateRange}`);
      return response.data;
    } catch (error) {
      console.error('Error fetching GitHub metrics:', error);
      throw error;
    }
  },

  // Fetch Jira metrics specifically
  getJiraMetrics: async (teamId, dateRange = 30) => {
    try {
      const response = await api.get(`/api/metrics/${teamId}/jira?days=${dateRange}`);
      return response.data;
    } catch (error) {
      console.error('Error fetching Jira metrics:', error);
      throw error;
    }
  },

  // Fetch SonarQube metrics specifically
  getSonarMetrics: async (teamId, dateRange = 30) => {
    try {
      const response = await api.get(`/api/metrics/${teamId}/sonar?days=${dateRange}`);
      return response.data;
    } catch (error) {
      console.error('Error fetching SonarQube metrics:', error);
      throw error;
    }
  },

  // Refresh data for a team
  refreshTeamData: async (teamId) => {
    try {
      const response = await api.post(`/refresh-data/${teamId}`);
      return response.data;
    } catch (error) {
      console.error('Error refreshing team data:', error);
      throw error;
    }
  },
};

export default metricsApi; 