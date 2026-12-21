import react from '@vitejs/plugin-react'
import tailwind from '@tailwindcss/vite'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const proxy = { [env.VITE_API_PREFIX || '/api/v1']: env.API_PROXY_TARGET || 'http://127.0.0.1:8000' }
  return { plugins: [react(), tailwind()], server: { proxy }, preview: { proxy } }
})
