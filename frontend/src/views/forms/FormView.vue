<template>
  <div class="builder-view">
    <p v-if="loading" class="loading-state">{{ $t('common.loading') }}</p>
    <p v-else-if="!record" class="note note-danger" role="alert">
      {{ $t('flow.not_found') }} <router-link to="/metadata/groups">{{ $t('nav.metadata_groups') }}</router-link>
    </p>
    <template v-else>
      <BuilderHead :key="record.id" :record="record" endpoint="metadata/groups" category="metadata-group" list="/metadata/groups"
                   :listLabel="$t('nav.metadata_groups')" :canEdit="canEdit" :working="busy" :failed="!!error" @saved="take" />
      <p v-if="error" class="note note-danger" role="alert" data-testid="form-error">{{ error }}</p>
      <p v-if="places.length > 1" class="note note-info">{{ $t('form_builder.used_in', { names: places.join(', ') }) }}</p>

      <div class="columns" data-testid="form-builder">
        <div class="structure">
          <p v-if="!questions.length" class="note note-info">{{ $t(canEdit ? 'form_builder.empty' : 'preview.no_components') }}</p>
          <ol v-else class="questions">
            <li v-for="(question, i) in questions" :key="question.id" :data-question="question.name">
              <span class="number" aria-hidden="true">{{ i + 1 }}</span>
              <div class="body">
                <button v-if="canEdit" type="button" class="name" :title="$t('records.question.edit')" data-testid="question-edit"
                        @click="target = { question }">
                  {{ question.name }}
                </button>
                <strong v-else>{{ question.name }}</strong>
                <span class="kind"><AppIcon :name="questionType(question.expected_data_type).icon" :size="13" />
                {{ questionTypeName(question.expected_data_type, $t) }}
                  <span v-if="usesOf(question.id) > 1" class="badge badge-warning"
                        :title="$t('form_builder.shared_hint')">{{ $t('form_builder.shared', { n: usesOf(question.id) - 1 },
                          usesOf(question.id) - 1) }}</span>
                </span>
                <component :is="canEdit ? 'button' : 'span'" v-if="question.condition" :type="canEdit ? 'button' : null" class="condition"
                           data-testid="question-condition"
                           @click="canEdit && (conditioned = question)"><AppIcon name="filter" :size="13" />
                           {{ conditionText(question, questions, $t) }}</component>
                <small v-if="isBelow(question, questions)" class="below" data-testid="question-below">
                  <AppIcon name="alert" :size="13" /> {{ $t('conditions.below') }}
                </small>
              </div>
              <label class="required">
                <input type="checkbox" :checked="question.is_required !== false" :disabled="!canEdit"
                       :aria-label="`${$t('form_builder.required')}: ${question.name}`"
                       @change="toggle(question, $event.target)" /> {{ $t('form_builder.required') }}
              </label>
              <span v-if="canEdit" class="tools">
                <button type="button" class="btn-icon" :disabled="i === 0" :title="$t('flow.up')" :aria-label="`${$t('flow.up')}: ${question.name}`"
                        @click="move(question, -1)">
                  <AppIcon name="chevronUp" />
                </button>
                <button type="button" class="btn-icon" :disabled="i === questions.length - 1" :title="$t('flow.down')"
                        :aria-label="`${$t('flow.down')}: ${question.name}`" @click="move(question, 1)">
                  <AppIcon name="chevronDown" />
                </button>
                <RowMenu :label="`${$t('list.more_actions')}: ${question.name}`" :actions="[
                  { key: 'edit-question', icon: 'pencil', label: $t('records.question.edit'), run: () => { target = { question } } },
                  ...(possibleSources(questions, question).length
                  ? [{ key: 'condition-question', icon: 'filter', label: $t('conditions.action'), run: () => { conditioned = question } }] : []),
                  { key: 'copy-question', icon: 'copy', label: $t('form_builder.copy'), run: () => copy(question) },
                  { key: 'remove-question', icon: 'x', label: $t('form_builder.remove'), run: () => remove(question) }
                ]" />
              </span>
            </li>
          </ol>
          <div v-if="canEdit" class="add">
            <RowMenu :text="$t('records.question.new')" :label="$t('records.question.new')" testid="question-new" :actions="newActions" />
            <BaseSearchSelect v-if="free.length" :key="stamp" :options="free" :placeholder="$t('form_builder.add')" required
                              data-testid="question-add" @update:modelValue="add" />
          </div>
        </div>
        <div class="preview" data-testid="form-preview">
          <div class="preview-head"><AppIcon name="eye" :size="14" /> {{ $t('form_builder.preview') }}</div>
          <StandardMetadataForm v-if="questions.length" :key="stamp"
                              :parameters="{ metadata_group_id: record.id, show_title: true, scale_matrix: true }" :form="snapshot" :componentId="0"
                              :sessionId="0" preview />
        </div>
      </div>
      <QuestionDialog v-if="target" :question="target.question" :template="target.from || null" :kind="target.kind"
                      :uses="target.question ? usesOf(target.question.id) : 0" adding @close="target = null" @saved="questionSaved" />
      <ConditionDialog v-if="conditioned" :question="conditioned" :sources="possibleSources(questions, conditioned)" @close="conditioned = null"
                       @save="setCondition" />
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import BuilderHead from '@/components/domain/studies/BuilderHead.vue'
import ConditionDialog from '@/components/domain/forms/ConditionDialog.vue'
import QuestionDialog from '@/components/domain/forms/QuestionDialog.vue'
import StandardMetadataForm from '@/components/domain/runner/StandardMetadataForm.vue'
import RowMenu from '@/components/table/RowMenu.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import api, { apiErrorMessage } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useSaveQueue } from '@/composables/useSaveQueue'
import { conditionText, isBelow, keptCondition, possibleSources } from '@/utils/forms/conditions'
import { NEW_QUESTION_TYPES, questionType, questionTypeName } from '@/utils/forms/questionTypes'
import { withSwapped } from '@/utils/values'

const { t } = useI18n()
const auth = useAuth()
const { requireConfirmation } = useGlobalModal()
const id = Number(useRoute().params.id)
const canEdit = computed(() => auth.can('metadata', 'edit'))

const record = ref(null)
const loading = ref(true)
const error = ref('')
const stamp = ref(0)
const library = ref([])
const forms = ref([])
const places = ref([])
const target = ref(null)
const conditioned = ref(null)

const questions = computed(() => record.value?.full_definitions || [])
const free = computed(() => library.value.filter(entry => !questions.value.some(question => question.id === entry.id))
  .map(entry => ({ id: entry.id, name: `${entry.name} (${questionTypeName(entry.expected_data_type, t)})` })))
const usesOf = (questionId) => forms.value.filter(form => (form.assigned_definitions || []).includes(questionId)).length
const snapshot = computed(() => ({
  group_id: record.value.id,
  group_name: record.value.name,
  group_description: record.value.description || '',
  definitions: questions.value
}))
const newActions = computed(() =>
  NEW_QUESTION_TYPES.map((type) => ({
    key: `type-${type.id}`,
    icon: type.icon,
    label: t(type.labelKey),
    run: () => {
      target.value = { question: null, kind: type.id }
    }
  }))
)

const take = (data) => {
  record.value = data
  stamp.value += 1
}

const loadLibrary = async () => {
  const [questionList, formList] = await Promise.all([api.get('metadata/definitions/'), api.get('metadata/groups/')])
  library.value = questionList.data
  forms.value = formList.data
}
const loadPlaces = async () => {
  if (!auth.can('studies', 'view')) return
  const [components, pages, groups] = await Promise.all([api.get('components/'), api.get('pages/'), api.get('page-groups/')])
  const withForm = components.data.filter(component => component.parameter?.metadata_group_id === id).map(component => component.id)
  const pageIds = pages.data.filter(page => page.components?.some(component => withForm.includes(component))).map(page => page.id)
  places.value = groups.data.filter(group => group.pages?.some(page => pageIds.includes(page))).map(group => group.name)
}

const reload = async () => {
  take((await api.get(`metadata/groups/${id}/`)).data)
  await loadLibrary()
}
const { enqueue, busy } = useSaveQueue(async (problem) => {
  error.value = apiErrorMessage(problem, t('errors.save_failed'))
  await reload().catch(() => {})
})
const store = (next) => enqueue(async () => {
  error.value = ''
  record.value = (await api.get(`metadata/groups/${id}/`)).data
  const list = next(questions.value)
  const { data } = await api.patch(`metadata/groups/${id}/`, {
    definitions: list.map(question => question.id),
    optional_definitions: list.filter(question => question.is_required === false).map(question => question.id),
    conditions: Object.fromEntries(list.filter(question => keptCondition(question, list)).map(question => [question.id, question.condition]))
  }, { hideToast: true })
  take(data)
  await loadLibrary()
})

const move = (question, step) => store(list => withSwapped(list, list.findIndex(entry => entry.id === question.id), step))
const changeQuestion = (questionId, change) => store(list => list.map(entry => (entry.id === questionId ? { ...entry, ...change } : entry)))
const toggle = async (question, box) => {
  if (await changeQuestion(question.id, { is_required: box.checked })) return
  box.checked = questions.value.find(entry => entry.id === question.id)?.is_required !== false
}
const setCondition = (condition) => {
  const { id: questionId } = conditioned.value
  conditioned.value = null
  changeQuestion(questionId, { condition })
}
const remove = (question) => {
  const without = (list) => list.filter(entry => entry.id !== question.id)
  const rest = without(questions.value)
  const names = rest.filter(entry => entry.condition && !keptCondition(entry, rest)).map(entry => entry.name)
  if (!names.length) return store(without)
  requireConfirmation(() => store(without), {
    message: t('form_builder.remove_question', { name: question.name }), details: names, confirmLabel: t('form_builder.remove')
  })
}
const add = (questionId) => { if (questionId) store(list => [...list, { id: questionId, is_required: true }]) }
const copy = (question) => { target.value = { question: null, kind: question.expected_data_type, from: question } }

const questionSaved = (question) => {
  const isNew = !target.value?.question
  target.value = null
  if (isNew) add(question.id)
  else enqueue(reload)
}

onMounted(async () => {
  try {
    const [data] = await Promise.all([api.get(`metadata/groups/${id}/`, { silentErrors: true }), loadLibrary()])
    take(data.data)
    loadPlaces().catch(() => {})
  } catch {
    record.value = null
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.columns { display: grid; grid-template-columns: minmax(320px, 5fr) minmax(320px, 6fr); gap: var(--space-5); align-items: start; }
.structure { min-width: 0; display: flex; flex-direction: column; gap: var(--space-3); }
.questions { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: var(--space-2); }
.questions li { display: flex; align-items: center; gap: var(--space-3); padding: var(--space-2) var(--space-3); border: 1px solid var(--border);
  border-radius: var(--radius); background: var(--surface); }
.number { flex: none; width: 22px; color: var(--text-muted); font-size: var(--fs-sm); text-align: right; }
.body { flex: 1; min-width: 0; display: grid; gap: 2px; }
.name { padding: 0; border: none; background: none; cursor: pointer; font: inherit; font-weight: var(--fw-semibold); color: var(--text);
  text-align: left; overflow-wrap: anywhere; }
.name:hover { color: var(--accent-text); text-decoration: underline; }
.kind { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; color: var(--text-muted); font-size: var(--fs-xs); }
.condition { justify-self: start; display: inline-flex; align-items: center; gap: 4px; padding: 0; border: none; background: none; font: inherit;
  font-size: var(--fs-xs); color: var(--accent-text); text-align: left; }
button.condition { cursor: pointer; }
.below { color: var(--warning-text); font-size: var(--fs-xs); }
button.condition:hover { text-decoration: underline; }
.required { display: inline-flex; align-items: center; gap: 6px; margin: 0; font-weight: normal; font-size: var(--fs-sm); white-space: nowrap;
  cursor: pointer; }
.tools { display: inline-flex; gap: 2px; }
.add { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; padding: var(--space-3); border: 1px dashed var(--border-strong);
  border-radius: var(--radius); }
.add .custom-select-wrapper { flex: 1; min-width: 200px; }
.preview { position: sticky; top: var(--space-3); max-height: calc(100vh - var(--topbar-height) - 2 * var(--space-5)); overflow: auto; min-width: 0;
  padding: var(--space-4); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); }
.preview-head { display: flex; align-items: center; gap: var(--space-2); margin-bottom: var(--space-3); color: var(--text-muted);
  font-size: var(--fs-sm); }
@media (max-width: 900px) {
  .columns { grid-template-columns: 1fr; }
  .preview { position: static; max-height: none; }
  .questions li { flex-wrap: wrap; }
  .body { min-width: min(100%, 170px); }
}
</style>
