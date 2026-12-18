import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    // Repassa /api para o backend FastAPI
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
