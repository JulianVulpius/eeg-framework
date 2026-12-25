export const FIELDS = Object.freeze(['host', 'port', 'name', 'user', 'password', 'sslmode', 'media_root'])

export function formOf (connection) {
  const given = connection || {}
  return {
    host: given.host || '', port: given.port || 5432, name: given.name || 'eeg', user: given.user || 'eeg', password: '',
    sslmode: given.sslmode === 'require' ? 'require' : 'prefer', media_root: given.media_root || ''
  }
}

export const payloadOf = (form) => ({
  ...form,
  host: form.host.trim(),
  name: form.name.trim(),
  user: form.user.trim(),
  media_root: form.media_root.trim()
})

export function problemText (data, t, te = () => true) {
  const key = `server.problem.${data?.code}`
  if (data?.code && te(key)) return t(key, { detail: data.detail || data.error || '', ...(data.params || {}) })
  return String(data?.detail || data?.error || '')
}

export const needsPreparation = (code) => ['password', 'database'].includes(code)

export const versionsDiffer = (computers) => new Set((computers || []).map(entry => entry.version)).size > 1
