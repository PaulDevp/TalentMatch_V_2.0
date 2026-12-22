import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  base: process.env.GITHUB_PAGES === 'true' ? '/TalentMatch_V_2.0/' : '/',
  server: { port: 5173, proxy: { '/api': 'http://localhost:8000' } },
})
