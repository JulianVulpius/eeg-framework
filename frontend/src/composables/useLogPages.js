import { computed, ref } from 'vue'
import api, { reportApiError } from '@/services/api'
import { latestOnly } from '@/utils/latest'

const PAGE_SIZE = 50

export function useLogPages (url, filters, onLoaded) {
  const entries = ref([])
  const count = ref(0)
  const page = ref(1)
  const loading = ref(true)
  const pages = computed(() => Math.max(1, Math.ceil(count.value / PAGE_SIZE)))
  const chosenFilters = () => Object.fromEntries(Object.entries(filters).filter(([, value]) => value))

  const ask = latestOnly()
  const load = async (target = 1) => {
    const isLatest = ask()
    loading.value = true
    try {
      const { data } = await api.get(url, { params: { page: target, page_size: PAGE_SIZE, ...chosenFilters() } })
      if (!isLatest()) return
      entries.value = data.results
      count.value = data.count
      page.value = target
      onLoaded(data)
    } catch (error) {
      if (error.response?.status === 404 && target > 1) return load(1)
      reportApiError(error)
    } finally {
      if (isLatest()) loading.value = false
    }
  }

  return { entries, page, pages, loading, chosenFilters, load }
}
