import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Dashboard runs standalone in mock mode.
// When Member 4's backend is available, set VITE_API_BASE_URL in .env
// (for example http://localhost:8000/api) and set VITE_USE_MOCK_DATA=false.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true
  },
  preview: {
    port: 5173
  }
});
