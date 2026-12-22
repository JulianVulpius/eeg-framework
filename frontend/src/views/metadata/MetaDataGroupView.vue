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

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader class="col-20" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader v-if="list.has('category')" class="col-15" :list="list" column="category" :title="$t('views.metadata.category')" />
            <SortHeader class="col-30" :list="list" column="questions" :title="$t('views.metadata.assigned_definitions')" />
            <SortHeader v-if="list.has('description')" class="col-20" :list="list" column="description" :title="$t('common.description')" />
            <SortHeader v-if="showCreator" class="col-15" :list="list" column="creator" :title="$t('common.creator')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in list.rows.value" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><RowName :name="item.name" level="view" @open="build(item.id)" /></td>
            <td v-if="list.has('category')"><span v-if="item.category" class="badge category-badge">{{ getGroupCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            <td>
              <div class="badge-container">
                <span class="badge secondary-badge" v-for="defId in (item.assigned_definitions || []).slice(0, SHOWN_QUESTIONS)" :key="defId">
                  {{ getDefinitionName(defId) }}
                </span>
                <span v-if="(item.assigned_definitions || []).length > SHOWN_QUESTIONS" class="text-muted" :title="item.assigned_definitions.slice(SHOWN_QUESTIONS).map(getDefinitionName).join(', ')">+{{ item.assigned_definitions.length - SHOWN_QUESTIONS }}</span>
                <span v-if="!item.assigned_definitions || item.assigned_definitions.length === 0" class="text-muted">-</span>
              </div>
            </td>
            <td v-if="list.has('description')">{{ item.description }}</td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons
                :item="item" :extra="[
                  { key: 'form-export', icon: 'download', label: $t('form_file.export'), run: () => exportForm(item) },
                  canEditForms && { key: 'form-duplicate', icon: 'copy', label: $t('form_file.duplicate'), run: () => duplicateForm(item) }
                ]"
                @edit="build(item.id)" @delete="confirmAndDelete(item.id)"
              />
            </td>
          </tr>
          <ListEnd :list="list" />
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

    <BaseModal :isOpen="crud.isDialogOpen.value" :title="crud.dialogTitle.value" @close="crud.closeDialog">
      <form data-testid="form-dialog" @submit.prevent="saveRecord">
        <div class="form-group">
          <label for="form-name">{{ $t('common.name') }} *</label>
          <input id="form-name" v-model="formData.name" type="text" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" />
          <BaseInputError :message="crud.fieldErrors.value.name" />
        </div>
        <BaseSearchSelect v-model="formData.category" category="metadata-group" :options="groupCategories" :label="$t('views.metadata.category')" :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />
        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary" data-testid="form-save">{{ $t('form_builder.create') }}</button>
        </div>
      </form>
    </BaseModal>
  </div>
</template>

<script setup>
import { hasSeveralCreators } from '@/utils/creators'
import { ref, onMounted, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import { downloadBlob } from '@/utils/systemSettings'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import TemplatePicker from '@/components/domain/TemplatePicker.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'

import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import { useList } from '@/composables/useList'

const { t } = useI18n()
const items = ref([])
const showCreator = computed(() => hasSeveralCreators(items.value))
const groupCategories = ref([])
const definitions = ref([])
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const SHOWN_QUESTIONS = 4
const list = useList(items, {
  columns: {
    name: item => item.name,
    category: item => item.category ? getGroupCategoryName(item.category) : null,
    questions: item => (item.assigned_definitions || []).map(getDefinitionName),
    description: item => item.description,
    creator: item => item.creator
  },
  facets: { category: 'views.metadata.category' }
})

const router = useRouter()
const build = (id) => router.push(`/metadata/groups/${id}`)
const formData = ref({ name: '', category: null })
const resetForm = () => { formData.value = { name: '', category: null } }

const loadData = async () => {
  try {
    const [resGroups, resGroupCats, resDefs] = await Promise.all([
      api.get('metadata/groups/'), api.get('category/metadata-group/'), api.get('metadata/definitions/')
    ])
    items.value = resGroups.data
    groupCategories.value = resGroupCats.data
    definitions.value = resDefs.data
  } catch (error) { reportApiError(error) }
}

const getGroupCategoryName = (id) => { const cat = groupCategories.value.find(c => c.id === id); return cat ? cat.name : t('common.unknown') }
const getDefinitionName = (id) => { const def = definitions.value.find(d => d.id === id); return def ? def.name : `ID:${id}` }

const saveRecord = async () => {
  crud.clearErrors()
  const name = formData.value.name.trim()
  if (!name) {
    crud.fieldErrors.value.name = t('errors.required_field')
    return
  }
  try {
    const { data } = await api.post('metadata/groups/', { ...formData.value, name, description: '', definitions: [] })
    crud.closeDialog()
    build(data.id)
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
