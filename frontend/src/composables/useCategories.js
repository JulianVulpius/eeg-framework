import { onMounted, ref } from 'vue'
import api, { reportApiError } from '@/services/api'

export function useCategories (kind, wanted = true) {
  const categories = ref([])
  onMounted(async () => {
    if (!wanted) return
    try {
      categories.value = (await api.get(`category/${kind}/`)).data
    } catch (error) { reportApiError(error) }
  })
  return categories
}
