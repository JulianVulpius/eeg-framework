import { readdirSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'

const checkedCopy = process.env.EEG_CHECK_ROOT
const sources = checkedCopy ? path.join(path.resolve(checkedCopy), 'frontend', 'src') : fileURLToPath(new URL('./src', import.meta.url))
const unitTests = fileURLToPath(new URL('./tests/unit/', import.meta.url))
const mountsPages = (name) => name.endsWith('.test.js') && readFileSync(path.join(unitTests, name), 'utf8').includes('/mountPage.js\'')

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: { '@': sources },
  },
  server: { fs: { allow: ['..'] } },
  test: {
    include: ['tests/unit/**/*.test.js'],
    environment: 'node',
    testTimeout: 30000,
    testTransformMode: { web: readdirSync(unitTests, { recursive: true }).filter(mountsPages).map(name => `**/tests/unit/${name.replaceAll('\\', '/')}`) },
  },
})
