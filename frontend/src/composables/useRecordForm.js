import { ref } from 'vue'
import api from '@/services/api'
import { useCrud } from '@/composables/useCrud'

export function useRecordForm ({
  endpoint, empty, fromItem, required = ['name'], errorNames = {}, check = () => {}, toPayload = form => form, onSaved
}) {
  const crud = useCrud()
  const form = ref(empty())
  crud.clearErrorsOnEdit(form, errorNames)

  const openNew = () => crud.openAddDialog(() => { form.value = empty() })
  const openItem = (item) => crud.openEditDialog(item.id, () => { form.value = fromItem(item) })

  const isComplete = () => {
    required.forEach(field => crud.requireText(field, form.value[field]))
    check(form.value, crud.fieldErrors.value)
    return Object.keys(crud.fieldErrors.value).length === 0
  }

  const send = () => {
    const path = typeof endpoint === 'function' ? endpoint() : endpoint
    const payload = toPayload(form.value)
    return crud.isEditing.value ? api.put(`${path}/${crud.editingId.value}/`, payload) : api.post(`${path}/`, payload)
  }

  const save = async () => {
    crud.clearErrors()
    if (!isComplete()) return
    await crud.send(send, (data) => {
      crud.closeDialog()
      onSaved(data)
    })
  }

  return { crud, form, openNew, openItem, save }
}
