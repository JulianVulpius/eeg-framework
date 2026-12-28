<template>
  <div class="metadata-form-card">
    <h2 v-if="groupData && showTitle">{{ plainName(groupData.name) }}</h2>
    <p v-if="groupData && groupData.description" class="group-desc">{{ groupData.description }}</p>
    <p v-if="hasRequired && !isLoading && !loadFailed" class="required-hint">{{ $t('views.runner.required_hint') }}</p>

    <div v-if="isLoading" class="loading">{{ $t('common.loading') }}</div>
    <div v-else-if="loadFailed" class="load-failed" role="alert" data-testid="form-load-failed">
      <p>{{ $t('views.runner.form_load_failed') }}</p>
      <button type="button" class="btn-secondary" @click="reload"><AppIcon name="refresh" /> {{ $t('views.runner.retry') }}</button>
    </div>

    <form v-else @submit.prevent>
      <template v-for="(block, bIndex) in blocks" :key="block.kind === 'matrix' ? `m${bIndex}` : block.def.id">
        <ScaleMatrix
          v-if="block.kind === 'matrix'"
          :defs="block.defs"
          :points="block.points"
          :min-label="block.minLabel"
          :max-label="block.maxLabel"
          :model-value="formValues"
          :errors="fieldErrors"
          :is-required="isRequired"
          :id-prefix="place"
          @select="selectScale"
        />
        <template v-else>
        <div v-for="def in [block.def]" :key="def.id" class="form-group mb-15">
          <label :id="`ql-${place}-${def.id}`" :for="`q-${place}-${def.id}`">
            {{ def.name }}<span v-if="isRequired(def)" class="required-mark" :title="$t('views.runner.required_title')"> *</span>
          </label>
          <p v-if="def.description" class="def-desc">{{ def.description }}</p>

          <MetadataValueInput
            :def="def"
            v-model="formValues[def.id]"
            :required="isRequired(def)"
            :invalid="!!fieldErrors[def.id]"
            :input-id="`q-${place}-${def.id}`"
            :label-id="`ql-${place}-${def.id}`"
            @input="clearError(def.id)"
          />

          <p v-if="limitText(def)" class="def-desc">{{ limitText(def) }}</p>
          <BaseInputError :message="fieldErrors[def.id]" />
        </div>
        </template>
      </template>
    </form>
  </div>
</template>

<script setup>
import { ref, onBeforeUnmount, onMounted, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import MetadataValueInput from '@/components/ui/MetadataValueInput.vue'
import ScaleMatrix from '@/components/domain/runner/ScaleMatrix.vue'
import { groupScaleBlocks, toApiValue, toFormValue, validateValue } from '@/utils/forms/metadataValues'
import { shownQuestions } from '@/utils/forms/conditions'
import { plainName } from '@/utils/names'
import { shownNumber } from '@/utils/numberText'
import { isGiven } from '@/utils/values'

const props = defineProps({
  parameters: { type: Object, required: true },
  sessionId: { type: [String, Number], required: true },
  form: { type: Object, default: null },
  componentId: { type: [String, Number], default: null },
  repeat: { type: Number, default: 0 },
  preview: { type: Boolean, default: false }
})

const { t } = useI18n()

const isLoading = ref(true)
const loadFailed = ref(false)
const groupData = ref(null)
const activeDefinitions = ref([])

const formValues = ref({})
const fieldErrors = ref({})

const showTitle = computed(() => {
  if (props.parameters && props.parameters.show_title !== undefined) {
    return props.parameters.show_title
  }
  return true
})

const place = computed(() => (props.repeat ? `${props.componentId}-${props.repeat}` : props.componentId || 'f'))
const shownIds = computed(() => shownQuestions(activeDefinitions.value, formValues.value))
const shown = computed(() => activeDefinitions.value.filter(question => shownIds.value.has(question.id)))
const small = globalThis.matchMedia?.('(max-width: 560px)')
const isSmall = ref(!!small?.matches)
const onSize = (event) => { isSmall.value = event.matches }
const blocks = computed(() => groupScaleBlocks(shown.value, props.parameters?.scale_matrix !== false && !isSmall.value))

const selectScale = (defId, point) => {
  formValues.value[defId] = point
  clearError(defId)
}

const isRequired = (question) => question.is_required !== false
const hasRequired = computed(() => shown.value.some(question => isRequired(question)))

const limitText = (question) => {
  if (['SCALE', 'CHOICE', 'MULTI_CHOICE', 'RANKING', 'BOOLEAN', 'DATE', 'DATETIME'].includes(question.expected_data_type)) return ''
  const [min, max] = [shownNumber(question.min_value), shownNumber(question.max_value)]
  if (isGiven(min) && isGiven(max)) return t('views.runner.limit_between', { min, max })
  if (isGiven(min)) return t('views.runner.limit_min', { min })
  if (isGiven(max)) return t('views.runner.limit_max', { max })
  if (question.max_length) return t('views.runner.limit_length', { max: question.max_length })
  return ''
}

const validate = (question, value) => validateValue(question, value, isRequired(question), t)

const clearError = (id) => {
  if (fieldErrors.value[id]) fieldErrors.value[id] = ''
}

let stored = {}
let isStored = false
const answersNow = () => Object.fromEntries(activeDefinitions.value.map(question => [
  question.id, shownIds.value.has(question.id) ? toApiValue(question, formValues.value[question.id]) : ''
]))
const sameAnswer = (a, b) => JSON.stringify(a) === JSON.stringify(b)

const formId = () => props.form?.group_id || props.parameters.metadata_group_id
const readSaved = (config) => api.get(`sessions/${props.sessionId}/saved_metadata/`, {
  params: { group: formId(), ...(props.componentId ? { component: props.componentId, repeat: props.repeat } : {}) }, ...config
})

const loadFormDefinition = async () => {
  try {
    const groupId = formId()
    if (!groupId) return

    const savedRequest = props.preview ? Promise.resolve({ data: {} }) : readSaved()

    if (props.form) {
      groupData.value = { name: props.form.group_name, description: props.form.group_description || '' }
      activeDefinitions.value = props.form.definitions || []
      if (props.form.group_description === undefined) {
        api.get(`metadata/groups/${groupId}/`)
          .then(response => { groupData.value = { ...groupData.value, description: response.data.description || '' } })
          .catch(() => {})
      }
    } else {
      const groupRes = await api.get(`metadata/groups/${groupId}/`)
      groupData.value = groupRes.data
      activeDefinitions.value = groupRes.data.full_definitions || []
    }
    const savedData = (await savedRequest).data || {}

    activeDefinitions.value.forEach(question => {
      fieldErrors.value[question.id] = ''
      formValues.value[question.id] = toFormValue(question, savedData[question.id])
    })
    stored = answersNow()
    isStored = Object.keys(savedData).length > 0
  } catch (error) {
    console.error('loading the form failed', error)
    loadFailed.value = true
  } finally {
    isLoading.value = false
  }
}

const reload = () => {
  isLoading.value = true
  loadFailed.value = false
  return loadFormDefinition()
}

const errorOf = (question) => (shownIds.value.has(question.id) ? validate(question, formValues.value[question.id]) : '')
const changedQuestions = (answers) => activeDefinitions.value.filter(({ id }) => !sameAnswer(stored[id], answers[id]))
const isLoaded = () => !isLoading.value && !loadFailed.value

const send = async (config) => {
  const answers = answersNow()
  await api.post(`sessions/${props.sessionId}/save_metadata/`, {
    group_id: formId(),
    component_id: props.componentId || null,
    repeat: props.repeat,
    values: changedQuestions(answers).map(({ id }) => ({ definition_id: id, value: answers[id] }))
  }, config)
  stored = answers
  isStored = true
}

const submit = async () => {
  if (!isLoaded()) throw new Error('The form is not loaded')
  for (const question of activeDefinitions.value) fieldErrors.value[question.id] = errorOf(question)
  if (Object.values(fieldErrors.value).some(Boolean)) throw new Error('Validation failed')
  if (isStored && !changedQuestions(answersNow()).length) return
  try {
    await send()
  } catch (error) {
    reportApiError(error)
    throw error
  }
}

const asServerKeeps = (answer) => (typeof answer === 'string' ? answer.trim() : answer)
const isUntouchedElsewhere = async (questions) => {
  const { data } = await readSaved({ silentErrors: true })
  const saved = (question) => toApiValue(question, toFormValue(question, data[question.id]))
  return questions.every(question => sameAnswer(asServerKeeps(stored[question.id]), saved(question)))
}

const saveIfComplete = async () => {
  const changed = isLoaded() ? changedQuestions(answersNow()) : []
  if (!changed.length || activeDefinitions.value.some(errorOf)) return
  if (await isUntouchedElsewhere(changed)) await send({ silentErrors: true, hideToast: true })
}

defineExpose({ submit, saveIfComplete })

onMounted(() => {
  small?.addEventListener?.('change', onSize)
  loadFormDefinition()
})
onBeforeUnmount(() => small?.removeEventListener?.('change', onSize))
</script>

<style scoped>
.metadata-form-card { --answer-height: 46px; background: var(--surface); padding: 30px; border-radius: var(--radius-lg); box-shadow: var(--shadow-md);
  }
.group-desc { color: var(--text-muted); margin-bottom: 20px; white-space: pre-wrap; }
.required-hint { font-size: var(--fs-sm); color: var(--text-muted); margin: 0 0 var(--space-4); }
.metadata-form-card .form-group { margin-bottom: var(--space-6); }
.metadata-form-card .form-group > label { font-size: var(--fs-md); font-weight: var(--fw-semibold); }
.metadata-form-card :deep(input.form-control) { min-height: var(--answer-height); font-size: var(--fs-md); }
.metadata-form-card :deep(input[type=number].form-control) { max-width: 220px; }
@media (max-width: 560px) { .metadata-form-card { padding: var(--space-4); } }
.required-mark { color: var(--danger-text); }
.def-desc { font-size: var(--fs-sm); color: var(--text-muted); margin: 2px 0 6px; }
.load-failed { text-align: center; padding: 20px; }
.loading { text-align: center; color: var(--text-muted); padding: 20px; }
</style>
