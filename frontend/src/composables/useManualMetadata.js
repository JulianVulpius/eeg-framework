import { computed, ref, watch } from 'vue'
import api, { reportApiError } from '@/services/api'
import { useMetadataRegistry } from '@/composables/useMetadataRegistry'
import { downloadBlob } from '@/utils/systemSettings'

export function useManualMetadata(model, items) {
  const { bulkCheckMetadata, getAvailableGroupsForTable, searchMetadata } = useMetadataRegistry()

  const contentTypeId = ref(null)
  const tableSupportsMetadata = ref(false)
  const presence = ref({})
  const hasAnyInDb = ref(false)
  const isFilterModalOpen = ref(false)
  const filterState = ref({ isActive: false, ruleCount: 0, allowedIds: [] })
  const modalState = ref({ isOpen: false, mode: 'view', targetId: null, targetName: '' })
  const requiredCategories = ref([])
  const missing = ref({})
  const onlyIncomplete = ref(false)
  const missingCount = computed(() => items.value.filter(row => missing.value[row.id]?.length).length)

  const checkAny = async () => {
    if (!contentTypeId.value) return
    try {
      const res = await api.get('metadata-instances/has-any/', { params: { content_type: contentTypeId.value } })
      hasAnyInDb.value = res.data.has_metadata
    } catch {
      hasAnyInDb.value = false
    }
  }

  const refreshRequired = async () => {
    if (!contentTypeId.value || !items.value.length) return
    try {
      const res = await api.post('metadata-instances/required-status/', {
        content_type: contentTypeId.value, object_ids: items.value.map(row => row.id)
      }, { hideToast: true })
      requiredCategories.value = res.data.required || []
      missing.value = res.data.missing || {}
    } catch {
      requiredCategories.value = []
      missing.value = {}
    }
  }

  const refreshPresence = async () => {
    if (!contentTypeId.value || !items.value.length) return
    presence.value = await bulkCheckMetadata(contentTypeId.value, items.value.map(row => row.id))
    checkAny()
    refreshRequired()
  }

  const init = async () => {
    try {
      const res = await api.get('content-types/')
      const target = res.data.find(c => c.model === model)
      if (!target) return
      contentTypeId.value = target.id
      const allowed = await getAvailableGroupsForTable(target.id)
      tableSupportsMetadata.value = allowed.length > 0
      checkAny()
    } catch {
    }
  }

  watch([items, contentTypeId], () => { refreshPresence() })

  const open = (mode) => (item, name) => {
    modalState.value = { isOpen: true, mode, targetId: item.id, targetName: name || item.name || item.title || `#${item.id}` }
  }

  const applyMetaFilter = async (filterData) => {
    const ids = await searchMetadata(contentTypeId.value, filterData.matchType, filterData.rules)
    filterState.value = { isActive: true, ruleCount: filterData.rules.length, allowedIds: ids }
  }

  const clearMetaFilter = () => {
    filterState.value = { isActive: false, ruleCount: 0, allowedIds: [] }
  }

  const applyFilter = (rows) => {
    let result = filterState.value.isActive
      ? rows.filter(row => filterState.value.allowedIds.includes(row.id))
      : rows
    if (onlyIncomplete.value) result = result.filter(row => missing.value[row.id]?.length)
    return result
  }

  const exportCsv = async () => {
    try {
      const res = await api.get('metadata/table-forms/', { params: { model }, responseType: 'blob' })
      const disposition = res.headers?.['content-disposition'] || ''
      const match = disposition.match(/filename="([^"]+)"/)
      downloadBlob(res.data, match ? match[1] : `forms_${model}.csv`)
    } catch (err) {
      reportApiError(err)
    }
  }

  return {
    model,
    contentTypeId,
    tableSupportsMetadata,
    presence,
    hasAnyInDb,
    isFilterModalOpen,
    filterState,
    modalState,
    isFiltering: computed(() => filterState.value.isActive || onlyIncomplete.value),
    requiredCategories,
    missing,
    missingCount,
    onlyIncomplete,
    setOnlyIncomplete: (value) => { onlyIncomplete.value = Boolean(value) },
    openFilter: () => { isFilterModalOpen.value = true },
    closeFilter: () => { isFilterModalOpen.value = false },
    closeModal: () => { modalState.value = { ...modalState.value, isOpen: false } },
    exportCsv,
    init,
    refreshPresence,
    openView: open('view'),
    openEdit: open('edit'),
    applyMetaFilter,
    clearMetaFilter,
    applyFilter
  }
}
