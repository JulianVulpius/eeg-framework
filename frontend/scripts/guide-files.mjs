import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const FRONTEND = fileURLToPath(new URL('..', import.meta.url))
const LANGUAGES = ['de', 'en']

async function loadAppModules (names) {
  const scratch = mkdtempSync(join(tmpdir(), 'eeg-guides-'))
  const done = new Set()
  const prepare = (name) => {
    const [topic] = name.split('/')
    if (done.has(name)) return
    done.add(name)
    const source = readFileSync(join(FRONTEND, 'src', 'utils', `${name}.js`), 'utf8')
      .replace(/from '(?:@\/utils\/([a-z]+)|\.)\/([A-Za-z]+)'/g, (unused, folder = topic, other) => {
        prepare(`${folder}/${other}`)
        return `from '../${folder}/${other}.mjs'`
      })
    mkdirSync(join(scratch, topic), { recursive: true })
    writeFileSync(join(scratch, `${name}.mjs`), source, 'utf8')
  }
  try {
    names.forEach(prepare)
    return await Promise.all(names.map(name => import(pathToFileURL(join(scratch, `${name}.mjs`)).href)))
  } finally {
    rmSync(scratch, { recursive: true, force: true })
  }
}

const picture = (name) => {
  const file = join(FRONTEND, '..', 'docs', 'bilder', name)
  return existsSync(file) ? `data:image/png;base64,${readFileSync(file).toString('base64')}` : ''
}

const text = (data, key) => key.split('.').reduce((node, part) => (node == null ? undefined : node[part]), data)

export async function guideFiles (id, version = '') {
  const [markdown, guides] = await loadAppModules(['help/markdown', 'help/guides'])
  if (!guides.GUIDES.some(guide => guide.id === id)) throw new Error(`Unknown guide "${id}", known: ${guides.GUIDES.map(guide => guide.id).join(', ')}`)
  return LANGUAGES.map(language => {
    const source = readFileSync(join(FRONTEND, '..', 'docs', 'anleitungen', guides.guideFile(id, language)), 'utf8')
    const words = JSON.parse(readFileSync(join(FRONTEND, 'src', 'locales', `${language}.json`), 'utf8'))
    const title = guides.guideTitle(source) || id
    const sections = markdown.renderMarkdown(source, { fileTitle: (file) => String(text(words, 'handbook.file_hint') || '{file}').replace('{file}', file), image: picture })
    const footer = String(text(words, 'guides.file_footer') || '').replace('{version}', version || '-')
    return { language, title, html: guides.buildGuideHtml({ title, sections, language, footer }) }
  })
}

if (process.argv[1] && fileURLToPath(import.meta.url).toLowerCase() === resolve(process.argv[1]).toLowerCase()) {
  const [id, folder, version = '', ...names] = process.argv.slice(2)
  if (!id || !folder) {
    console.error('node scripts/guide-files.mjs <id> <folder> [version] [name.de.html] [name.en.html]')
    process.exit(2)
  }
  try {
    mkdirSync(folder, { recursive: true })
    for (const [index, file] of (await guideFiles(id, version)).entries()) {
      const target = join(folder, names[index] || `${id}.${file.language}.html`)
      writeFileSync(target, file.html, 'utf8')
      console.log(`${file.language}: ${target}`)
    }
  } catch (error) {
    console.error(String(error?.message || error))
    process.exit(1)
  }
}
