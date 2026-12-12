import process from 'node:process'
import { fileURLToPath } from 'node:url'
import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

const envDir = fileURLToPath(new URL('.', import.meta.url))

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, envDir, 'TAPAS_')
  const target = process.env.TAPAS_API_TARGET || env.TAPAS_API_TARGET || 'http://127.0.0.1:8000'
  const proxy = { '/api': target, '/health': target }
  return { plugins: [react()], server: { proxy }, preview: { proxy } }
})
