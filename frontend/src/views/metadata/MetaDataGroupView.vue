<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.metadata_groups')" @add="openNew">
      <TemplatePicker place="forms" @added="loadData" />
      <button v-if="canEditForms" type="button" class="btn-secondary" data-testid="form-import" @click="fileInput?.click()">
        {{ $t('form_file.import') }}
      </button>
      <input ref="fileInput" type="file" accept=".json,application/json" class="sr-only" tabindex="-1"
             aria-hidden="true" data-testid="form-import-file" @change="readFile" />
    </CrudHeader>

    <p class="page-lead forms-uses" data-testid="forms-uses">
      {{ $t('views.metadata.uses') }}
      <router-link v-if="auth.offers('/metadata/registry')" to="/metadata/registry" data-testid="forms-uses-registry">
        {{ $t('views.metadata.uses_registry') }}
      </router-link>
    </p>

    <RecordTable :records="records" :actions="actionsOf" @edit="build">
      <template #columns>
        <SortHeader class="col-20" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader v-if="list.has('category')" class="col-15" :list="list" column="category" :title="$t('views.metadata.category')" />
        <SortHeader class="col-30" :list="list" column="questions" :title="$t('views.metadata.assigned_definitions')" />
        <SortHeader v-if="list.has('description')" class="col-20" :list="list" column="description" :title="$t('common.description')" />
        <SortHeader v-if="showCreator" class="col-15" :list="list" column="creator" :title="$t('common.creator')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.name" level="view" @open="build(item)" /></td>
        <td v-if="list.has('category')"><CategoryBadge :name="categoryName(item)" /></td>
        <td>
          <div class="badge-container">
            <span v-for="(question, index) in questionsOf(item).slice(0, SHOWN_QUESTIONS)" :key="index" class="badge badge-neutral">
              {{ question }}
            </span>
            <span v-if="questionsOf(item).length > SHOWN_QUESTIONS" class="text-muted" :title="questionsOf(item).slice(SHOWN_QUESTIONS).join(', ')">
              +{{ questionsOf(item).length - SHOWN_QUESTIONS }}
            </span>
            <span v-if="!questionsOf(item).length" class="text-muted">-</span>
          </div>
        </td>
        <td v-if="list.has('description')">{{ item.description }}</td>
        <td v-if="showCreator">{{ item.creator || '-' }}</td>
      </template>
    </RecordTable>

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
            <span v-if="question.action === 'renamed'" class="hint-text">: {{ $t('form_file.renamed_from', { name: question.original }) }}</span>
          </li>
        </ul>
        <p class="hint-text">{{ $t('form_file.preview_hint') }}</p>
        <div class="modal-actions mt-20">
          <button type="button" class="btn-secondary" @click="importPlan = null">{{ $t('actions.cancel') }}</button>
          <button type="button" class="btn-primary" :disabled="importing" data-testid="form-import-confirm" @click="confirmImport">
            {{ $t('form_file.confirm') }}
          </button>
        </div>
      </div>
    </BaseModal>

    <RecordDialog :crud="crud" testid="form" :saveLabel="$t('form_builder.create')" @save="save">
      <TextField id="form-name" v-model="form.name" :label="$t('common.name')" required :error="crud.fieldErrors.value.name" />
      <BaseSearchSelect v-model="form.category" category="metadata-group" :options="categories" :label="$t('views.metadata.category')"
                        :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />
    </RecordDialog>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import RecordDialog from '@/components/ui/RecordDialog.vue'
import TextField from '@/components/ui/TextField.vue'
import CategoryBadge from '@/components/table/CategoryBadge.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TemplatePicker from '@/components/domain/TemplatePicker.vue'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useRecordForm } from '@/composables/useRecordForm'
import { useRecords } from '@/composables/useRecords'
import { useToast } from '@/composables/useToast'
import { downloadBlob, fileNameOf } from '@/utils/files'
import { nameById } from '@/utils/recordNames'

const SHOWN_QUESTIONS = 4

const { t } = useI18n()
const router = useRouter()
const auth = useAuth()
const { showToast } = useToast()
const canEditForms = computed(() => auth.can('metadata', 'edit'))

const records = useRecords({
  endpoint: 'metadata/groups',
  related: { categories: 'category/metadata-group', definitions: 'metadata/definitions' },
  columns: {
    name: item => item.name,
    category: item => categoryName(item),
    questions: item => questionsOf(item),
    description: item => item.description,
    creator: item => item.creator
  },
  facets: { category: 'views.metadata.category' }
})
const { categories, definitions, list, showCreator, loadData } = records

const categoryName = (item) => item.category && nameById(categories.value, item.category, t('common.unknown'))
const questionsOf = (item) => (item.assigned_definitions || []).map(id => nameById(definitions.value, id, `ID:${id}`))

const build = (item) => router.push(`/metadata/groups/${item.id}`)
const { crud, form, openNew, save } = useRecordForm({
  endpoint: 'metadata/groups',
  empty: () => ({ name: '', category: null }),
  toPayload: ({ name, category }) => ({ name: name.trim(), category, description: '', definitions: [] }),
  onSaved: build
})

const actionsOf = (item) => ({
  extra: [
    { key: 'form-export', icon: 'download', label: t('form_file.export'), run: () => exportForm(item) },
    canEditForms.value && { key: 'form-duplicate', icon: 'copy', label: t('form_file.duplicate'), run: () => duplicateForm(item) }
  ]
})

const fileInput = ref(null)
const importPlan = ref(null)
const importContent = ref(null)
const importing = ref(false)

const exportForm = async (item) => {
  try {
    const response = await api.get(`metadata/groups/${item.id}/export/`, { responseType: 'blob' })
    downloadBlob(response.data, fileNameOf(response, 'formular.eeg-form.json'))
  } catch (error) { reportApiError(error) }
}

const duplicateForm = async (item) => {
  try {
    const response = await api.post(`metadata/groups/${item.id}/duplicate/`, {}, { hideToast: true })
    showToast(t('form_file.duplicated', { name: response.data.name, count: response.data.questions }), 'success')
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
    const response = await api.post('metadata/form-import/', { content: importContent.value, dry_run: true }, { hideToast: true })
    importPlan.value = response.data
  } catch (error) {
    showToast(apiErrorMessage(error, t('form_file.failed')), 'error')
  }
}

const confirmImport = async () => {
  importing.value = true
  try {
    const response = await api.post('metadata/form-import/', { content: importContent.value }, { hideToast: true })
    const created = response.data.questions.filter(question => question.action !== 'reuse').length
    showToast(t('form_file.done', { name: response.data.form, created, reused: response.data.questions.length - created }), 'success')
    importPlan.value = null
    importContent.value = null
    await loadData()
  } catch (error) {
    showToast(apiErrorMessage(error, t('form_file.failed')), 'error')
  } finally {
    importing.value = false
  }
}
</script>

<style scoped>
.import-list { list-style: none; padding: 0; margin: var(--space-3) 0; display: flex; flex-direction: column; gap: var(--space-2); }
.import-list li { display: flex; align-items: baseline; gap: var(--space-2); flex-wrap: wrap; }
.badge-new { background: var(--success-subtle); color: var(--success-text); }
.badge-reuse { background: var(--surface-3); color: var(--text-2); }
.badge-renamed { background: var(--warning-subtle); color: var(--warning-text); }
</style>
