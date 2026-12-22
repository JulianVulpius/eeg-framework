import { spawn, spawnSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const frontend = path.resolve(here, '..')
const backend = path.resolve(frontend, '..', 'backend')
const sub = (process.env.EEG_E2E_DATA || '').replace(/[^\w-]/g, '')
const data = sub ? path.join(here, '.data', sub) : path.join(here, '.data')
const port = process.env.EEG_E2E_PORT || '8010'
const withDemo = process.env.EEG_E2E_DEMO !== '0'
const after = process.env.EEG_E2E_AFTER || ''
const python = process.platform === 'win32'
  ? path.join(backend, 'venv', 'Scripts', 'python.exe')
  : path.join(backend, 'venv', 'bin', 'python')

if (!fs.existsSync(python)) {
  console.error(`Python of the backend not found: ${python} (run setup.bat first)`)
  process.exit(1)
}
async function waitFor (url) {
  const end = Date.now() + 180_000
  while (Date.now() < end) {
    try {
      if ((await fetch(url)).ok) return true
    } catch {
    }
    await new Promise(resolve => setTimeout(resolve, 1000))
  }
  return false
}
if (after && !(await waitFor(after))) {
  console.error(`The first server did not answer in time: ${after}`)
  process.exit(1)
}
fs.rmSync(data, { recursive: true, force: true })
fs.mkdirSync(path.join(data, 'media'), { recursive: true })

const env = {
  ...process.env,
  EEG_DB_PATH: path.join(data, 'e2e.sqlite3'),
  EEG_MEDIA_ROOT: path.join(data, 'media'),
  EEG_BACKUP_DIR: path.join(data, 'backups'),
  EEG_PYTHON_DIR: path.join(data, 'python-paket'),
  EEG_LOG_DIR: path.join(data, 'logs'),
  EEG_PORT: port,
  EEG_LAN: '0',
  DJANGO_DEBUG: '0'
}
if (!after) {
  const build = spawnSync(process.execPath, [path.join(frontend, 'scripts', 'build-if-needed.mjs')], { cwd: frontend, stdio: 'inherit' })
  if (build.status !== 0) process.exit(build.status || 1)
}
const migrate = spawnSync(python, ['manage.py', 'migrate', '--no-input'], { cwd: backend, env, stdio: 'inherit' })
if (migrate.status !== 0) process.exit(migrate.status || 1)
if (withDemo) {
  const demo = spawnSync(python, ['manage.py', 'demo_data'], { cwd: backend, env, stdio: 'inherit' })
  if (demo.status !== 0) console.error('WARNING: the demo study could not be created (manage.py demo_data) - see above.')
}
const server = spawn(python, ['serve.py'], { cwd: backend, env, stdio: 'inherit' })
const stop = () => { server.kill() }
process.on('SIGINT', stop)
process.on('SIGTERM', stop)
process.on('exit', stop)
server.on('exit', (code) => process.exit(code ?? 0))
