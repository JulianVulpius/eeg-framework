import { readdirSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'

const checkedCopy = process.env.EEG_CHECK_ROOT
const sources = checkedCopy ? path.join(path.resolve(checkedCopy), 'frontend', 'src') : fileURLToPath(new URL('./src', import.meta.url))
const unitTests = fileURLToPath(new URL('./tests/unit/', import.meta.url))
const mountsPages = (name) => name.endsWith('.test.js') && readFileSync(path.join(unitTests, name), 'utf8').includes('/mountPage.js\'')

const files = readdirSync(unitTests, { recursive: true }).map(name => name.replaceAll('\\', '/')).filter(name => name.endsWith('.test.js'))
const project = (name, isMine, environment) => ({
  extends: true,
  test: { name, environment, include: files.filter(isMine).map(file => `tests/unit/${file}`) },
})

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: { '@': sources },
  },
  server: { fs: { allow: ['..'] } },
  test: {
    testTimeout: 30000,
    projects: [
      project('plain', file => !mountsPages(file), 'node'),
      project('pages', mountsPages, './tests/unit/browser-code.js'),
    ],
  },
})
