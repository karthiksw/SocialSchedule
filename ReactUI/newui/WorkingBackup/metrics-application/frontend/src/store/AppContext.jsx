import React, { createContext, useContext, useReducer, useEffect } from 'react';

// Initial state
const initialState = {
  selectedTeam: null,
  teams: [],
  loading: false,
  flashMessages: [],
  repositories: [],
  metricsData: null,
  dateRange: 30, // Default to 30 days
  selectedRepositories: [],
  batchJobs: [],
  insights: null,
  chatHistory: []
};

// Action types
export const ACTIONS = {
  SET_LOADING: 'SET_LOADING',
  SET_TEAMS: 'SET_TEAMS',
  SELECT_TEAM: 'SELECT_TEAM',
  SET_REPOSITORIES: 'SET_REPOSITORIES',
  SET_METRICS_DATA: 'SET_METRICS_DATA',
  SET_DATE_RANGE: 'SET_DATE_RANGE',
  SET_SELECTED_REPOSITORIES: 'SET_SELECTED_REPOSITORIES',
  SET_BATCH_JOBS: 'SET_BATCH_JOBS',
  SET_INSIGHTS: 'SET_INSIGHTS',
  ADD_CHAT_MESSAGE: 'ADD_CHAT_MESSAGE',
  ADD_FLASH_MESSAGE: 'ADD_FLASH_MESSAGE',
  REMOVE_FLASH_MESSAGE: 'REMOVE_FLASH_MESSAGE',
  CLEAR_FLASH_MESSAGES: 'CLEAR_FLASH_MESSAGES'
};

// Reducer function
const appReducer = (state, action) => {
  switch (action.type) {
    case ACTIONS.SET_LOADING:
      return {
        ...state,
        loading: action.payload
      };
    
    case ACTIONS.SET_TEAMS:
      return {
        ...state,
        teams: action.payload
      };
    
    case ACTIONS.SELECT_TEAM:
      return {
        ...state,
        selectedTeam: action.payload,
        // Clear related data when team changes
        repositories: [],
        metricsData: null,
        selectedRepositories: [],
        batchJobs: [],
        insights: null,
        chatHistory: []
      };
    
    case ACTIONS.SET_REPOSITORIES:
      return {
        ...state,
        repositories: action.payload
      };
    
    case ACTIONS.SET_METRICS_DATA:
      return {
        ...state,
        metricsData: action.payload
      };
    
    case ACTIONS.SET_DATE_RANGE:
      return {
        ...state,
        dateRange: action.payload
      };
    
    case ACTIONS.SET_SELECTED_REPOSITORIES:
      return {
        ...state,
        selectedRepositories: action.payload
      };
    
    case ACTIONS.SET_BATCH_JOBS:
      return {
        ...state,
        batchJobs: action.payload
      };
    
    case ACTIONS.SET_INSIGHTS:
      return {
        ...state,
        insights: action.payload
      };
    
    case ACTIONS.ADD_CHAT_MESSAGE:
      return {
        ...state,
        chatHistory: [...state.chatHistory, action.payload]
      };
    
    case ACTIONS.ADD_FLASH_MESSAGE:
      const newMessage = {
        id: Date.now(),
        message: action.payload.message,
        type: action.payload.type || 'info'
      };
      return {
        ...state,
        flashMessages: [...state.flashMessages, newMessage]
      };
    
    case ACTIONS.REMOVE_FLASH_MESSAGE:
      return {
        ...state,
        flashMessages: state.flashMessages.filter(msg => msg.id !== action.payload)
      };
    
    case ACTIONS.CLEAR_FLASH_MESSAGES:
      return {
        ...state,
        flashMessages: []
      };
    
    default:
      return state;
  }
};

// Create context
const AppContext = createContext();

// Provider component
export const AppProvider = ({ children }) => {
  const [state, dispatch] = useReducer(appReducer, initialState);

  // Restore selected team from localStorage on app startup
  useEffect(() => {
    const savedTeamId = localStorage.getItem('selectedTeamId');
    if (savedTeamId && state.teams.length > 0) {
      const team = state.teams.find(t => t.id.toString() === savedTeamId);
      if (team) {
        console.log('Restoring selected team from localStorage:', team);
        dispatch({ type: ACTIONS.SELECT_TEAM, payload: team });
      }
    }
  }, [state.teams]); // Re-run when teams are loaded

  // Helper functions for common actions
  const actions = {
    setLoading: (loading) => {
      dispatch({ type: ACTIONS.SET_LOADING, payload: loading });
    },

    setTeams: (teams) => {
      dispatch({ type: ACTIONS.SET_TEAMS, payload: teams });
    },

    selectTeam: (team) => {
      dispatch({ type: ACTIONS.SELECT_TEAM, payload: team });
      // Save to localStorage
      if (team) {
        localStorage.setItem('selectedTeamId', team.id.toString());
      } else {
        localStorage.removeItem('selectedTeamId');
      }
    },

    setRepositories: (repositories) => {
      dispatch({ type: ACTIONS.SET_REPOSITORIES, payload: repositories });
    },

    setMetricsData: (data) => {
      dispatch({ type: ACTIONS.SET_METRICS_DATA, payload: data });
    },

    setDateRange: (days) => {
      dispatch({ type: ACTIONS.SET_DATE_RANGE, payload: days });
    },

    setSelectedRepositories: (repositories) => {
      dispatch({ type: ACTIONS.SET_SELECTED_REPOSITORIES, payload: repositories });
    },

    setBatchJobs: (jobs) => {
      dispatch({ type: ACTIONS.SET_BATCH_JOBS, payload: jobs });
    },

    setInsights: (insights) => {
      dispatch({ type: ACTIONS.SET_INSIGHTS, payload: insights });
    },

    addChatMessage: (message) => {
      dispatch({ type: ACTIONS.ADD_CHAT_MESSAGE, payload: message });
    },

    addFlashMessage: (message, type = 'info') => {
      dispatch({ 
        type: ACTIONS.ADD_FLASH_MESSAGE, 
        payload: { message, type } 
      });
    },

    removeFlashMessage: (id) => {
      dispatch({ type: ACTIONS.REMOVE_FLASH_MESSAGE, payload: id });
    },

    clearFlashMessages: () => {
      dispatch({ type: ACTIONS.CLEAR_FLASH_MESSAGES });
    }
  };

  const value = {
    state,
    dispatch,
    actions
  };

  return (
    <AppContext.Provider value={value}>
      {children}
    </AppContext.Provider>
  );
};

// Custom hook to use the context
export const useAppContext = () => {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useAppContext must be used within an AppProvider');
  }
  return context;
};

export default AppContext; 