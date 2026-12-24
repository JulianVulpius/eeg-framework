import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { request } from '@playwright/test'
import { ADMIN, QUIET_TUTORIAL } from './helpers.mjs'

export default async function globalSetup (config) {
  const baseURL = config.projects[0].use.baseURL
  const auth = path.join(path.dirname(fileURLToPath(import.meta.url)), '.auth', 'admin.json')
  fs.mkdirSync(path.dirname(auth), { recursive: true })
  const api = await request.newContext({ baseURL })
  const mark = async () => ({ 'X-CSRFToken': (await api.storageState()).cookies.find(c => c.name === 'csrftoken')?.value || '' })
  await api.get('/api/auth/state/')
  const setup = await api.post('/api/auth/setup/', { data: ADMIN, headers: await mark() })
  if (!setup.ok()) {
    const login = await api.post('/api/auth/login/', { data: { username: ADMIN.username, password: ADMIN.password }, headers: await mark() })
    if (!login.ok()) throw new Error(`Login of the test administrator failed: ${login.status()} ${await login.text()}`)
  }
  await api.patch('/api/tutorial/', { data: QUIET_TUTORIAL, headers: await mark() })
  await api.storageState({ path: auth })
  await api.dispose()
}
