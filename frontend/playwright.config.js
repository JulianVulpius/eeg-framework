import { defineConfig, devices } from '@playwright/test'

const PORT = Number(process.env.EEG_E2E_PORT || 8010)
const EMPTY_PORT = Number(process.env.EEG_E2E_EMPTY_PORT || 8011)
const STATE = '/api/auth/state/'

export default defineConfig({
  testDir: './e2e',
  testMatch: /.*\.spec\.js/,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [['list'], ['html', { open: 'never', outputFolder: 'e2e/report' }]],
  globalSetup: './e2e/global-setup.mjs',
  outputDir: 'e2e/results',
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    storageState: 'e2e/.auth/admin.json',
    locale: 'de-DE',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure'
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1400, height: 900 } } }],
  webServer: [
    {
      command: 'node e2e/start-server.mjs',
      url: `http://127.0.0.1:${PORT}${STATE}`,
      reuseExistingServer: false,
      timeout: 240_000,
      stdout: 'pipe',
      stderr: 'pipe',
      env: { EEG_E2E_PORT: String(PORT) }
    },
    {
      command: 'node e2e/start-server.mjs',
      url: `http://127.0.0.1:${EMPTY_PORT}${STATE}`,
      reuseExistingServer: false,
      timeout: 420_000,
      stdout: 'pipe',
      stderr: 'pipe',
      env: { EEG_E2E_PORT: String(EMPTY_PORT), EEG_E2E_DATA: 'empty', EEG_E2E_DEMO: '0', EEG_E2E_AFTER: `http://127.0.0.1:${PORT}${STATE}` }
    }
  ]
})
