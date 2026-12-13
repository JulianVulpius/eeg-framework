<template>
  <div class="page-manager">
    <CrudHeader :title="$t('nav.pages')" @add="crud.openAddDialog(resetForm)" />

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <th class="col-20">
              <ColumnHeaderFilter :title="$t('common.name')" v-model="columnFilters.name" :placeholder="$t('common.search')" />
            </th>
            <th class="col-15">
              <ColumnHeaderFilter :title="$t('master_data.category')" v-model="columnFilters.category" :placeholder="$t('common.search')" />
            </th>
            <th class="col-15">
              <ColumnHeaderFilter :title="$t('views.pages.scope')" v-model="columnFilters.scope" :placeholder="$t('common.search')" />
            </th>
            <th class="col-20">
              <ColumnHeaderFilter :title="$t('common.description')" v-model="columnFilters.description" :placeholder="$t('common.search')" />
            </th>
            <th v-if="showCreator" class="col-15">
              <ColumnHeaderFilter :title="$t('common.creator')" v-model="columnFilters.creator" :placeholder="$t('common.search')" />
            </th>
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="filteredItems.length === 0">
            <td :colspan="(crud.showIdColumn.value ? 7 : 6) - (showCreator ? 0 : 1)" class="empty-state">{{ $t('common.no_data') }}</td>
          </tr>
          <tr v-for="item in filteredItems" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><strong>{{ item.name }}</strong></td>
            <td><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            <td><span class="badge secondary-badge">{{ getScopeLabel(item.scope) }}</span></td>
            <td>{{ item.description || '-' }}</td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons :item="item" show-copy show-preview @preview="previewTarget = { kind: 'page', id: item.id, name: item.name }" @edit="crud.openEditDialog(item.id, () => populateForm(item))" @copy="copyRecord(item)" @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseModal :isOpen="crud.isDialogOpen.value" :title="crud.dialogTitle.value" @close="crud.closeDialog" customClass="large-modal">
      <form @submit.prevent="saveRecord">
        <div class="form-row form-columns">
          <div class="form-group" style="flex: 2;">
            <label>{{ $t('common.name') }} *</label>
            <input type="text" v-model="formData.name" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" />
            <BaseInputError :message="crud.fieldErrors.value.name" />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('master_data.category') }}</label>
            <BaseSearchSelect v-model="formData.category" category :options="categories" :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('views.pages.scope') }} *</label>
            <select v-model="formData.scope" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.scope }">
              <option v-for="opt in scopeOptions" :key="opt.id" :value="opt.id">{{ opt.name }}</option>
            </select>
            <BaseInputError :message="crud.fieldErrors.value.scope" />
          </div>
        </div>

        <div class="form-group mb-1-5rem">
          <label>{{ $t('common.description') }}</label>
          <textarea v-model="formData.description" rows="2" class="form-control"></textarea>
        </div>

        <div class="form-group">
          <label style="font-weight: bold; font-size: var(--fs-lg); border-bottom: 1px solid var(--border); padding-bottom: 5px;">{{ $t('views.pages.assign_components') }}</label>
          <BaseTransferList
            v-model="formData.components"
            :options="availableComponents"
            :leftTitle="$t('views.pages.available_components')"
            :rightTitle="$t('views.pages.selected_components')"
            :enableOrdering="true"
            :leftFilterFn="filterAvailableLogic"
            :rightFilterFn="filterSelectedLogic"
          >
            <template #left-filters>
              <BaseSearchSelect v-model="filterAvailable" :options="componentCategories" :placeholder="$t('views.metadata.search_category')" :nullLabel="$t('views.metadata.filter_category_all')" />
            </template>
            <template #right-filters>
              <BaseSearchSelect v-model="filterSelected" :options="componentCategories" :placeholder="$t('views.metadata.search_category')" :nullLabel="$t('views.metadata.filter_category_all')" />
            </template>
          </BaseTransferList>
        </div>

        <div class="modal-actions mt-2rem">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    <RunnerPreview v-if="previewTarget" :target="previewTarget" @close="previewTarget = null" />
  </div>
</template>

<script setup>
import { hasSeveralCreators } from '@/utils/creators'
import { ref, onMounted, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useCopy } from '@/composables/useCopy'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import BaseTransferList from '@/components/ui/BaseTransferList.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'

import TableActionButtons from '@/components/table/TableActionButtons.vue'
import RunnerPreview from '@/components/domain/runner/RunnerPreview.vue'
import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'

const { t } = useI18n()
const crud = useCrud()
const previewTarget = ref(null)
const { requireConfirmation } = useGlobalModal()

const items = ref([])
const showCreator = computed(() => hasSeveralCreators(items.value))
const categories = ref([])
const availableComponents = ref([])
const componentCategories = ref([]) 

const filterAvailable = ref(null)
const filterSelected = ref(null)

const scopeOptions = computed(() => [
  { id: 'ALL', name: t('views.pages.scope_all') },
  { id: 'SUBJECT', name: t('views.pages.scope_subject') },
  { id: 'ADMIN', name: t('views.pages.scope_admin') }
])

const columnFilters = ref({
  name: '',
  category: '',
  scope: '', 
  description: '',
  creator: ''
})

const filterAvailableLogic = (opt) => {
  if (!filterAvailable.value) return true
  return opt.category === filterAvailable.value
}

const filterSelectedLogic = (opt) => {
  if (!filterSelected.value) return true
  return opt.category === filterSelected.value
}

const getScopeLabel = (val) => {
  const scopeObj = scopeOptions.value.find(s => s.id === val)
  return scopeObj ? scopeObj.name : val
}

const filteredItems = computed(() => {
  return items.value.filter(item => {
    if (columnFilters.value.name && !item.name.toLowerCase().includes(columnFilters.value.name.toLowerCase())) return false
    
    if (columnFilters.value.category) {
      const cName = getCategoryName(item.category).toLowerCase()
      if (!cName.includes(columnFilters.value.category.toLowerCase())) return false
    }

    if (columnFilters.value.scope) {
      const sLabel = getScopeLabel(item.scope).toLowerCase()
      if (!sLabel.includes(columnFilters.value.scope.toLowerCase())) return false
    }

    if (columnFilters.value.creator) {
      const creatorName = String(item.creator || '').toLowerCase()
      if (!creatorName.includes(columnFilters.value.creator.toLowerCase())) return false
    }

    if (columnFilters.value.description && (!item.description || !item.description.toLowerCase().includes(columnFilters.value.description.toLowerCase()))) return false
    
    return true
  })
})

const formData = ref({ name: '', category: null, scope: 'ALL', description: '', components: [] })

const getCategoryName = (id) => {
  const cat = categories.value.find(c => c.id === id)
  return cat ? cat.name : '-'
}

const resetForm = () => { 
  formData.value = { name: '', category: null, scope: 'ALL', description: '', components: [] } 
  filterAvailable.value = null
  filterSelected.value = null
}

const populateForm = (item) => { 
  formData.value = { 
    name: item.name, 
    category: item.category, 
    scope: item.scope || 'ALL', 
    description: item.description || '', 
    components: item.components || [] 
  } 
  filterAvailable.value = null
  filterSelected.value = null 
}

const loadData = async () => {
  try {
    const [pageRes, catRes, compRes, compCatRes] = await Promise.all([
      api.get('pages/'), 
      api.get('category/page/'), 
      api.get('components/'),
      api.get('category/component/')
    ])
    items.value = pageRes.data
    categories.value = catRes.data
    availableComponents.value = compRes.data
    componentCategories.value = compCatRes.data
  } catch (error) { reportApiError(error) }
}

const saveRecord = async () => {
  crud.clearErrors()
  if (!formData.value.name) { crud.fieldErrors.value.name = t('errors.required_field'); return }
  try {
    if (crud.isEditing.value) {
      await api.put(`pages/${crud.editingId.value}/`, formData.value)
    } else {
      await api.post('pages/', formData.value)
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
      await api.delete(`pages/${id}/`)
      loadData() 
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `pages/${id}/delete-preview/` })
}

const { copyRecord } = useCopy('pages', loadData)

onMounted(loadData)
</script>