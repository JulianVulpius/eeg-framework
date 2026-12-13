import { spawn } from 'node:child_process'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..')
const PYTHON = path.join(ROOT, 'backend', 'venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')

function startTestPage() {
  const server = spawn(PYTHON, ['-u', path.join(ROOT, 'tools', 'testfenster.py'), 'ohne-browser'], {
    cwd: ROOT, env: { ...process.env, PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8', EEG_LANGUAGE: 'de' }
  })
  const address = new Promise((resolve, reject) => {
    let text = ''
    const timer = setTimeout(() => reject(new Error(`Die Testseite startet nicht: ${text}`)), 30_000)
    const read = (chunk) => {
      text += chunk
      const found = text.match(/http:\/\/127\.0\.0\.1:\d+\//)
      if (found) {
        clearTimeout(timer)
        resolve(found[0])
      }
    }
    server.stdout.on('data', read)
    server.stderr.on('data', read)
    server.on('exit', code => {
      clearTimeout(timer)
      reject(new Error(`Die Testseite endete sofort (Code ${code}): ${text}`))
    })
  })
  return { server, address }
}

test('the test page starts a ticked suite and shows its steps and result', async ({ page }) => {
  test.setTimeout(240_000)
  const { server, address } = startTestPage()
  try {
    await page.goto(await address)
    await expect(page.getByRole('heading', { name: 'EEG Framework – Tests' })).toBeVisible()
    await expect(page.locator('#groups input[type=checkbox]')).toHaveCount(10)

    expect(await page.evaluate(() => fetch('/api/state').then(response => response.status))).toBe(403)

    await page.getByRole('button', { name: 'Nichts', exact: true }).click()
    await expect(page.getByRole('button', { name: 'Ausgewählte Tests starten' })).toBeDisabled()
    await page.locator('#suite-einrichtung').check()
    await expect(page.locator('#chosen')).toHaveText('1 Test ausgewählt: Einrichtung prüfen')
    await page.getByRole('button', { name: 'Ausgewählte Tests starten' }).click()

    const verdict = page.locator('#verdict')
    await expect(verdict).toHaveClass(/verdict (ok|fehler|uebersprungen)/, { timeout: 180_000 })
    await expect(page.locator('.result')).toHaveCount(1)
    await expect(page.locator('.result-head')).toContainText('Einrichtung prüfen')
    const steps = page.locator('ol.steps li')
    await expect(steps).toHaveCount(1)
    await expect(steps.first()).toContainText('Einrichtung prüfen (Python, Node.js')
    await expect(steps.first().locator('.chip')).toHaveText(/^(OK|FEHLER)$/)
    await expect(page.locator('#output')).toContainText('ist alles eingerichtet?')
    await expect(page.getByRole('button', { name: 'Ausgewählte Tests starten' })).toBeEnabled()

    await page.getByRole('button', { name: 'Testseite beenden' }).click()
    await expect(page.locator('main')).toContainText('Die Testseite ist beendet.')
  } finally {
    server.kill()
  }
})
