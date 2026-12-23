import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// The dashboard talks to Member 4's FastAPI backend. In development the Vite
// proxy forwards same-origin /api requests to the backend, which avoids the
// backend's CORS origin/method restrictions entirely (the backend currently
// allows only GET/POST/OPTIONS for localhost:8000/5500 origins, so PATCH
// preflights would otherwise fail cross-origin).
const BACKEND = process.env.VITE_BACKEND_ORIGIN || 'http://127.0.0.1:8000';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true,
    proxy: {
      '/api': {
        target: BACKEND,
        changeOrigin: true
      }
    }
  },
  preview: {
    port: 5173,
    proxy: {
      '/api': {
        target: BACKEND,
        changeOrigin: true
      }
    }
  }
});
