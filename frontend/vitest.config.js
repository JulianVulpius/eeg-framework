import { readdirSync, readFileSync } from 'node:fs'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'

const unitTests = fileURLToPath(new URL('./tests/unit/', import.meta.url))
const mountsPages = (name) => name.endsWith('.test.js') && readFileSync(unitTests + name, 'utf8').includes("from './mountPage.js'")

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    },
  },
  test: {
    include: ['tests/unit/**/*.test.js'],
    environment: 'node',
    testTransformMode: { web: readdirSync(unitTests).filter(mountsPages).map(name => `**/tests/unit/${name}`) },
  },
})
