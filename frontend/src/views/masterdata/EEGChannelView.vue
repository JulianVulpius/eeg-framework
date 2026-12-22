<template>
  <div class="category-manager">
    <CrudHeader 
      :title="$t('nav.eeg_channels')" 
      @add="crud.openAddDialog(resetForm)"
    >
      <MetadataHeaderActions :meta="meta" />
    </CrudHeader>

    <p class="page-lead" data-testid="masterdata-hint">{{ $t('masterdata_hints.eeg_channels') }}</p>

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader style="width: 70%;" :list="list" column="name" :title="$t('common.name')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in list.rows.value" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><RowName :name="item.name" @open="crud.openEditDialog(item.id, () => populateForm(item))" /></td>
            <td class="actions-cell">
              <TableActionButtons
                :table-supports-metadata="meta.tableSupportsMetadata.value"
                :has-metadata="!!meta.presence.value[item.id]"
                :missing-forms="meta.missing.value[item.id] || []"
                @view-metadata="meta.openView(item)"
                @edit-metadata="meta.openEdit(item)" @edit="crud.openEditDialog(item.id, () => populateForm(item))" @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
          <ListEnd :list="list" />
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
          <input type="text" v-model="formData.name" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" />
          <BaseInputError :message="crud.fieldErrors.value.name" />
        </div>
        
        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    <MetadataModals :meta="meta" />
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

import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import { useList } from '@/composables/useList'
import MetadataHeaderActions from '@/components/domain/metadata/MetadataHeaderActions.vue'
import MetadataModals from '@/components/domain/metadata/MetadataModals.vue'
import { useManualMetadata } from '@/composables/useManualMetadata'

const { t } = useI18n()
const items = ref([])
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const meta = useManualMetadata('eegchannel', items)
const list = useList(computed(() => meta.applyFilter(items.value)), {
  columns: {
    name: item => item.name
  },
  narrowed: () => meta.filterState.value.isActive || meta.onlyIncomplete.value
})

const formData = ref({ name: '' })

const resetForm = () => { formData.value = { name: '' } }
const populateForm = (item) => { formData.value = { name: item.name } }

const loadData = async () => {
  try {
    const response = await api.get('eeg-channels/')
    items.value = response.data
  } catch (error) { reportApiError(error) }
}

const saveRecord = async () => {
  crud.clearErrors()
  
  const typedName = formData.value.name.trim()
  if (!typedName) {
    crud.fieldErrors.value.name = t('errors.required_field')
    return
  }

  try {
    formData.value.name = typedName
    if (crud.isEditing.value) {
      await api.put(`eeg-channels/${crud.editingId.value}/`, formData.value)
    } else {
      await api.post('eeg-channels/', formData.value)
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
      await api.delete(`eeg-channels/${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `eeg-channels/${id}/delete-preview/` })
}

onMounted(() => {
  loadData()
  meta.init()
})
</script>