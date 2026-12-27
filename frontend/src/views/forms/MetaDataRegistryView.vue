<template>
  <div class="category-manager">
    <div class="page-header">
      <h1>{{ $t('nav.registry_setup') }}</h1>
      <div class="header-actions">
        <button v-if="canEdit" class="btn-primary" data-tour="crud-add" @click="openAddDialog">
          <AppIcon name="plus" /> {{ $t('views.registry.add_button') }}
        </button>
      </div>
    </div>

    <p class="page-lead">{{ $t('views.registry.lead') }}</p>
    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <SortHeader class="col-30" :list="list" column="name" :title="$t('views.registry.target_table')" />
            <SortHeader class="col-40" :list="list" column="categories" :title="$t('views.registry.allowed_categories')" />
            <SortHeader class="col-15" :list="list" column="active" :title="$t('views.registry.active')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="group in list.rows.value" :key="group.target_table">
            <td><RowName :name="group.tableName" @open="openEditDialog(group)" /></td>

            <td>
              <div class="badge-container">
                <span class="badge category-badge" v-for="category in group.categories" :key="category"
                      :class="{ 'is-required': group.required.includes(category) }"
                      :title="group.required.includes(category) ? $t('views.registry.required_title') : null">
                  {{ getCategoryName(category) }}<template v-if="group.required.includes(category)"> · {{ $t('views.registry.required_short') }}</template>
                </span>
              </div>
            </td>

            <td>
              <span :style="{ color: group.isActive ? 'var(--success-text)' : 'var(--danger-text)', fontWeight: 'bold' }">
                {{ group.isActive ? $t('common.yes') : $t('common.no') }}
              </span>
            </td>
            <td class="actions-cell">
              <button v-if="canEdit" class="btn-icon" @click="openEditDialog(group)" :title="$t('actions.edit')"><AppIcon name="pencil" /></button>
              <button v-if="auth.can('metadata', 'delete')" class="btn-icon" @click="confirmAndDelete(group)" :title="$t('actions.delete')">
                <AppIcon name="trash" />
              </button>
            </td>
          </tr>
          <ListEnd :list="list" />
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
          <div ref="tablePicker" class="searchable-select">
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
              <li v-for="type in filteredContentTypes" :key="type.id" role="option" tabindex="0" @keydown.enter.self.prevent="selectTargetTable(type)"
                  @keydown.space.self.prevent="selectTargetTable(type)" @click="selectTargetTable(type)">
                {{ tableLabel(type.model) }}
              </li>
              <li v-if="filteredContentTypes.length === 0" class="no-results">{{ $t('views.registry.no_tables_found') }}</li>
            </ul>
          </div>
          <BaseInputError :message="fieldErrorTable" />
        </div>

        <div class="form-group inline-flex">
          <label class="checkbox-label">
            <input id="isActive" v-model="formData.is_active" type="checkbox" /> {{ $t('views.registry.set_all_active') }}
          </label>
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
          <label v-for="category in formData.selected_categories" :key="category" class="checkbox-label">
            <input v-model="formData.required_categories" type="checkbox" :value="category" />
            {{ getCategoryName(category) }}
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
import { useDropdown } from '@/composables/useDropdown'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseTransferList from '@/components/ui/BaseTransferList.vue'

import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import { useAuth } from '@/composables/useAuth'
import { useList } from '@/composables/useList'
import { nameById, tableName } from '@/utils/ui/recordNames'

const { t, te } = useI18n()
const auth = useAuth()
const canEdit = computed(() => auth.can('metadata', 'edit'))
const { requireConfirmation } = useGlobalModal()

const rawRegistryItems = ref([])
const categories = ref([])
const contentTypes = ref([])

const isDialogOpen = ref(false)
const isEditing = ref(false)
const fieldErrorTable = ref('')

const { open: showTableDropdown, root: tablePicker } = useDropdown()
const tableSearchQuery = ref('')

const emptyForm = () => ({ target_table: null, selected_categories: [], original_registry_items: [], is_active: true, required_categories: [] })
const formData = ref(emptyForm())

const loadData = async () => {
  try {
    const [registry, allCategories, tables] = await Promise.all([
      api.get('metadata/registry/'),
      api.get('category/metadata-group/'),
      api.get('content-types/')
    ])
    rawRegistryItems.value = registry.data
    categories.value = allCategories.data
    contentTypes.value = tables.data
  } catch (error) { reportApiError(error) }
}

const groupedRegistry = computed(() => {
  const groups = {}
  rawRegistryItems.value.forEach(item => {
    groups[item.target_table] ||= {
      target_table: item.target_table, tableName: getTableName(item.target_table), categories: [], registryItems: [],
      isActive: item.is_active, required: []
    }
    const group = groups[item.target_table]
    group.categories.push(item.allowed_category)
    if (item.is_required) group.required.push(item.allowed_category)
    group.registryItems.push(item)
  })
  return Object.values(groups)
})

const list = useList(groupedRegistry, {
  columns: {
    name: group => group.tableName,
    categories: group => group.categories.map(getCategoryName),
    active: group => t(group.isActive ? 'common.yes' : 'common.no')
  }
})

const usedTableIds = computed(() => groupedRegistry.value.map(group => group.target_table))

const filteredContentTypes = computed(() => {
  const free = contentTypes.value.filter(type => !usedTableIds.value.includes(type.id))
  const query = tableSearchQuery.value.toLowerCase()
  return free.filter(type => [type.model, tableLabel(type.model)].some(name => name.toLowerCase().includes(query)))
})

const selectTargetTable = (table) => {
  formData.value.target_table = table.id
  tableSearchQuery.value = tableLabel(table.model)
  showTableDropdown.value = false
  fieldErrorTable.value = ''
}

const tableLabel = (model) => tableName(model, t, te)
const getTableName = (id) => {
  const table = contentTypes.value.find(type => type.id === id)
  return table ? tableLabel(table.model) : t('common.unknown')
}
const getCategoryName = (id) => nameById(categories.value, id, t('common.unknown'))

const openAddDialog = () => {
  fieldErrorTable.value = ''
  isEditing.value = false
  tableSearchQuery.value = ''
  formData.value = emptyForm()
  isDialogOpen.value = true
}

const openEditDialog = (group) => {
  fieldErrorTable.value = ''
  isEditing.value = true
  tableSearchQuery.value = group.tableName
  formData.value = {
    target_table: group.target_table,
    selected_categories: [...group.categories],
    original_registry_items: [...group.registryItems],
    is_active: group.isActive,
    required_categories: [...group.required]
  }
  isDialogOpen.value = true
}

const closeDialog = () => { isDialogOpen.value = false }

const addCategory = (category, form) => api.post('metadata/registry/', {
  target_table: form.target_table,
  allowed_category: category,
  is_active: form.is_active,
  is_required: form.required_categories.includes(category),
  description: 'Assigned via UI'
})

const removeItem = (item) => api.delete(`metadata/registry/${item.id}/`)

const updateItem = (item, form) => {
  const isRequired = form.required_categories.includes(item.allowed_category)
  const changes = {}
  if (item.is_active !== form.is_active) changes.is_active = form.is_active
  if (Boolean(item.is_required) !== isRequired) changes.is_required = isRequired
  return Object.keys(changes).length ? api.patch(`metadata/registry/${item.id}/`, changes) : null
}

const sendChanges = (form) => {
  const stored = form.original_registry_items
  const storedCategories = stored.map(item => item.allowed_category)
  const isKept = (item) => form.selected_categories.includes(item.allowed_category)
  return Promise.all([
    ...stored.filter(item => !isKept(item)).map(removeItem),
    ...form.selected_categories.filter(category => !storedCategories.includes(category)).map(category => addCategory(category, form)),
    ...stored.filter(isKept).map(item => updateItem(item, form))
  ])
}

const saveRecord = async () => {
  fieldErrorTable.value = ''
  if (!formData.value.target_table) { fieldErrorTable.value = t('errors.required_field'); return }
  try {
    await sendChanges(formData.value)
    closeDialog()
    await loadData()
  } catch (error) { reportApiError(error) }
}

const confirmAndDelete = (group) => {
  requireConfirmation(async () => {
    try {
      await Promise.all(group.registryItems.map(removeItem))
      await loadData()
    } catch (error) { reportApiError(error) }
  })
}

onMounted(() => { loadData() })
</script>
<style scoped>
.required-box { margin-top: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); padding: var(--space-2) var(--space-3); }
.required-box legend { font-weight: var(--fw-semibold); font-size: var(--fs-sm); padding: 0 4px; }
.checkbox-label { display: flex; align-items: center; gap: 8px; font-weight: normal; }
.category-badge.is-required { border: 1px solid var(--warning); }
</style>
