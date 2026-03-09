// Use relative paths to avoid CORS issues - the requests will be proxied to the backend
const API_BASE_URL = '';

const teamsApi = {
  // Health check to verify backend connectivity
  async healthCheck() {
    try {
      const response = await fetch(`${API_BASE_URL}/health`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (response.ok) {
        return { success: true, data: await response.json() };
      } else {
        return { success: false, error: `HTTP ${response.status}: ${response.statusText}` };
      }
    } catch (error) {
      return { success: false, error: error.message };
    }
  },

  // Get teams using the existing /teams route with Accept header
  async getTeams() {
    try {
      const response = await fetch(`${API_BASE_URL}/teams`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        credentials: 'include',
      });
      
      if (response.ok) {
        const data = await response.json();
        return { success: true, teams: data.teams || data };
      } else {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
    } catch (error) {
      throw error;
    }
  },

  // Get teams using query parameter approach (fallback)
  async getTeamsWithQuery() {
    try {
      const response = await fetch(`${API_BASE_URL}/teams?format=json`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        credentials: 'include',
      });
      
      if (response.ok) {
        const data = await response.json();
        return { success: true, teams: data.teams || data };
      } else {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
    } catch (error) {
      throw error;
    }
  },

  // Get team by ID - using the existing /teams/<id>/edit route with Accept header
  async getTeam(teamId) {
    try {
      const response = await fetch(`${API_BASE_URL}/teams/${teamId}/edit`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        credentials: 'include',
      });
      
      if (response.ok) {
        try {
          const data = await response.json();
          return { success: true, team: data.team || data };
        } catch (e) {
          return { success: false, error: 'Invalid JSON response from backend.' };
        }
      } else {
        // Try to parse error JSON, fallback to status text
        let errorMsg = `HTTP ${response.status}: ${response.statusText}`;
        try {
          const errData = await response.json();
          if (errData && errData.message) errorMsg = errData.message;
        } catch {}
        return { success: false, error: errorMsg };
      }
    } catch (error) {
      return { success: false, error: error.message };
    }
  },

  // Create new team - using the existing /teams/create route
  async createTeam(teamData) {
    try {
      // Convert JSON data to FormData for the existing route
      const formData = new FormData();
      formData.append('name', teamData.name);
      
      const response = await fetch(`${API_BASE_URL}/teams/create`, {
        method: 'POST',
        headers: {
          'Accept': 'application/json',
        },
        credentials: 'include',
        body: formData,
      });
      
      if (response.ok) {
        const data = await response.json();
        return { success: true, team: data.team || data };
      } else {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.message || `HTTP ${response.status}: ${response.statusText}`);
      }
    } catch (error) {
      throw error;
    }
  },

  // Update team - using the existing /teams/<id>/update route
  async updateTeam(teamId, teamData) {
    try {
      // Convert JSON data to FormData for the existing route
      const formData = new FormData();
      formData.append('name', teamData.name);
      
      const response = await fetch(`${API_BASE_URL}/teams/${teamId}/update`, {
        method: 'POST',
        headers: {
          'Accept': 'application/json',
        },
        credentials: 'include',
        body: formData,
      });
      
      if (response.ok) {
        const data = await response.json();
        return { success: true, team: data.team || data };
      } else {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.message || `HTTP ${response.status}: ${response.statusText}`);
      }
    } catch (error) {
      throw error;
    }
  },

  // Delete team - using the existing /teams/<id>/delete route
  async deleteTeam(teamId) {
    try {
      const response = await fetch(`${API_BASE_URL}/teams/${teamId}/delete`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        credentials: 'include',
      });
      
      if (response.ok) {
        return { success: true };
      } else {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.message || `HTTP ${response.status}: ${response.statusText}`);
      }
    } catch (error) {
      throw error;
    }
  },
};

export { teamsApi };
 