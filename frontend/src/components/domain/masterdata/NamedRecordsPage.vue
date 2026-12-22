<template>
  <div class="category-manager">
    <CrudHeader 
      :title="$t(titleKey)" 
      @add="crud.openAddDialog(resetForm)"
    >
      <MetadataHeaderActions :meta="meta" />
    </CrudHeader>

    <p class="page-lead" data-testid="masterdata-hint">{{ $t(hintKey) }}</p>

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader class="col-30" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader v-if="list.has('category')" class="col-20" :list="list" column="category" :title="$t('master_data.category')" />
            <SortHeader v-if="list.has('description')" class="col-35" :list="list" column="description" :title="$t('common.description')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in list.rows.value" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><RowName :name="item.name" @open="crud.openEditDialog(item.id, () => populateForm(item))" /></td>
            <td v-if="list.has('category')"><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            <td v-if="list.has('description')">{{ item.description || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons
                :item="item"
                :table-supports-metadata="meta.tableSupportsMetadata.value"
                :has-metadata="!!meta.presence.value[item.id]"
                :missing-forms="meta.missing.value[item.id] || []"
                @view-metadata="meta.openView(item)"
                @edit-metadata="meta.openEdit(item)" 
                @edit="crud.openEditDialog(item.id, () => populateForm(item))"
                @delete="confirmAndDelete(item.id)"
              />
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
        <div class="form-row form-columns">
          <div class="form-group flex-1">
            <label>{{ $t('common.name') }} *</label>
            <input 
              type="text" 
              v-model="formData.name" 
              class="form-control"
              :class="{ 'input-invalid': crud.fieldErrors.value.name }"
            />
            <BaseInputError :message="crud.fieldErrors.value.name" />
          </div>

          <div class="form-group flex-1">
            <label>{{ $t('master_data.category') }}</label>
            <BaseSearchSelect 
              v-model="formData.category" :category="entity"
              :options="categories" 
              :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />
          </div>
        </div>

        <div class="form-group">
          <label>{{ $t('common.description') }}</label>
          <textarea 
            v-model="formData.description" 
            rows="3"
            class="form-control"
            :class="{ 'input-invalid': crud.fieldErrors.value.description }"
          ></textarea>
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
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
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

const props = defineProps({
  entity: { type: String, required: true },
  endpoint: { type: String, required: true },
  categoryEndpoint: { type: String, required: true },
  titleKey: { type: String, required: true },
  hintKey: { type: String, required: true }
})

const { t } = useI18n()
const items = ref([])
const categories = ref([]) 
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const getCategoryName = (id) => {
  const cat = categories.value.find(c => c.id === id)
  return cat ? cat.name : '-'
}

const meta = useManualMetadata(props.entity, items)
const list = useList(computed(() => meta.applyFilter(items.value)), {
  columns: {
    name: item => item.name,
    category: item => item.category ? getCategoryName(item.category) : null,
    description: item => item.description
  },
  facets: { category: 'master_data.category' },
  narrowed: () => meta.filterState.value.isActive || meta.onlyIncomplete.value
})

const formData = ref({ name: '', category: null, description: '' })

const resetForm = () => { 
  formData.value = { name: '', category: null, description: '' } 
}

const populateForm = (item) => { 
  formData.value = { 
    name: item.name, 
    category: item.category || null, 
    description: item.description || '' 
  } 
}

const loadData = async () => {
  try {
    const [resItems, resCats] = await Promise.all([
      api.get(props.endpoint),
      api.get(props.categoryEndpoint)
    ])
    items.value = resItems.data
    categories.value = resCats.data
  } catch (error) { reportApiError(error) }
}

const saveRecord = async () => {
  crud.clearErrors()
  let hasError = false

  if (!formData.value.name || formData.value.name.trim() === '') {
    crud.fieldErrors.value.name = t('errors.required_field')
    hasError = true
  }

  if (hasError) return

  try {
    if (crud.isEditing.value) {
      await api.put(`${props.endpoint}${crud.editingId.value}/`, formData.value)
    } else {
      await api.post(props.endpoint, formData.value)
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
      await api.delete(`${props.endpoint}${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `${props.endpoint}${id}/delete-preview/` })
}

onMounted(() => {
  loadData()
  meta.init()
})
</script>