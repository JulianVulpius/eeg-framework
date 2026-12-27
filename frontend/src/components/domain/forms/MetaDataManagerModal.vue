<template>
  <BaseModal ref="modal" :isOpen="isOpen" :title="title" customClass="large-modal" @close="$emit('close')">
    <div v-if="loading" class="loading-state">{{ $t('common.loading') }}</div>
    <template v-else>
      <div v-if="entries.length && mayEdit" class="modes">
        <button type="button" class="btn-secondary" :class="{ active: mode === 'view' }" @click="mode = 'view'">
          <AppIcon name="tag" /> {{ $t('metadata_tool.view') }}
        </button>
        <button type="button" class="btn-secondary" :class="{ active: mode === 'edit' }" @click="mode = 'edit'">
          <AppIcon name="pencil" /> {{ $t('metadata_tool.edit') }}
        </button>
      </div>

      <template v-if="mode === 'view'">
        <div v-if="!entries.length" class="empty-state">
          <p>{{ $t('common.no_data') }}</p>
          <button v-if="tableSupportsMetadata && mayEdit" type="button" class="btn-primary mt-2" @click="mode = 'edit'">
            <AppIcon name="plus" /> {{ $t('metadata_tool.add_new') }}
          </button>
        </div>
        <section v-for="entry in entries" :key="entry.id" class="form-card">
          <header class="card-head">
            <h4>{{ entry.name }}</h4>
            <span v-if="entry.isReadOnly" class="badge badge-info">{{ $t('metadata_tool.system') }}</span>
            <span v-if="entry.isLegacy" class="badge badge-warning">{{ $t('metadata_tool.legacy') }}</span>
          </header>
          <table class="data-table small-table">
            <tbody>
              <tr v-for="question in entry.questions" :key="question.id">
                <td class="col-40"><strong>{{ question.name }}</strong></td>
                <td :class="{ 'text-muted': !entry.answers[question.id] }">{{ shownAnswer(question, entry.answers[question.id]) }}</td>
              </tr>
            </tbody>
          </table>
        </section>
      </template>

      <template v-else>
        <section v-if="tableSupportsMetadata" class="add">
          <h3>{{ $t('metadata_tool.add_new') }}</h3>
          <div v-if="!draft" class="form-row">
            <div class="form-group flex-1">
              <label>{{ $t('metadata_tool.select_category') }}</label>
              <BaseSearchSelect v-model="category" :options="freeCategories" :nullLabel="$t('common.all')" />
            </div>
            <div class="form-group flex-1">
              <label>{{ $t('metadata_tool.select_group') }}</label>
              <BaseSearchSelect :modelValue="null" :options="freeForms" :nullLabel="$t('master_data.none')" @update:modelValue="startDraft" />
            </div>
          </div>
          <form v-else class="draft" novalidate @submit.prevent="saveDraft">
            <header class="card-head">
              <h4>{{ $t('metadata_tool.draft') }} {{ draft.name }}</h4>
              <button type="button" class="btn-icon" :aria-label="$t('actions.close')" :title="$t('actions.close')" @click="dropDraft">
                <AppIcon name="x" />
              </button>
            </header>
            <AnswerFields v-model="draft.values" :definitions="draft.questions" idPrefix="new-form" />
            <div class="modal-actions">
              <button type="button" class="btn-secondary" @click="dropDraft">{{ $t('actions.cancel') }}</button>
              <button type="submit" class="btn-primary">{{ $t('metadata_tool.save') }}</button>
            </div>
          </form>
        </section>

        <template v-if="entries.length">
          <h3>{{ $t('metadata_tool.attached_data') }}</h3>
          <section v-for="entry in entries" :key="entry.id" class="form-card">
            <header class="card-head">
              <h4>{{ entry.name }}</h4>
              <span v-if="entry.isReadOnly" class="text-muted">({{ $t('metadata_tool.readonly_session_data') }})</span>
              <span v-if="entry.isLegacy" class="badge badge-warning">{{ $t('metadata_tool.archived_category') }}</span>
              <span v-if="deleting === entry.id" class="ask">
                <strong class="text-danger">{{ $t('common.are_you_sure') }}</strong>
                <button type="button" class="btn-danger btn-sm" @click="remove(entry)">{{ $t('common.yes') }}</button>
                <button type="button" class="btn-secondary btn-sm" @click="deleting = null">{{ $t('common.no') }}</button>
              </span>
              <button v-else-if="!entry.isReadOnly" type="button" class="btn-icon text-danger remove" :title="$t('actions.delete')"
                      :aria-label="`${$t('actions.delete')}: ${entry.name}`" @click="deleting = entry.id">
                <AppIcon name="trash" />
              </button>
            </header>
            <form v-if="!entry.isReadOnly" novalidate @submit.prevent="saveEntry(entry)">
              <AnswerFields v-model="edited[entry.id]" :definitions="entry.questions" :idPrefix="`form-${entry.id}`" />
              <button type="submit" class="btn-primary mt-2">{{ $t('metadata_tool.save') }}</button>
            </form>
          </section>
        </template>
        <div v-else-if="!tableSupportsMetadata" class="empty-state">
          <p><IconText :text="$t('metadata_tool.table_not_configured')" /></p>
        </div>
      </template>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AnswerFields from '@/components/domain/forms/AnswerFields.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import IconText from '@/components/ui/IconText.vue'
import api from '@/services/api'
import { addForm, changeForm, formsForTable, formsOfRecord, removeForm, valuesOf } from '@/services/formAnswers'
import { answersOf } from '@/utils/forms/conditions'
import { formatAnswer } from '@/utils/forms/metadataValues'
import { latestOnly } from '@/utils/latest'

const props = defineProps({
  isOpen: Boolean,
  initialMode: { type: String, default: 'view' },
  contentTypeId: Number,
  objectId: Number,
  objectName: String,
  tableSupportsMetadata: Boolean
})
const emit = defineEmits(['close', 'updated'])

const { t, locale } = useI18n()
const loading = ref(false)
const mode = ref('view')
const attached = ref([])
const allowed = ref([])
const forms = ref([])
const categories = ref([])
const category = ref(null)
const draft = ref(null)
const edited = ref({})
const deleting = ref(null)
const modal = ref(null)
const mayEdit = computed(() => props.initialMode === 'edit')

const title = computed(() =>
  `${t(mode.value === 'view' ? 'metadata_tool.title_view' : 'metadata_tool.title_manage')} ${props.objectName || `ID ${props.objectId}`}`)

const entries = computed(() => attached.value.map((instance) => {
  const form = forms.value.find(entry => entry.id === instance.group)
  const isReadOnly = instance.creation_source === 'COMPONENT'
  return {
    id: instance.id,
    name: form?.name || instance.group,
    questions: form?.full_definitions || [],
    answers: Object.fromEntries(instance.values.map(answer => [answer.definition, answer.value])),
    given: instance.values,
    isReadOnly,
    isLegacy: !isReadOnly && !allowed.value.some(entry => entry.id === instance.group)
  }
}))
const unused = computed(() => allowed.value.filter(form => !attached.value.some(instance => instance.group === form.id)))
const freeCategories = computed(() => categories.value.filter(entry => unused.value.some(form => form.category === entry.id)))
const freeForms = computed(() => unused.value.filter(form => !category.value || form.category === category.value))

const shownAnswer = (question, answer) => formatAnswer(question.expected_data_type, answer ?? '', t, question, locale.value)

const ownEntries = () => entries.value.filter(entry => !entry.isReadOnly)
const storedOf = (entry) => valuesOf(entry.questions, entry.given)
const settle = () => {
  const isStored = (entry) => JSON.stringify(edited.value[entry.id]) === JSON.stringify(storedOf(entry))
  modal.value?.settled(!draft.value && ownEntries().every(isStored))
}
const listOf = (path) => api.get(path).then(response => response.data, () => [])
const newest = latestOnly()
const load = async (unsaved = {}) => {
  if (!props.contentTypeId || !props.objectId) return
  const isNewest = newest()
  loading.value = true
  const [instances, allowedForms, allForms, allCategories] = await Promise.all([
    formsOfRecord(props.contentTypeId, props.objectId), formsForTable(props.contentTypeId),
    listOf('metadata/groups/'), listOf('category/metadata-group/')
  ])
  if (!isNewest()) return
  attached.value = instances
  allowed.value = allowedForms
  forms.value = allForms
  categories.value = allCategories
  edited.value = { ...Object.fromEntries(ownEntries().map(entry => [entry.id, storedOf(entry)])), ...unsaved }
  mode.value = props.initialMode
  loading.value = false
}

watch(() => props.isOpen, (open) => {
  if (!open) return
  deleting.value = null
  category.value = null
  draft.value = null
  load()
})

const startDraft = (id) => {
  const form = forms.value.find(entry => entry.id === id)
  if (!form?.full_definitions?.length) return
  draft.value = { id, name: form.name, questions: form.full_definitions, values: valuesOf(form.full_definitions) }
}

const dropDraft = () => {
  draft.value = null
  settle()
}

const saveDraft = async () => {
  const { id, questions, values } = draft.value
  if (!await addForm(props.contentTypeId, props.objectId, id, answersOf(questions, values))) return
  draft.value = null
  await load(edited.value)
  settle()
  emit('updated')
}

const changedAnswers = (entry) => {
  const before = answersOf(entry.questions, storedOf(entry))
  return answersOf(entry.questions, edited.value[entry.id])
    .filter(({ value }, index) => JSON.stringify(value) !== JSON.stringify(before[index].value))
}

const saveEntry = async (entry) => {
  if (!await changeForm(entry.id, changedAnswers(entry))) return
  const others = { ...edited.value }
  delete others[entry.id]
  await load(others)
  settle()
}

const remove = async (entry) => {
  if (!await removeForm(entry.id)) return
  deleting.value = null
  await load(edited.value)
  settle()
  emit('updated')
}
</script>

<style scoped>
.modes { display: flex; gap: var(--space-2); margin-bottom: var(--space-5); padding-bottom: var(--space-4); border-bottom: 1px solid var(--border); }
.modes button { opacity: 0.6; }
.modes button.active { opacity: 1; border-bottom: 2px solid var(--accent); border-radius: 0; }
.form-card { margin-bottom: var(--space-4); padding: var(--space-4); border-radius: var(--radius-lg); background: var(--surface-2); }
.card-head { display: flex; align-items: center; gap: var(--space-3); margin-bottom: var(--space-3); }
.card-head h4 { margin: 0 auto 0 0; color: var(--accent-text); }
.add { margin-bottom: var(--space-5); padding-bottom: var(--space-4); border-bottom: 1px solid var(--border); }
.draft { padding: var(--space-4); border: 2px dashed var(--accent); border-radius: var(--radius-lg); }
.ask { display: flex; align-items: center; gap: var(--space-2); padding: 4px 8px; border-radius: var(--radius-sm); background: var(--danger-subtle); }
</style>
