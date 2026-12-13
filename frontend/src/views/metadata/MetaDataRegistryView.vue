<template>
  <div class="category-manager">
    <div class="page-header">
      <h1>{{ $t('nav.registry_setup') }}</h1>
      <div class="header-actions">
        <button class="btn-primary" data-tour="crud-add" @click="openAddDialog"><AppIcon name="plus" /> {{ $t('views.registry.add_button') }}</button>
      </div>
    </div>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th class="col-30">
              <ColumnHeaderFilter 
                :title="$t('views.registry.target_table')" 
                v-model="columnFilters.target_table" 
                :placeholder="$t('common.search')" 
              />
            </th>
            <th class="col-40">
              <ColumnHeaderMultiFilter 
                :title="$t('views.registry.allowed_categories')" 
                v-model="columnFilters.categories" 
                :options="categories"
                :placeholder="$t('common.search')" 
                :filterTitle="$t('common.must_include')"
              />
            </th>
            <th class="col-15">
              <ColumnHeaderSelectFilter 
                :title="$t('views.registry.active')" 
                v-model="columnFilters.is_active" 
                :options="activeOptions"
                :placeholder="$t('master_data.none')" 
              />
            </th>
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="filteredGroupedItems.length === 0">
            <td colspan="4" class="empty-state">{{ $t('common.no_data') }}</td>
          </tr>
          <tr v-for="group in filteredGroupedItems" :key="group.target_table">
            <td><strong>{{ group.tableName }}</strong></td>
            
            <td>
              <div class="badge-container">
                <span class="badge category-badge" v-for="catId in group.categories" :key="catId"
                      :class="{ 'is-required': group.required.includes(catId) }"
                      :title="group.required.includes(catId) ? $t('views.registry.required_title') : null">
                  {{ getCategoryName(catId) }}<template v-if="group.required.includes(catId)"> · {{ $t('views.registry.required_short') }}</template>
                </span>
              </div>
            </td>
            
            <td>
              <span :style="{ color: group.isActive ? 'var(--success-text)' : 'var(--danger-text)', fontWeight: 'bold' }">
                {{ group.isActive ? $t('common.yes') : $t('common.no') }}
              </span>
            </td>
            <td class="actions-cell">
              <button class="btn-icon" @click="openEditDialog(group)" :title="$t('actions.edit')"><AppIcon name="pencil" /></button>
              <button class="btn-icon" @click="confirmAndDelete(group)" :title="$t('actions.delete')"><AppIcon name="trash" /></button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseModal 
      :isOpen="isDialogOpen" 
      :title="isEditing ? $t('views.registry.edit_title') : $t('views.registry.add_title')"
      customClass="large-modal"
      @close="closeDialog"
    >
      <form @submit.prevent="saveRecord">
        
        <div class="form-group">
          <label>{{ $t('views.registry.target_table') }} *</label>
          <div class="searchable-select" v-click-outside="() => showTableDropdown = false">
            <input 
              type="text" 
              v-model="tableSearchQuery" 
              class="form-control"
              :class="{ 'input-invalid': fieldErrorTable }"
              @focus="showTableDropdown = true"
              :disabled="isEditing"
              :placeholder="$t('views.registry.search_table')" 
            />
            <ul v-if="showTableDropdown && !isEditing" class="dropdown-list">
              <li v-for="ct in filteredContentTypes" :key="ct.id" role="option" tabindex="0" @keydown.enter.self.prevent="selectTargetTable(ct)" @keydown.space.self.prevent="selectTargetTable(ct)" @click="selectTargetTable(ct)">
                {{ tableLabel(ct.model) }}
              </li>
              <li v-if="filteredContentTypes.length === 0" class="no-results">{{ $t('views.registry.no_tables_found') }}</li>
            </ul>
          </div>
          <BaseInputError :message="fieldErrorTable" />
        </div>

        <div class="form-group inline-flex">
          <input type="checkbox" v-model="formData.is_active" id="isActive" />
          <label for="isActive">{{ $t('views.registry.set_all_active') }}</label>
        </div>

        <BaseTransferList
          v-model="formData.selected_categories"
          :options="categories"
          :leftTitle="$t('views.registry.available_categories')"
          :rightTitle="$t('views.registry.assigned_categories')"
          :searchPlaceholder="$t('common.search')"
        />

        <fieldset v-if="formData.selected_categories.length" class="required-box" data-tour="registry-required">
          <legend>{{ $t('views.registry.required_legend') }}</legend>
          <label v-for="catId in formData.selected_categories" :key="catId" class="checkbox-label">
            <input v-model="formData.required_categories" type="checkbox" :value="catId" />
            {{ getCategoryName(catId) }}
          </label>
          <p class="hint-text">{{ $t('views.registry.required_hint') }}</p>
        </fieldset>

        <div class="modal-actions mt-20">
          <button type="button" class="btn-secondary" @click="closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary" :disabled="!formData.target_table">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseTransferList from '@/components/ui/BaseTransferList.vue'

import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'
import ColumnHeaderMultiFilter from '@/components/table/ColumnHeaderMultiFilter.vue'
import ColumnHeaderSelectFilter from '@/components/table/ColumnHeaderSelectFilter.vue'

const { t, te } = useI18n()
const { requireConfirmation } = useGlobalModal()

const rawRegistryItems = ref([])
const categories = ref([])
const contentTypes = ref([])

const columnFilters = ref({
  target_table: '',
  categories: [],
  is_active: ''
})

const isDialogOpen = ref(false)
const isEditing = ref(false)
const fieldErrorTable = ref('')

const showTableDropdown = ref(false)
const tableSearchQuery = ref('')

const formData = ref({ target_table: null, selected_categories: [], original_registry_items: [], is_active: true, required_categories: [] })

const activeOptions = computed(() => [
  { value: 'true', label: t('common.yes') },
  { value: 'false', label: t('common.no') }
])

const loadData = async () => {
  try {
    const [resReg, resCats, resCt] = await Promise.all([
      api.get('metadata/registry/'),
      api.get('category/metadata-group/'),
      api.get('content-types/') 
    ])
    rawRegistryItems.value = resReg.data
    categories.value = resCats.data
    contentTypes.value = resCt.data
  } catch (error) { reportApiError(error) }
}

const groupedRegistry = computed(() => {
  const groups = {}
  rawRegistryItems.value.forEach(item => {
    if (!groups[item.target_table]) {
      groups[item.target_table] = { target_table: item.target_table, tableName: getTableName(item.target_table), categories: [], registryItems: [], isActive: item.is_active, required: [] }
    }
    groups[item.target_table].categories.push(item.allowed_category)
    if (item.is_required) groups[item.target_table].required.push(item.allowed_category)
    groups[item.target_table].registryItems.push(item)
  })
  return Object.values(groups)
})

const filteredGroupedItems = computed(() => {
  return groupedRegistry.value.filter(group => {
    if (columnFilters.value.target_table) {
      const q = columnFilters.value.target_table.toLowerCase()
      if (!group.tableName.toLowerCase().includes(q)) return false
    }

    if (columnFilters.value.categories && columnFilters.value.categories.length > 0) {
      const hasAllRequired = columnFilters.value.categories.every(reqId => group.categories.includes(reqId))
      if (!hasAllRequired) return false
    }

    if (columnFilters.value.is_active !== '') {
      const isFilterActive = columnFilters.value.is_active === 'true'
      if (group.isActive !== isFilterActive) return false
    }

    return true
  })
})

const usedTableIds = computed(() => groupedRegistry.value.map(group => group.target_table))

const filteredContentTypes = computed(() => {
  const availableCts = contentTypes.value.filter(ct => !usedTableIds.value.includes(ct.id))
  if (!tableSearchQuery.value) return availableCts
  const query = tableSearchQuery.value.toLowerCase()
  return availableCts.filter(ct => ct.model.toLowerCase().includes(query) || tableLabel(ct.model).toLowerCase().includes(query))
})

const selectTargetTable = (ct) => {
  formData.value.target_table = ct.id
  tableSearchQuery.value = tableLabel(ct.model)
  showTableDropdown.value = false
  fieldErrorTable.value = ''
}

const vClickOutside = {
  mounted(el, binding) {
    el.clickOutsideEvent = function(event) {
      if (!(el === event.target || el.contains(event.target))) { binding.value(event) }
    }
    document.body.addEventListener('click', el.clickOutsideEvent)
  },
  unmounted(el) { document.body.removeEventListener('click', el.clickOutsideEvent) }
}

const tableLabel = (model) => (te(`views.registry.tables.${model}`) ? t(`views.registry.tables.${model}`) : model)
const getTableName = (id) => { const ct = contentTypes.value.find(c => c.id === id); return ct ? tableLabel(ct.model) : t('common.unknown') }
const getCategoryName = (id) => { const cat = categories.value.find(c => c.id === id); return cat ? cat.name : t('common.unknown') }

const openAddDialog = () => {
  fieldErrorTable.value = ''
  isEditing.value = false
  tableSearchQuery.value = ''
  formData.value = { target_table: null, selected_categories: [], original_registry_items: [], is_active: true, required_categories: [] }
  isDialogOpen.value = true
}

const openEditDialog = (group) => {
  fieldErrorTable.value = ''
  isEditing.value = true
  tableSearchQuery.value = group.tableName
  formData.value = { target_table: group.target_table, selected_categories: [...group.categories], original_registry_items: [...group.registryItems], is_active: group.isActive, required_categories: [...group.required] }
  isDialogOpen.value = true
}

const closeDialog = () => { isDialogOpen.value = false }

const saveRecord = async () => {
  fieldErrorTable.value = ''
  if (!formData.value.target_table) { fieldErrorTable.value = t('errors.required_field'); return }

  try {
    const tableId = formData.value.target_table
    const currentCats = formData.value.selected_categories
    const oldItems = formData.value.original_registry_items
    const oldCatIds = oldItems.map(item => item.allowed_category)

    const toAdd = currentCats.filter(id => !oldCatIds.includes(id))
    const toRemoveItems = oldItems.filter(item => !currentCats.includes(item.allowed_category))
    const toKeepItems = oldItems.filter(item => currentCats.includes(item.allowed_category))

    const apiCalls = []

    toRemoveItems.forEach(item => { apiCalls.push(api.delete(`metadata/registry/${item.id}/`)) })
    const required = (catId) => formData.value.required_categories.includes(catId)
    toAdd.forEach(catId => { apiCalls.push(api.post('metadata/registry/', { target_table: tableId, allowed_category: catId, is_active: formData.value.is_active, is_required: required(catId), description: 'Assigned via UI' })) })
    toKeepItems.forEach(item => {
      const changes = {}
      if (item.is_active !== formData.value.is_active) changes.is_active = formData.value.is_active
      if (Boolean(item.is_required) !== required(item.allowed_category)) changes.is_required = required(item.allowed_category)
      if (Object.keys(changes).length) { apiCalls.push(api.patch(`metadata/registry/${item.id}/`, changes)) }
    })

    await Promise.all(apiCalls)
    closeDialog()
    await loadData()
  } catch (error) { reportApiError(error) }
}

const confirmAndDelete = (group) => {
  requireConfirmation(async () => {
    try {
      const apiCalls = group.registryItems.map(item => api.delete(`metadata/registry/${item.id}/`))
      await Promise.all(apiCalls)
      await loadData()
    } catch (error) { reportApiError(error) }
  })
}

onMounted(() => { loadData() })
</script>
<style scoped>
.required-box { margin-top: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); padding: var(--space-2) var(--space-3); }
.required-box legend { font-weight: var(--fw-semibold); font-size: var(--fs-sm); padding: 0 4px; }
.required-box .checkbox-label { display: flex; align-items: center; gap: 8px; font-weight: normal; }
.category-badge.is-required { border: 1px solid var(--warning); }
</style>
