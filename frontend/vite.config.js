import { fileURLToPath, URL } from 'node:url'

import { defineConfig, searchForWorkspaceRoot } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'

const lan = ['1', 'true', 'yes', 'on'].includes(String(process.env.EEG_LAN || '').toLowerCase())

export default defineConfig({
  plugins: [
    vue(),
    vueDevTools(),
  ],
  server: {
    host: lan ? true : 'localhost',
    allowedHosts: lan ? true : undefined,
    fs: {
      allow: [searchForWorkspaceRoot(process.cwd()), fileURLToPath(new URL('../docs/HANDBUCH.md', import.meta.url)),
        fileURLToPath(new URL('../docs/MANUAL.md', import.meta.url)),
        fileURLToPath(new URL('../docs/anleitungen', import.meta.url)),
        fileURLToPath(new URL('../docs/bilder', import.meta.url))],
    },
    proxy: {
      '/api': { target: 'http://localhost:8000', changeOrigin: false },
      '/media': { target: 'http://localhost:8000', changeOrigin: false },
    },
  },
  build: {
    license: { fileName: 'licenses.md' },
  },
  define: {
    __INTLIFY_JIT_COMPILATION__: true,
  },
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    },
  },
})
