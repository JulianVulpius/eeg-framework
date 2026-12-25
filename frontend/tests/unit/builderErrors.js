import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const FOLDER = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'src', 'utils', 'analysisBuilder')

export function builderErrors () {
  const code = fs.readdirSync(FOLDER).map(name => fs.readFileSync(path.join(FOLDER, name), 'utf8')).join('\n')
  const calls = [...code.matchAll(/\bfail\(([^,(){}]*)/g)].map(match => match[1])
  return [...new Set(calls.flatMap(call => [...call.matchAll(/'([a-z][a-z0-9_]*)'/g)].map(match => match[1])))]
}
