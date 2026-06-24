import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import path from 'node:path'

// Vite SPA on :5173 → Flask on :5001. Use 127.0.0.1 (not "localhost") so
// Node's IPv6-first resolution doesn't pick ::1 and fail on a v4-only target.
const FLASK = 'http://127.0.0.1:5001'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    proxy: {
      '/api': { target: FLASK, changeOrigin: true },
      '/files': { target: FLASK, changeOrigin: true },
      '/static': { target: FLASK, changeOrigin: true },
    },
  },
})
