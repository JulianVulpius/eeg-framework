const buffers = new Map()
let lockText = null
let version = null

const service = async () => (await import('@/services/api')).default

export async function loadPythonFiles (libraries, onProgress = null) {
  const api = await service()
  let needs
  try {
    needs = (await api.get('analysis/python/needs/', { params: { libraries: libraries.join(',') }, hideToast: true })).data
  } catch (error) {
    return { error: { code: 'python_files', params: { message: error?.response?.data?.detail || String(error?.message || error) } } }
  }
  if (!needs.installed) return { error: { code: 'python_missing', params: { names: libraries.join(', ') } } }
  if (version !== needs.number) {
    buffers.clear()
    lockText = null
    version = needs.number
  }
  const total = needs.files.reduce((sum, file) => sum + file.size, 0)
  let done = 0
  const address = (name) => `analysis/python/files/${encodeURIComponent(name)}?v=${needs.number}`
  try {
    if (!lockText) lockText = JSON.stringify((await api.get(address('pyodide-lock.json'), { timeout: 60000, hideToast: true })).data)
    const files = []
    for (const { name, size } of needs.files) {
      if (!buffers.has(name)) {
        const response = await api.get(address(name), { responseType: 'arraybuffer', timeout: 0, hideToast: true })
        buffers.set(name, response.data)
      }
      done += size
      onProgress?.(done, total)
      files.push({ name, buffer: buffers.get(name) })
    }
    return { files, lock: lockText }
  } catch (error) {
    return { error: { code: 'python_files', params: { message: String(error?.message || error) } } }
  }
}
