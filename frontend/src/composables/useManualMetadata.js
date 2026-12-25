import { computed, ref, watch } from 'vue'
import api, { reportApiError } from '@/services/api'
import { recordsWithAnswers, recordsWithForms } from '@/services/formAnswers'
import { downloadBlob, fileNameOf } from '@/utils/files'

export function useManualMetadata(model, items, { checksRequired = true } = {}) {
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
      const response = await api.get('metadata-instances/has-any/', { params: { content_type: contentTypeId.value } })
      hasAnyInDb.value = response.data.has_metadata
    } catch {
      hasAnyInDb.value = false
    }
  }

  const refreshRequired = async () => {
    if (!checksRequired) return
    try {
      const response = await api.post('metadata-instances/required-status/', {
        content_type: contentTypeId.value, object_ids: items.value.map(row => row.id)
      }, { hideToast: true })
      requiredCategories.value = response.data.required || []
      missing.value = response.data.missing || {}
    } catch {
      requiredCategories.value = []
      missing.value = {}
    }
  }

  const refreshPresence = async () => {
    if (!contentTypeId.value || !items.value.length) return
    presence.value = await recordsWithForms(contentTypeId.value, items.value.map(row => row.id))
    checkAny()
    refreshRequired()
  }

  const init = async () => {
    try {
      const response = await api.get('content-types/')
      const target = response.data.find(entry => entry.model === model)
      if (!target) return
      const { data: allowed } = await api.get('metadata/groups/available-for-table/', { params: { content_type: target.id }, silentErrors: true })
      contentTypeId.value = target.id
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
    const ids = await recordsWithAnswers(contentTypeId.value, filterData.matchType, filterData.rules)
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
      const response = await api.get('metadata/table-forms/', { params: { model }, responseType: 'blob' })
      downloadBlob(response.data, fileNameOf(response, `forms_${model}.csv`))
    } catch (error) {
      reportApiError(error)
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
