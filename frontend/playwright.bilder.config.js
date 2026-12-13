import { defineConfig, devices } from '@playwright/test'

const PORT = Number(process.env.EEG_BILDER_PORT || 8012)

export default defineConfig({
  testDir: './scripts/bilder',
  testMatch: /bilder\.spec\.js/,
  timeout: 180_000,
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [['list']],
  globalSetup: './e2e/global-setup.mjs',
  outputDir: 'e2e/results/bilder',
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    storageState: 'e2e/.auth/admin.json',
    locale: 'de-DE',
    colorScheme: 'light'
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 } }],
  webServer: [{
    command: 'node e2e/start-server.mjs',
    url: `http://127.0.0.1:${PORT}/api/auth/state/`,
    reuseExistingServer: false,
    timeout: 420_000,
    stdout: 'pipe',
    stderr: 'pipe',
    env: { EEG_E2E_PORT: String(PORT), EEG_E2E_DATA: 'bilder' }
  }]
})
