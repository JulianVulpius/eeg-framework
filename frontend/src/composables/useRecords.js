import { computed, onMounted, ref } from 'vue'
import api, { reportApiError } from '@/services/api'
import { useDelete } from '@/composables/useDelete'
import { useList } from '@/composables/useList'
import { useManualMetadata } from '@/composables/useManualMetadata'
import { hasSeveralCreators } from '@/utils/studies/creators'

export function useRecords ({ endpoint, params, related = {}, metadata = '', shown = items => items, onLoaded = () => {}, ...listOptions }) {
  const items = ref([])
  const relatedLists = Object.fromEntries(Object.keys(related).map(name => [name, ref([])]))
  const meta = metadata ? useManualMetadata(metadata, items) : null

  const rows = computed(() => shown(meta ? meta.applyFilter(items.value) : items.value))
  const list = useList(rows, { ...listOptions, narrowed: () => Boolean(meta?.isFiltering.value) })
  const showCreator = computed(() => hasSeveralCreators(items.value))

  const loadData = async () => {
    try {
      const [records, ...others] = await Promise.all([
        api.get(`${typeof endpoint === 'function' ? endpoint() : endpoint}/`, { params }),
        ...Object.values(related).map(path => api.get(`${path}/`))
      ])
      items.value = records.data
      Object.values(relatedLists).forEach((target, index) => { target.value = others[index].data })
    } catch (error) { reportApiError(error) }
    onLoaded()
  }

  const { confirmAndDelete } = useDelete(endpoint, loadData)

  onMounted(() => {
    loadData()
    meta?.init()
  })

  return { items, ...relatedLists, list, meta, showCreator, loadData, confirmAndDelete }
}
