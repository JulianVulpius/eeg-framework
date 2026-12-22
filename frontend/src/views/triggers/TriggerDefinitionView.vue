<template>
  <div class="category-manager">
    <CrudHeader 
      :title="$t('nav.trigger_definitions')" 
      @add="adding = true" 
    />

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader class="col-45" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader class="col-45" :list="list" column="trigger_character" :title="$t('views.triggers.trigger_character')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in list.rows.value" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><RowName :name="item.name" @open="crud.openEditDialog(item.id, () => populateForm(item))" /></td>
            <td><code>{{ item.trigger_character }}</code></td>
            <td class="actions-cell">
              <TableActionButtons @edit="crud.openEditDialog(item.id, () => populateForm(item))" @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
          <ListEnd :list="list" />
        </tbody>
      </table>
    </div>

    <MarkerDialog v-if="adding" :definitions="items" @close="adding = false" @saved="adding = false; loadData()" />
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
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import MarkerDialog from '@/components/domain/trigger/MarkerDialog.vue'

import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import { useList } from '@/composables/useList'

const { t } = useI18n()
const items = ref([])
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const list = useList(items, {
  columns: {
    name: item => item.name,
    trigger_character: item => item.trigger_character
  }
})

const formData = ref({ name: '', trigger_character: '' })

const adding = ref(false)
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
    await api.put(`triggers/definitions/${crud.editingId.value}/`, formData.value)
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