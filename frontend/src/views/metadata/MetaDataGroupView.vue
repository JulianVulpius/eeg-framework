<template>
  <div class="category-manager">
    <CrudHeader 
      :title="$t('nav.metadata_groups')" 
      @add="crud.openAddDialog(resetForm)" 
    >
      <TemplatePicker place="forms" @added="loadData" />
      <button v-if="canEditForms" type="button" class="btn-secondary" data-testid="form-import" @click="fileInput?.click()">
        {{ $t('form_file.import') }}
      </button>
      <input ref="fileInput" type="file" accept=".json,application/json" class="sr-only" tabindex="-1"
             aria-hidden="true" data-testid="form-import-file" @change="readFile" />
    </CrudHeader>

    <p class="page-lead forms-uses" data-testid="forms-uses">
      {{ $t('views.metadata.uses') }}
      <router-link v-if="auth.offers('/metadata/registry')" to="/metadata/registry" data-testid="forms-uses-registry">{{ $t('views.metadata.uses_registry') }}</router-link>
    </p>

    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <th class="col-20">
              <ColumnHeaderFilter :title="$t('common.name')" v-model="columnFilters.name" :placeholder="$t('common.search')" />
            </th>
            <th class="col-15">
              <ColumnHeaderFilter :title="$t('views.metadata.category')" v-model="columnFilters.category" :placeholder="$t('common.search')" />
            </th>
            <th class="col-20">{{ $t('views.metadata.assigned_definitions') }}</th>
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
            <td><span v-if="item.category" class="badge category-badge">{{ getGroupCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            <td>
              <div class="badge-container">
                <span class="badge secondary-badge" v-for="defId in (item.assigned_definitions || [])" :key="defId">
                  {{ getDefinitionName(defId) }}
                </span>
                <span v-if="!item.assigned_definitions || item.assigned_definitions.length === 0" class="text-muted">-</span>
              </div>
            </td>
            <td>{{ item.description }}</td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <div class="row-actions">
                <button type="button" class="btn-icon" :title="$t('form_file.export')" :aria-label="`${$t('form_file.export')}: ${item.name}`"
                        data-testid="form-export" @click="exportForm(item)">
                  <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12" /><path d="m7 10 5 5 5-5" /><path d="M5 21h14" /></svg>
                </button>
                <button v-if="canEditForms" type="button" class="btn-icon" :title="$t('form_file.duplicate')"
                        :aria-label="`${$t('form_file.duplicate')}: ${item.name}`" data-testid="form-duplicate" @click="duplicateForm(item)">
                  <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="12" height="12" rx="2" /><path d="M5 15V5a2 2 0 0 1 2-2h10" /></svg>
                </button>
                <TableActionButtons @edit="crud.openEditDialog(item.id, () => populateForm(item))" @delete="confirmAndDelete(item.id)" />
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseModal :isOpen="!!importPlan" :title="$t('form_file.preview_title')" @close="importPlan = null">
      <div v-if="importPlan" data-testid="form-import-preview">
        <p>
          {{ $t('form_file.preview_form', { name: importPlan.form }) }}
          <span v-if="importPlan.renamed" class="hint-text">{{ $t('form_file.renamed_form') }}</span>
        </p>
        <ul class="import-list">
          <li v-for="(question, index) in importPlan.questions" :key="index" :data-action="question.action">
            <span class="badge" :class="`badge-${question.action}`">{{ $t(`form_file.action_${question.action}`) }}</span>
            <strong>{{ question.name }}</strong>
            <span v-if="question.action === 'renamed'" class="hint-text"> – {{ $t('form_file.renamed_from', { name: question.original }) }}</span>
          </li>
        </ul>
        <p class="hint-text">{{ $t('form_file.preview_hint') }}</p>
        <div class="modal-actions mt-20">
          <button type="button" class="btn-secondary" @click="importPlan = null">{{ $t('actions.cancel') }}</button>
          <button type="button" class="btn-primary" :disabled="importing" data-testid="form-import-confirm" @click="confirmImport">{{ $t('form_file.confirm') }}</button>
        </div>
      </div>
    </BaseModal>

    <BaseModal 
      :isOpen="crud.isDialogOpen.value" 
      :title="crud.dialogTitle.value"
      customClass="large-modal"
      @close="crud.closeDialog"
    >
      <form @submit.prevent="saveRecord">
        <div class="form-row">
          <div class="form-group half-width">
            <label>{{ $t('common.name') }} *</label>
            <input type="text" v-model="formData.name" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" :placeholder="$t('modal.name_placeholder')" />
            <BaseInputError :message="crud.fieldErrors.value.name" />
          </div>

          <div class="form-group half-width">
            <BaseSearchSelect v-model="formData.category" category :options="groupCategories" :label="$t('views.metadata.category')" :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" :placeholder="$t('views.metadata.select_category')" />
          </div>
        </div>

        <div class="form-group">
          <label>{{ $t('common.description') }}</label>
          <textarea v-model="formData.description" rows="2" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.description }" :placeholder="$t('modal.desc_placeholder')"></textarea>
          <BaseInputError :message="crud.fieldErrors.value.description" />
        </div>

        <div class="info-banner"><AppIcon name="info" /> {{ $t('views.metadata.assigned_order_info') }}</div>

        <BaseTransferList
          v-model="formData.definitions"
          :options="definitions"
          :leftTitle="$t('views.metadata.available_definitions')"
          :rightTitle="$t('views.metadata.assigned_definitions')"
          :searchPlaceholder="$t('common.search')"
          :enableOrdering="true"
          :leftFilterFn="(item) => filterDefCategory ? item.category === filterDefCategory : true"
          :rightFilterFn="(item) => filterDefCategoryRight ? item.category === filterDefCategoryRight : true"
        >
          <template #left-filters>
            <div style="margin: 0 10px 10px 10px;">
              <BaseSearchSelect v-model="filterDefCategory" :options="defCategories" :placeholder="$t('views.metadata.search_category')" :nullLabel="$t('views.metadata.filter_category_all')" />
            </div>
          </template>
          <template #right-filters>
            <div style="margin: 0 10px 10px 10px;">
              <BaseSearchSelect v-model="filterDefCategoryRight" :options="defCategories" :placeholder="$t('views.metadata.search_category')" :nullLabel="$t('views.metadata.filter_category_all')" />
            </div>
          </template>
        </BaseTransferList>

        <div v-if="formData.definitions.length" class="required-section">
          <h4>{{ $t('views.metadata.required_title') }}</h4>
          <p class="hint-text">{{ $t('views.metadata.required_hint') }}</p>
          <label v-for="defId in formData.definitions" :key="'req' + defId" class="checkbox-label required-row">
            <input type="checkbox" :checked="!formData.optional_definitions.includes(defId)" @change="toggleRequired(defId, $event.target.checked)" />
            {{ getDefinitionName(defId) }}
          </label>
        </div>

        <div class="modal-actions mt-20">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>
  </div>
</template>

<script setup>
import { hasSeveralCreators } from '@/utils/creators'
import { ref, onMounted, computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import { downloadBlob } from '@/utils/systemSettings'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import BaseTransferList from '@/components/ui/BaseTransferList.vue'
import TemplatePicker from '@/components/domain/TemplatePicker.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'

import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'

const { t } = useI18n()
const items = ref([])
const showCreator = computed(() => hasSeveralCreators(items.value))
const groupCategories = ref([])
const definitions = ref([])
const defCategories = ref([])
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const columnFilters = ref({ name: '', category: '', description: '', creator: '' })

const filteredItems = computed(() => {
  return items.value.filter(item => {
    if (columnFilters.value.name && !item.name.toLowerCase().includes(columnFilters.value.name.toLowerCase())) return false
    if (columnFilters.value.category && !getGroupCategoryName(item.category).toLowerCase().includes(columnFilters.value.category.toLowerCase())) return false
    if (columnFilters.value.description && (!item.description || !item.description.toLowerCase().includes(columnFilters.value.description.toLowerCase()))) return false
    
    if (columnFilters.value.creator) {
      const creatorName = String(item.creator || '').toLowerCase()
      if (!creatorName.includes(columnFilters.value.creator.toLowerCase())) return false
    }

    return true
  })
})

const formData = ref({ name: '', category: null, description: '', definitions: [], optional_definitions: [] })

const filterDefCategory = ref(null)
const filterDefCategoryRight = ref(null)

const resetForm = () => { 
  formData.value = { name: '', category: null, description: '', definitions: [], optional_definitions: [] } 
  filterDefCategory.value = null; filterDefCategoryRight.value = null;
}
const populateForm = (item) => { 
  formData.value = {
    name: item.name, category: item.category, description: item.description,
    definitions: item.assigned_definitions ? [...item.assigned_definitions] : [],
    optional_definitions: (item.full_definitions || []).filter(d => d.is_required === false).map(d => d.id)
  } 
  filterDefCategory.value = null; filterDefCategoryRight.value = null;
}

const loadData = async () => {
  try {
    const [resGroups, resGroupCats, resDefs, resDefCats] = await Promise.all([
      api.get('metadata/groups/'), api.get('category/metadata-group/'),
      api.get('metadata/definitions/'), api.get('category/metadata/')
    ])
    items.value = resGroups.data; groupCategories.value = resGroupCats.data;
    definitions.value = resDefs.data; defCategories.value = resDefCats.data;
  } catch (error) { reportApiError(error) }
}

const getGroupCategoryName = (id) => { const cat = groupCategories.value.find(c => c.id === id); return cat ? cat.name : t('common.unknown') }
const toggleRequired = (defId, required) => {
  const optional = formData.value.optional_definitions.filter(id => id !== defId)
  if (!required) optional.push(defId)
  formData.value.optional_definitions = optional
}

const payload = () => ({
  ...formData.value,
  optional_definitions: formData.value.optional_definitions.filter(id => formData.value.definitions.includes(id))
})

const getDefinitionName = (id) => { const def = definitions.value.find(d => d.id === id); return def ? def.name : `ID:${id}` }

const saveRecord = async () => {
  crud.clearErrors()
  const trimmedName = formData.value.name.trim()
  if (!trimmedName) { crud.fieldErrors.value.name = t('errors.required_field'); return }
  
  if (items.value.some(item => item.name.toLowerCase() === trimmedName.toLowerCase() && item.id !== crud.editingId.value)) { crud.fieldErrors.value.name = t('errors.duplicate_entry'); return }

  try {
    formData.value.name = trimmedName
    if (crud.isEditing.value) {
      await api.put(`metadata/groups/${crud.editingId.value}/`, payload())
    } else {
      await api.post('metadata/groups/', payload())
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
      await api.delete(`metadata/groups/${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `metadata/groups/${id}/delete-preview/` })
}

const auth = useAuth()
const { showToast } = useToast()
const canEditForms = computed(() => auth.can('metadata', 'edit'))
const fileInput = ref(null)
const importPlan = ref(null)
const importContent = ref(null)
const importing = ref(false)

const exportForm = async (item) => {
  try {
    const res = await api.get(`metadata/groups/${item.id}/export/`, { responseType: 'blob' })
    const match = /filename="([^"]+)"/.exec(res.headers?.['content-disposition'] || '')
    downloadBlob(res.data, match ? match[1] : 'formular.eeg-form.json')
  } catch (error) { reportApiError(error) }
}

const duplicateForm = async (item) => {
  try {
    const res = await api.post(`metadata/groups/${item.id}/duplicate/`, {}, { hideToast: true })
    showToast(t('form_file.duplicated', { name: res.data.name, count: res.data.questions }), 'success')
    await loadData()
  } catch (error) {
    showToast(apiErrorMessage(error, t('form_file.failed')), 'error')
  }
}

const readFile = async (event) => {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  try {
    importContent.value = await file.text()
    const res = await api.post('metadata/form-import/', { content: importContent.value, dry_run: true }, { hideToast: true })
    importPlan.value = res.data
  } catch (error) {
    showToast(apiErrorMessage(error, t('form_file.failed')), 'error')
  }
}

const confirmImport = async () => {
  importing.value = true
  try {
    const res = await api.post('metadata/form-import/', { content: importContent.value }, { hideToast: true })
    const created = res.data.questions.filter(q => q.action !== 'reuse').length
    showToast(t('form_file.done', { name: res.data.form, created, reused: res.data.questions.length - created }), 'success')
    importPlan.value = null
    importContent.value = null
    await loadData()
  } catch (error) {
    showToast(apiErrorMessage(error, t('form_file.failed')), 'error')
  } finally {
    importing.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.required-section { margin-top: var(--space-5); }
.row-actions { display: flex; align-items: center; gap: var(--space-1); justify-content: flex-end; }
.import-list { list-style: none; padding: 0; margin: var(--space-3) 0; display: flex; flex-direction: column; gap: var(--space-2); }
.import-list li { display: flex; align-items: baseline; gap: var(--space-2); flex-wrap: wrap; }
.badge-new { background: var(--success-subtle); color: var(--success-text); }
.badge-reuse { background: var(--surface-3); color: var(--text-2); }
.badge-renamed { background: var(--warning-subtle); color: var(--warning-text); }
.required-section h4 { margin: 0 0 var(--space-1); }
.required-row { display: flex; align-items: center; gap: var(--space-2); font-weight: normal; padding: 2px 0; }
</style>
