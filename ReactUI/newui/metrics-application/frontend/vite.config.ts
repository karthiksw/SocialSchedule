import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react-swc'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/health': 'http://localhost:5000',
      '/teams': 'http://localhost:5000',
      '/teams/': 'http://localhost:5000',
      '/configurations': 'http://localhost:5000',
      '/configurations/': 'http://localhost:5000',
      '/test-connections': 'http://localhost:5000',
      '/test-config-save': 'http://localhost:5000',
      '/test-config-save-get': 'http://localhost:5000',
      '/metrics': 'http://localhost:5000',
      '/metrics/data': 'http://localhost:5000',
      '/api/metrics': 'http://localhost:5000',
      '/api/repository-metrics': 'http://localhost:5000',
      '/refresh-data': 'http://localhost:5000',
      '/select_team': 'http://localhost:5000',
      '/select-team': 'http://localhost:5000',
    }
  }
})
