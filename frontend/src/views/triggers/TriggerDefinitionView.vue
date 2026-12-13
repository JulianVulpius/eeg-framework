<template>
  <div class="category-manager">
    <CrudHeader 
      :title="$t('nav.trigger_definitions')" 
      @add="crud.openAddDialog(resetForm)" 
    />

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <th class="col-45">
              <ColumnHeaderFilter :title="$t('common.name')" v-model="columnFilters.name" :placeholder="$t('common.search')" />
            </th>
            <th class="col-45">
              <ColumnHeaderFilter :title="$t('views.triggers.trigger_character')" v-model="columnFilters.trigger_character" :placeholder="$t('common.search')" />
            </th>
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="filteredItems.length === 0">
            <td :colspan="crud.showIdColumn.value ? 4 : 3" class="empty-state">{{ $t('common.no_data') }}</td>
          </tr>
          <tr v-for="item in filteredItems" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><strong>{{ item.name }}</strong></td>
            <td><code>{{ item.trigger_character }}</code></td>
            <td class="actions-cell">
              <TableActionButtons @edit="crud.openEditDialog(item.id, () => populateForm(item))" @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseModal 
      :isOpen="crud.isDialogOpen.value" 
      :title="crud.dialogTitle.value"
      @close="crud.closeDialog"
    >
      <form @submit.prevent="saveRecord">
        <div class="form-group">
          <label>{{ $t('common.name') }} *</label>
          <input type="text" v-model="formData.name" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" :placeholder="$t('modal.name_placeholder')" />
          <BaseInputError :message="crud.fieldErrors.value.name" />
        </div>
        <div class="form-group">
          <label>{{ $t('views.triggers.trigger_character') }} *</label>
          <input type="text" v-model="formData.trigger_character" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.trigger_character }" placeholder="e.g., 255, S1, Space" />
          <BaseInputError :message="crud.fieldErrors.value.trigger_character" />
        </div>
        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'

import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'

const { t } = useI18n()
const items = ref([])
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const columnFilters = ref({ name: '', trigger_character: '' })

const filteredItems = computed(() => {
  return items.value.filter(item => {
    if (columnFilters.value.name && !item.name.toLowerCase().includes(columnFilters.value.name.toLowerCase())) return false
    if (columnFilters.value.trigger_character && (!item.trigger_character || !item.trigger_character.toLowerCase().includes(columnFilters.value.trigger_character.toLowerCase()))) return false
    return true
  })
})

const formData = ref({ name: '', trigger_character: '' })

const resetForm = () => { formData.value = { name: '', trigger_character: '' } }
const populateForm = (item) => { formData.value = { name: item.name, trigger_character: item.trigger_character } }

const loadData = async () => {
  try {
    const response = await api.get('triggers/definitions/')
    items.value = response.data
  } catch (error) { reportApiError(error) }
}

const saveRecord = async () => {
  crud.clearErrors()

  let hasErrors = false
  if (!formData.value.name || formData.value.name.trim() === '') {
    crud.fieldErrors.value.name = t('errors.required_field'); hasErrors = true
  }
  if (!formData.value.trigger_character || formData.value.trigger_character.trim() === '') {
    crud.fieldErrors.value.trigger_character = t('errors.required_field'); hasErrors = true
  }

  if (hasErrors) return

  try {
    if (crud.isEditing.value) {
      await api.put(`triggers/definitions/${crud.editingId.value}/`, formData.value)
    } else {
      await api.post('triggers/definitions/', formData.value)
    }
    crud.closeDialog()
    loadData()
  } catch (error) {
    crud.handleFormError(error, t)
  }
}

const confirmAndDelete = (id) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`triggers/definitions/${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `triggers/definitions/${id}/delete-preview/` })
}

onMounted(loadData)
</script>