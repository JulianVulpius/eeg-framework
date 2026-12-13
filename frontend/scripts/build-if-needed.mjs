import { existsSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'

const root = fileURLToPath(new URL('..', import.meta.url))
const built = join(root, 'dist', 'index.html')
const sources = ['src', 'public', 'index.html', 'package.json', 'vite.config.js', '.env', '.env.production',
  '../docs/HANDBUCH.md', '../docs/MANUAL.md', '../docs/anleitungen', '../docs/bilder']

function newest (path) {
  if (!existsSync(path)) return 0
  const info = statSync(path)
  if (!info.isDirectory()) return info.mtimeMs
  let latest = 0
  for (const entry of readdirSync(path)) latest = Math.max(latest, newest(join(path, entry)))
  return latest
}

const force = process.argv.includes('--force')
const lastBuild = existsSync(built) ? statSync(built).mtimeMs : 0
const lastChange = Math.max(...sources.map(name => newest(join(root, name))))
if (!force && lastBuild && lastBuild >= lastChange) {
  console.log('Frontend is up to date (dist/).')
  process.exit(0)
}
console.log(lastBuild ? 'Frontend files changed - building ...' : 'Building the frontend for the first time ...')
const result = spawnSync('npm', ['run', 'build'], { cwd: root, stdio: 'inherit', shell: true })
process.exit(result.status === null ? 1 : result.status)
