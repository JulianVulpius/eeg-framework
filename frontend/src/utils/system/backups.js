export const canDelete = (backup, pending) => backup?.kind === 'manual' && pending?.name !== backup?.name

export const confirmMatches = (typed, backup) => !!backup && String(typed ?? '').trim() === backup.name

export const downloadUrl = (name, base = '/api/') => `${base.replace(/\/?$/, '/')}admin/backups/${encodeURIComponent(name)}/download/`

export function problemText (data, t, te = () => true) {
  const key = `backups.problem.${data?.code}`
  return data?.code && te(key) ? t(key, data.params || {}) : String(data?.detail || '')
}

export function spaceLow (overview) {
  const free = overview?.free_space
  const newest = Number(overview?.backups?.[0]?.size) || 0
  if (free == null || !newest) return false
  return Number(free) < 2 * newest + 500 * 1024 ** 2
}

export const lastRestoreState = (overview) => {
  const last = overview?.last_restore
  if (!last) return ''
  return last.ok ? 'ok' : 'failed'
}

export function restoreProblem ({ name, code, error }, t, te) {
  if (code === 'interrupted') return t('backups.restore_interrupted', { name })
  return t('backups.restore_failed', { name, error: problemText({ code, detail: error || '?' }, t, te).replace(/\.$/, '') })
}
