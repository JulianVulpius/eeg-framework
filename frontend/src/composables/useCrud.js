import { computed, ref, toValue, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { reportApiError } from '@/services/api'
import { focusFirstInvalid } from '@/utils/ui/firstInvalid'
import { recordOfPage } from '@/utils/ui/recordNames'

const CATEGORY_REQUIRED = /category is required/i
const DUPLICATE = /unique|already exists|eindeutig|existiert bereits/i

export const forgetErrorsOnEdit = (errors, form, errorNames = {}) => watch(() => ({ ...toValue(form) }), (now, before) => {
  for (const field of Object.keys(now)) if (now[field] !== before[field]) delete toValue(errors)[errorNames[field] || field]
}, { flush: 'sync' })

export function useCrud () {
  const route = useRoute()
  const { t } = useI18n()
  const isDialogOpen = ref(false)
  const isEditing = ref(false)
  const editingId = ref(null)
  const fieldErrors = ref({})
  const sending = ref(false)

  const dialogTitle = computed(() => {
    const record = recordOfPage(route.path)
    if (!record) return t(isEditing.value ? 'modal.edit_record' : 'modal.add_record')
    return t(`records.${record}.${isEditing.value ? 'edit' : 'new'}`)
  })

  const clearErrors = () => { fieldErrors.value = {} }
  const clearErrorsOnEdit = (form, errorNames) => forgetErrorsOnEdit(fieldErrors, form, errorNames)

  const openDialog = (id, fillForm) => {
    clearErrors()
    isEditing.value = id !== null
    editingId.value = id
    fillForm?.()
    isDialogOpen.value = true
  }
  const openAddDialog = (resetForm) => openDialog(null, resetForm)
  const openEditDialog = (id, fillForm) => openDialog(id, fillForm)
  const closeDialog = () => { isDialogOpen.value = false }

  const messageFor = (field, answer) => {
    const message = Array.isArray(answer) ? answer[0] : answer
    if (typeof message !== 'string') return message
    if (DUPLICATE.test(message)) return t('errors.duplicate_entry')
    if (field === 'category' && CATEGORY_REQUIRED.test(message)) return t('errors.category_required')
    return message
  }

  const handleFormError = (error) => {
    const answer = error.response?.data
    if (!answer) return
    if (answer.detail) {
      reportApiError(error)
      return
    }
    if (typeof answer !== 'object') return
    for (const [field, value] of Object.entries(answer)) fieldErrors.value[field] = messageFor(field, value)
    focusFirstInvalid()
  }

  const requireText = (field, value) => {
    if (String(value ?? '').trim()) return true
    fieldErrors.value[field] = t('errors.required_field')
    return false
  }

  const send = async (request, onSaved) => {
    sending.value = true
    try {
      onSaved((await request()).data)
    } catch (error) {
      handleFormError(error)
    } finally {
      sending.value = false
    }
  }

  return {
    isDialogOpen, isEditing, editingId, dialogTitle, openAddDialog, openEditDialog, closeDialog,
    fieldErrors, clearErrors, clearErrorsOnEdit, requireText, handleFormError, sending, send
  }
}
