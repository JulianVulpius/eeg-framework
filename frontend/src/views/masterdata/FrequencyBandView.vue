<template>
  <div class="category-manager">
    <CrudHeader 
      :title="$t('nav.frequency_bands')" 
      @add="crud.openAddDialog(resetForm)"
    >
      <MetadataHeaderActions :meta="meta" />
    </CrudHeader>

    <p class="page-lead" data-testid="masterdata-hint">{{ $t('masterdata_hints.frequency_bands') }}</p>
    <p class="page-lead bands-state" :class="{ on: lab.custom.value }" role="status" data-testid="bands-state">
      <strong>{{ $t(lab.custom.value ? 'masterdata_hints.bands_on' : lab.wanted.value ? 'masterdata_hints.bands_none' : 'masterdata_hints.bands_off') }}</strong>
      <template v-if="lab.custom.value"> {{ lab.bands.value.map(lab.labelWithRange).join(' · ') }}.</template>
      <template v-if="lab.wanted.value && lab.leftOut.value.length"> {{ $t('masterdata_hints.bands_left_out', { names: lab.leftOut.value.join(', ') }) }}</template>
      <router-link v-if="auth.canOpen('/admin/settings')" to="/admin/settings" class="bands-link">{{ $t('masterdata_hints.bands_change') }}</router-link>
    </p>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <th class="col-25">
              <ColumnHeaderFilter :title="$t('common.name')" v-model="columnFilters.name" :placeholder="$t('common.search')" />
            </th>
            <th class="col-20">
              <ColumnHeaderRangeFilter 
                :title="$t('master_data.low_hz')" 
                v-model="columnFilters.hzRange" 
                :filterTitle="$t('master_data.low_hz') + ' - ' + $t('master_data.high_hz')"
              />
            </th>
            <th class="col-20">
              <ColumnHeaderRangeFilter 
                :title="$t('master_data.high_hz')" 
                v-model="columnFilters.hzRange" 
                :filterTitle="$t('master_data.low_hz') + ' - ' + $t('master_data.high_hz')"
              />
            </th>
            <th class="col-25">
              <ColumnHeaderFilter :title="$t('common.description')" v-model="columnFilters.description" :placeholder="$t('common.search')" />
            </th>
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="visibleItems.length === 0">
            <td :colspan="crud.showIdColumn.value ? 6 : 5" class="empty-state">{{ $t('common.no_data') }}</td>
          </tr>
          <tr v-for="item in visibleItems" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><strong>{{ item.name }}</strong></td>
            <td><span class="badge secondary-badge">{{ item.low_hz }}</span></td>
            <td><span class="badge secondary-badge">{{ item.high_hz }}</span></td>
            <td>{{ item.description || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons
                :table-supports-metadata="meta.tableSupportsMetadata.value"
                :has-metadata="!!meta.presence.value[item.id]"
                :missing-forms="meta.missing.value[item.id] || []"
                @view-metadata="meta.openView(item)"
                @edit-metadata="meta.openEdit(item)" @edit="crud.openEditDialog(item.id, () => populateForm(item))" @delete="confirmAndDelete(item.id)" />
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
          <input type="text" v-model="formData.name" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" />
          <BaseInputError :message="crud.fieldErrors.value.name" />
        </div>
        <div class="form-group flex-gap-10">
          <div class="flex-1">
            <label>{{ $t('master_data.low_hz') }} *</label>
            <input type="number" step="0.1" min="0" v-model.number="formData.low_hz" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.low_hz }" />
            <BaseInputError :message="crud.fieldErrors.value.low_hz" />
          </div>
          <div class="flex-1">
            <label>{{ $t('master_data.high_hz') }} *</label>
            <input type="number" step="0.1" min="0" v-model.number="formData.high_hz" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.high_hz }" />
            <BaseInputError :message="crud.fieldErrors.value.high_hz" />
          </div>
        </div>
        <div class="form-group">
          <label>{{ $t('common.description') }}</label>
          <textarea v-model="formData.description" rows="4" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.description }"></textarea>
          <BaseInputError :message="crud.fieldErrors.value.description" />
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
import { useAuth } from '@/composables/useAuth'
import { useBands } from '@/composables/useBands'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'

import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'
import ColumnHeaderRangeFilter from '@/components/table/ColumnHeaderRangeFilter.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import MetadataHeaderActions from '@/components/domain/metadata/MetadataHeaderActions.vue'
import MetadataModals from '@/components/domain/metadata/MetadataModals.vue'
import { useManualMetadata } from '@/composables/useManualMetadata'

const { t } = useI18n()
const items = ref([])
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const columnFilters = ref({
  name: '',
  description: '',
  hzRange: { min: null, max: null } 
})

const filteredItems = computed(() => {
  return items.value.filter(item => {
    if (columnFilters.value.name && !item.name.toLowerCase().includes(columnFilters.value.name.toLowerCase())) return false
    if (columnFilters.value.description && (!item.description || !item.description.toLowerCase().includes(columnFilters.value.description.toLowerCase()))) return false

    const minFilter = columnFilters.value.hzRange.min
    const maxFilter = columnFilters.value.hzRange.max
    if (minFilter !== null && item.low_hz < minFilter) return false
    if (maxFilter !== null && item.high_hz > maxFilter) return false
    
    return true
  })
})

const meta = useManualMetadata('frequencyband', items)
const visibleItems = computed(() => meta.applyFilter(filteredItems.value))

const formData = ref({ name: '', description: '', low_hz: 0, high_hz: 0 })
const lab = useBands()
const auth = useAuth()

const resetForm = () => { formData.value = { name: '', description: '', low_hz: 0, high_hz: 0 } }
const populateForm = (item) => { formData.value = { ...item } }

const loadData = async () => {
  try {
    const response = await api.get('frequency-bands/')
    items.value = response.data
  } catch (error) { reportApiError(error) }
  lab.loadBands('frequency-bands/in-use/')
}

const saveRecord = async () => {
  crud.clearErrors()
  let hasErrors = false

  if (!formData.value.name || formData.value.name.trim() === '') {
    crud.fieldErrors.value.name = t('errors.required_field'); hasErrors = true
  }
  if (formData.value.low_hz === null || formData.value.low_hz === '') {
    crud.fieldErrors.value.low_hz = t('errors.required_field'); hasErrors = true
  }
  if (formData.value.high_hz === null || formData.value.high_hz === '') {
    crud.fieldErrors.value.high_hz = t('errors.required_field'); hasErrors = true
  }

  if (hasErrors) return

  try {
    if (crud.isEditing.value) {
      await api.put(`frequency-bands/${crud.editingId.value}/`, formData.value)
    } else {
      await api.post('frequency-bands/', formData.value)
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
      await api.delete(`frequency-bands/${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `frequency-bands/${id}/delete-preview/` })
}

onMounted(() => {
  loadData()
  meta.init()
})
</script>

<style scoped>
.bands-state { border-left: 3px solid var(--border); padding-left: var(--space-3); }
.bands-state.on { border-left-color: var(--accent); }
.bands-link { margin-left: var(--space-2); }
</style>
