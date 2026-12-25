import { ref } from 'vue'
import api, { reportApiError } from '@/services/api'
import { downloadBlob, fileNameOf } from '@/utils/files/files'

export function useDownload () {
  const busy = ref(false)

  const download = async (url, fallbackName, params = {}) => {
    busy.value = true
    try {
      const response = await api.get(url, { params, responseType: 'blob', timeout: 0 })
      const name = fileNameOf(response, fallbackName)
      downloadBlob(response.data, name)
      return name
    } catch (error) {
      reportApiError(error)
      return ''
    } finally {
      busy.value = false
    }
  }

  return { busy, download }
}
