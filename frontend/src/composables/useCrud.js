import { ref, computed } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { useAuth } from '@/composables/useAuth'
import { recordOfPage } from '@/utils/recordNames'

const CATEGORY_REQUIRED = /category is required/i
const DUPLICATE = /unique|already exists|eindeutig|existiert bereits/i

export function useCrud() {
  const showIdColumn = computed(() => useAuth().preferences.value.id_column === 'shown')
  const searchQuery = ref('')
  const isDialogOpen = ref(false)
  const isEditing = ref(false)
  const editingId = ref(null)
  const fieldErrors = ref({}) 
  const route = useRoute()
  const { t } = useI18n()
  const dialogTitle = computed(() => {
    const record = recordOfPage(route.path)
    if (!record) return t(isEditing.value ? 'modal.edit_record' : 'modal.add_record')
    return t(`records.${record}.${isEditing.value ? 'edit' : 'new'}`)
  })

  const clearErrors = () => {
    fieldErrors.value = {}
  }

  const openAddDialog = (resetFormCallback) => {
    clearErrors() 
    isEditing.value = false
    editingId.value = null
    if (resetFormCallback) resetFormCallback()
    isDialogOpen.value = true
  }

  const openEditDialog = (id, populateFormCallback) => {
    clearErrors() 
    isEditing.value = true
    editingId.value = id
    if (populateFormCallback) populateFormCallback()
    isDialogOpen.value = true
  }

  const closeDialog = () => { 
    isDialogOpen.value = false 
  }

  const createSearchFilter = (itemsRef, searchFields) => {
    return computed(() => {
      if (!searchQuery.value) return itemsRef.value
      const query = searchQuery.value.toLowerCase()
      return itemsRef.value.filter(item => {
        return searchFields.some(field => {
          const val = item[field]
          return val && String(val).toLowerCase().includes(query)
        })
      })
    })
  }

  const handleFormError = (error, t) => {
    if (error.response?.data) {
      const serverData = error.response.data
      if (typeof serverData === 'object' && !serverData.detail) {
        for (const field in serverData) {
          const msg = Array.isArray(serverData[field]) ? serverData[field][0] : serverData[field]
          if (msg && typeof msg === 'string' && DUPLICATE.test(msg)) {
            fieldErrors.value[field] = t('errors.duplicate_entry')
          } else if (field === 'category' && typeof msg === 'string' && CATEGORY_REQUIRED.test(msg)) {
            fieldErrors.value[field] = t('errors.category_required')
          } else {
            fieldErrors.value[field] = msg
          }
        }
      }
    }
  }

  return {
    showIdColumn, searchQuery, isDialogOpen, isEditing, editingId, fieldErrors, dialogTitle,
    openAddDialog, openEditDialog, closeDialog, clearErrors, createSearchFilter, handleFormError
  }
}