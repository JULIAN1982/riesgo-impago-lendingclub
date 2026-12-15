import path from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': path.resolve(import.meta.dirname, './src') } },
  // En desarrollo, /api va al backend (uvicorn en el puerto 8000)
  server: { proxy: { '/api': process.env.URL_BACKEND ?? 'http://127.0.0.1:8000' } },
  test: { environment: 'jsdom', setupFiles: './src/pruebas/configuracion.ts' },
})
