import axios from 'axios';

// Use relative paths to avoid CORS issues - the requests will be proxied to the backend
const API_BASE_URL = '';

// Create axios instance with default config
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true, // Include cookies for session management
});

// Add request interceptor to include auth headers if needed
apiClient.interceptors.request.use(
  (config) => {
    // Add any authentication headers here if needed
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Add response interceptor for error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error);
    return Promise.reject(error);
  }
);

// Metrics API service
export const metricsApi = {
  // Health check
  healthCheck: async () => {
    try {
      const response = await apiClient.get('/health');
      return { success: true, data: response.data };
    } catch (error) {
      return { 
        success: false, 
        error: error.response?.data?.message || error.message 
      };
    }
  },

  // Get all metrics data for the selected team
  getAllMetrics: async (dateRange = 30) => {
    try {
      const response = await apiClient.get(`/metrics/data`, {
        params: { days: dateRange }
      });
      return { success: true, data: response.data };
    } catch (error) {
      return { 
        success: false, 
        error: error.response?.data?.message || error.message 
      };
    }
  },

  // Get GitHub metrics for a team
  getGitHubMetrics: async (teamId, dateRange = 30) => {
    try {
      const response = await apiClient.get(`/api/metrics/${teamId}`, {
        params: { days: dateRange, source: 'github' }
      });
      return { success: true, data: response.data };
    } catch (error) {
      return { 
        success: false, 
        error: error.response?.data?.message || error.message 
      };
    }
  },

  // Get Jira metrics for a team
  getJiraMetrics: async (teamId, dateRange = 30) => {
    try {
      const response = await apiClient.get(`/api/metrics/${teamId}`, {
        params: { days: dateRange, source: 'jira' }
      });
      return { success: true, data: response.data };
    } catch (error) {
      return { 
        success: false, 
        error: error.response?.data?.message || error.message 
      };
    }
  },

  // Get SonarQube metrics for a team
  getSonarMetrics: async (teamId, dateRange = 30) => {
    try {
      const response = await apiClient.get(`/api/metrics/${teamId}`, {
        params: { days: dateRange, source: 'sonar' }
      });
      return { success: true, data: response.data };
    } catch (error) {
      return { 
        success: false, 
        error: error.response?.data?.message || error.message 
      };
    }
  },

  // Get repository metrics for a team
  getRepositoryMetrics: async (teamId, dateRange = 30) => {
    try {
      const response = await apiClient.get(`/api/repository-metrics/${teamId}`, {
        params: { days: dateRange }
      });
      return { success: true, data: response.data };
    } catch (error) {
      return { 
        success: false, 
        error: error.response?.data?.message || error.message 
      };
    }
  },

  // Refresh metrics data
  refreshMetrics: async (teamId, dateRange = 30) => {
    try {
      const formData = new FormData();
      formData.append('days', dateRange);
      
      const response = await apiClient.post(`/refresh-data/${teamId}`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      return { success: true, data: response.data };
    } catch (error) {
      return { 
        success: false, 
        error: error.response?.data?.message || error.message 
      };
    }
  },

  // Get metrics summary
  getMetricsSummary: async (teamId, dateRange = 30) => {
    try {
      const response = await apiClient.get(`/api/metrics/summary/${teamId}`, {
        params: { days: dateRange }
      });
      return { success: true, data: response.data };
    } catch (error) {
      return { 
        success: false, 
        error: error.response?.data?.message || error.message 
      };
    }
  }
};

export default metricsApi; 