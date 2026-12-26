<template>
  <BaseModal :isOpen="isOpen" :title="$t('builder.assistant.title')" :confirmDiscard="false"
             :customClass="form.kind === 'recording' ? 'addon-assistant-dialog' : ''" @close="$emit('close')">
    <div class="assistant" data-tour="assistant" data-testid="assistant" :data-assistant-step="step">
      <ol class="assistant-steps" :aria-label="$t('builder.assistant.steps_label')">
        <li v-for="n in 4" :key="n" :class="{ current: step === n, done: step > n }" :aria-current="step === n ? 'step' : null">
          <span class="assistant-num" aria-hidden="true"><AppIcon v-if="step > n" name="check" :size="14" /><template v-else>{{ n }}</template></span>
          <span>{{ $t(`builder.assistant.steps.${n}`) }}</span>
        </li>
      </ol>

      <section v-if="step === 1" class="assistant-body">
        <p class="hint">{{ $t('builder.assistant.describe_intro') }}</p>
        <fieldset class="kind-choice">
          <legend>{{ $t('builder.assistant.kind_label') }}</legend>
          <label v-for="kind in kinds" :key="kind" class="kind-card" :class="{ chosen: form.kind === kind }">
            <input v-model="form.kind" type="radio" name="assistant-kind" :value="kind" class="sr-only" />
            <span class="kind-title">{{ $t(`builder.assistant.kinds.${kind}.title`) }}</span>
            <span class="kind-desc">{{ $t(`builder.assistant.kinds.${kind}.desc`) }}</span>
          </label>
        </fieldset>
        <fieldset v-if="form.kind === 'recording'" class="template-choice" data-testid="assistant-templates">
          <legend>{{ $t('builder.assistant.recording.label') }}</legend>
          <button v-for="template in RECORDING_TEMPLATES" :key="template.id" type="button" class="template-chip"
                  :class="{ chosen: form.template === template.id }"
                  :aria-pressed="form.template === template.id" :data-recording-template="template.id" @click="chooseTemplate(template.id)">
            <AppIcon :name="template.icon" :size="18" /> {{ $t(`builder.assistant.recording.${template.id}.title`) }}
          </button>
        </fieldset>
        <div class="form-group">
          <label for="assistant-wish">{{ $t('builder.assistant.wish_label') }}</label>
          <textarea id="assistant-wish" v-model="form.wish" rows="4" class="form-control" maxlength="2000"
                    :placeholder="$t('builder.assistant.wish_placeholder')" data-testid="assistant-wish"></textarea>
          <p class="hint-text m-0">{{ $t('builder.assistant.wish_tip') }}</p>
        </div>
        <div v-if="form.kind !== 'recording'" class="wish-examples">
          <span class="field-label">{{ $t('builder.assistant.wish_examples') }}</span>
          <button v-for="n in [1, 2]" :key="n" type="button" class="btn-secondary btn-sm" :data-wish-example="n"
                  @click="form.wish = $t(`builder.assistant.examples.${form.kind}.${n}.text`)">
            {{ $t(`builder.assistant.examples.${form.kind}.${n}.label`) }}
          </button>
        </div>
        <div v-if="form.kind === 'source'" class="form-group">
          <label for="assistant-sample">{{ $t('builder.assistant.sample_label') }}</label>
          <textarea id="assistant-sample" v-model="form.sample" rows="4" class="form-control mono" :maxlength="SAMPLE_MAX"></textarea>
          <p class="hint-text warning-text m-0">{{ $t('builder.assistant.privacy') }}</p>
        </div>
        <label class="python-choice">
          <input v-model="form.python" type="checkbox" data-testid="assistant-python" />
          <span><strong>{{ $t('builder.assistant.python.title') }}</strong> {{ $t('builder.assistant.python.desc') }}</span>
        </label>
      </section>

      <section v-else-if="step === 2" class="assistant-body">
        <ol class="plain-steps">
          <li v-for="n in 4" :key="n">{{ $t(`builder.assistant.ask.${n}`) }}</li>
        </ol>
        <button type="button" class="btn-primary" data-testid="assistant-copy" @click="copyOrder">
          <AppIcon name="copy" /> {{ copied === 'order' ? $t('builder.assistant.copied') : $t('builder.assistant.copy_order') }}
        </button>
        <details class="order-text" :open="copyFailed">
          <summary>{{ copyFailed ? $t('builder.assistant.copy_manually') : $t('builder.assistant.show_order') }}</summary>
          <textarea readonly rows="8" class="form-control mono" :value="order" :aria-label="$t('builder.assistant.show_order')"
                    data-testid="assistant-order"></textarea>
        </details>
        <p class="hint-text warning-text m-0">{{ $t('builder.assistant.privacy_ai') }}</p>
      </section>

      <section v-else-if="step === 3" class="assistant-body">
        <div class="form-group">
          <label for="assistant-answer">{{ $t('builder.assistant.answer_label') }}</label>
          <textarea id="assistant-answer" v-model="answer" rows="9" class="form-control mono"
                    :placeholder="$t('builder.assistant.answer_placeholder')" data-testid="assistant-answer"></textarea>
        </div>
        <button type="button" class="btn-secondary btn-sm" data-testid="assistant-practice" @click="answer = practiceAnswer()">
          {{ $t('builder.assistant.practice_answer') }}
        </button>
        <p v-if="check?.ok" class="ok-text" role="status" data-testid="assistant-ok">
          <AppIcon name="check" tone="ok" />
          {{ $t('builder.assistant.recognised', { name: check.manifest.name, kind: $t(`builder.addons.kinds.${check.manifest.kind}`) }) }}
        </p>
        <template v-else-if="answer.trim()">
          <p class="error-text" role="alert" data-testid="assistant-problem"><AppIcon name="alert" /> {{ checkProblem }}</p>
          <button type="button" class="btn-secondary btn-sm" @click="copyProblem(checkProblem)">
            {{ copied === 'problem' ? $t('builder.assistant.copied') : $t('builder.assistant.copy_problem') }}
          </button>
          <p class="hint-text m-0">{{ $t('builder.assistant.problem_tip') }}</p>
        </template>
        <ul v-if="check?.ok && checkNotes.length" class="hint-text">
          <li v-for="item in checkNotes" :key="item">{{ item }}</li>
        </ul>
      </section>

      <section v-else class="assistant-body">
        <template v-if="check?.manifest.kind === 'step'">
          <p class="hint">{{ $t('builder.assistant.try_step') }}</p>
          <AddonSettingsForm :manifest="check.manifest" :modelValue="settings" :columns="SAMPLE_TABLE.columns" idPrefix="assistant-set"
                             @update:modelValue="value => { settings = value; tryOut() }" />
        </template>
        <template v-else-if="check?.manifest.kind === 'recording'">
          <p class="hint">{{ $t(`builder.assistant.try_recording.${sample.signal}`) }}</p>
          <AddonSettingsForm :manifest="check.manifest" :modelValue="settings" :markers="rareMarkersFirst(sample.recording.markers)"
                             :channels="sample.channels"
                             idPrefix="assistant-set" @update:modelValue="value => { settings = value; tryRecording() }" />
        </template>
        <template v-else-if="check">
          <p class="hint">{{ $t('builder.assistant.try_source') }}</p>
          <AddonSettingsForm :manifest="check.manifest" :modelValue="settings" idPrefix="assistant-set"
                             @update:modelValue="value => (settings = value)" />
          <label class="btn-secondary file-button">
            <AppIcon name="folderOpen" /> {{ $t('builder.addons.read') }}
            <input type="file" class="sr-only" multiple :accept="check.manifest.accept || undefined" data-testid="assistant-files"
                   @change="tryFiles" />
          </label>
        </template>
        <p v-if="running" class="loading-state m-0" role="status">{{ runningText }}</p>
        <template v-else-if="trial?.table">
          <p class="ok-text" role="status" data-testid="assistant-result"><AppIcon name="check" /> {{ $t('builder.assistant.works') }}</p>
          <p v-if="compared" class="compare" :class="compared.ok ? 'ok-text' : 'warning-text'" role="status" data-testid="assistant-compare"
             :data-ok="compared.ok ? 'yes' : 'no'">
            <AppIcon :name="compared.ok ? 'check' : 'alert'" />
            {{ $t(compared.ok ? 'builder.assistant.compare_ok' : 'builder.assistant.compare_off', comparison) }}
          </p>
          <AddonPictures v-if="trial.pictures?.length" :pictures="trial.pictures" />
          <BuilderChart v-if="trial.chart" :chart="trial.chart" :kind="trial.chart.kind" :label="trial.chart.title"
                        :yTitle="trial.chart.yTitle" :xTitle="trial.chart.xTitle" />
          <BuilderTable :table="trial.table" :rows="6" />
        </template>
        <template v-else-if="trial?.error">
          <p class="error-text" role="alert" data-testid="assistant-trial-problem"><AppIcon name="alert" /> {{ trialProblem }}</p>
          <button type="button" class="btn-secondary btn-sm" @click="copyProblem(trialProblem)">
            {{ copied === 'problem' ? $t('builder.assistant.copied') : $t('builder.assistant.copy_problem') }}
          </button>
          <p class="hint-text m-0">{{ $t('builder.assistant.trial_tip') }}</p>
          <PythonPackCard v-if="trial.error.code === 'python_missing'" @ready="tryAny" />
        </template>
      </section>

      <div class="modal-actions">
        <button v-if="step > 1" type="button" class="btn-secondary" @click="step -= 1">
          <AppIcon name="arrowLeft" /> {{ $t('builder.assistant.back') }}
        </button>
        <span class="spacer"></span>
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button v-if="step < 4" type="button" class="btn-primary" :disabled="!canNext" data-testid="assistant-next" @click="goNext">
          {{ $t('builder.assistant.next') }} <AppIcon name="arrowRight" />
        </button>
        <button v-else type="button" class="btn-primary" :disabled="saving || !check?.ok" data-testid="assistant-save" @click="save">
          {{ $t('builder.assistant.save') }}
        </button>
      </div>
    </div>
  </BaseModal>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'
import AddonPictures from '@/components/domain/addons/AddonPictures.vue'
import PythonPackCard from '@/components/domain/addons/PythonPackCard.vue'
import AddonSettingsForm from '@/components/domain/addons/AddonSettingsForm.vue'
import BuilderChart from '@/components/domain/analysis/BuilderChart.vue'
import BuilderTable from '@/components/domain/analysis/BuilderTable.vue'
import { ANALYSIS_ADDON_EXAMPLES, PRACTICE_ANSWER } from '@/addons/analysis/index.js'
import { buildAnalysisTemplate } from '@/addons/analysisTemplate'
import { RECORDING_TEMPLATES, buildRecordingTemplate, checkAgainstSample, recordingTemplate } from '@/addons/recordingTemplate'
import { useAuth } from '@/composables/useAuth'
import { formatCell } from '@/utils/analysis'
import { RECORDING_COLUMNS, runRecordings } from '@/utils/addons/recordingRun'
import { encodeRecording, fittingSettings, rareMarkersFirst, sampleEntry } from '@/utils/addons/sampleRecording'
import { SAMPLE_MAX, SAMPLE_TABLE, problemForAi, wishReady, wishText } from '@/utils/addons/addonAssistant'
import { readAddonResult } from '@/utils/addons/addonResults'
import { MAX_SOURCE_ROWS, addonSettings, checkAnalysisAddon } from '@/utils/addons/analysisAddons'
import { runAnalysisAddon } from '@/utils/addons/analysisRun'
import { copyText } from '@/utils/files/clipboard'

const props = defineProps({ isOpen: Boolean })
const emit = defineEmits(['close', 'saved'])
const { t, te, locale } = useI18n()
const auth = useAuth()
const kinds = computed(() => ['step', 'source', ...(auth.can('recording_addons', 'edit') ? ['recording'] : [])])

const step = ref(1)
const EMPTY = { kind: 'step', wish: '', sample: '', template: '', python: false }
const form = reactive({ ...EMPTY })
const answer = ref('')
const settings = ref({})
const trial = ref(null)
const running = ref(false)
const saving = ref(false)
const copied = ref('')
const copyFailed = ref(false)

const order = computed(() => {
  if (form.kind === 'recording')
    return buildRecordingTemplate(form.wish, { language: locale.value, python: form.python, template: form.template || 'free' })
  if (form.python) return buildRecordingTemplate(wishText(form, locale.value), { language: locale.value, python: true, kind: form.kind })
  return buildAnalysisTemplate(wishText(form, locale.value), locale.value)
})
const practiceAnswer = () => {
  if (form.kind !== 'recording') return PRACTICE_ANSWER
  const forTemplate = ['heart', 'quality'].includes(form.template) ? `recording_${form.template}` : 'recording_response'
  const key = form.python ? 'recording_response_mne' : forTemplate
  return ANALYSIS_ADDON_EXAMPLES.find(example => example.key === key).code
}
const templateWish = (id) => (id && id !== 'free' ? t(`builder.assistant.recording.${id}.wish`) : '')
const chooseTemplate = (id) => {
  if (!form.wish.trim() || form.wish === templateWish(form.template)) form.wish = templateWish(id)
  form.template = id
}
watch(() => form.kind, (kind, before) => {
  if (kind === 'recording' && !form.template) chooseTemplate('response')
  else if (before === 'recording' && form.wish === templateWish(form.template)) Object.assign(form, { wish: '', template: '' })
})
const check = computed(() => (answer.value.trim() ? checkAnalysisAddon(answer.value) : null))
const canNext = computed(() => {
  if (step.value === 1) return wishReady(form)
  return step.value !== 3 || Boolean(check.value?.ok)
})

const checkText = (code, params = {}) => {
  const key = [`builder.addon_check.${code}`, `addons.error.${code}`, `addons.note.${code}`].find(k => te(k))
  return key ? t(key, params) : code
}
const checkProblem = computed(() => (check.value && !check.value.ok ? checkText(check.value.error.code, check.value.error.params) : ''))
const checkNotes = computed(() => (check.value?.notes || []).map(item => checkText(item.code, item.params)))
const trialProblem = computed(() => {
  const error = trial.value?.error
  if (!error) return ''
  return te(`builder.errors.${error.code}`) ? t(`builder.errors.${error.code}`, error.params || {}) : error.code
})

const flash = (what) => {
  copied.value = what
  setTimeout(() => { if (copied.value === what) copied.value = '' }, 2500)
}
const copyOrder = async () => {
  copyFailed.value = !(await copyText(order.value))
  if (!copyFailed.value) flash('order')
}
const copyProblem = async (text) => {
  if (await copyText(problemForAi(text, locale.value))) flash('problem')
}

const prefill = () => {
  const used = new Set()
  const values = {}
  for (const setting of check.value?.manifest.settings || []) {
    if (setting.type !== 'column' || setting.optional) continue
    const column = SAMPLE_TABLE.columns.find(entry => !used.has(entry.key) && (!setting.numbers || entry.type === 'number'))
    if (column) {
      values[setting.key] = column.key
      used.add(column.key)
    }
  }
  const offer = sample.value && { markers: rareMarkersFirst(sample.value.recording.markers), channels: sample.value.channels }
  settings.value = offer ? fittingSettings(check.value.manifest, values, offer, true) : values
}

const status = ref('')
const onStatus = ({ step: now }) => { status.value = now }
const runningText = computed(() =>
  ['files', 'start', 'libraries'].includes(status.value) ? t(`builder.python.${status.value}`) : t('builder.addons.running')
)
const sample = computed(() => (check.value?.manifest?.kind === 'recording' ? sampleEntry(check.value.manifest.signal, locale.value) : null))
const compared = computed(() =>
  sample.value && trial.value?.table ? checkAgainstSample(recordingTemplate(form.template), trial.value.table, locale.value) : null
)
const comparison = computed(() => ({
  what: t(`builder.assistant.recording.${form.template}.expected`),
  expected: `${compared.value.expected} ${compared.value.unit}`,
  found: `${formatCell(compared.value.found, 'number')} ${compared.value.unit}`
}))
const tryRecording = async () => {
  const { settings: clean, missing } = addonSettings(check.value.manifest, settings.value, null)
  if (missing.length) {
    trial.value = { error: { code: 'addon_choose', params: { names: missing.join(', ') } } }
    return
  }
  running.value = true
  trial.value = null
  status.value = ''
  const fixed = new Set(RECORDING_COLUMNS.map(([key]) => key))
  try {
    const answer = await runRecordings({
      addon: { code: check.value.code, manifest: check.value.manifest },
      settings: clean,
      language: locale.value,
      entries: [sample.value],
      load: async (entry) => encodeRecording(entry.recording),
      t,
      onStatus
    })
    const table = answer.tables?.[0]
    trial.value = answer.error ? answer : { ...answer, table: { columns: table.columns.filter(column => !fixed.has(column.key)), rows: table.rows } }
  } finally {
    running.value = false
  }
}

const run = async (input, maxRows) => {
  running.value = true
  trial.value = null
  status.value = ''
  try {
    const result = await runAnalysisAddon(check.value.code, { ...input, language: locale.value }, { onStatus })
    trial.value = result.error ? { error: result.error } : readAddonResult(result.result, maxRows)
  } finally {
    running.value = false
  }
}
const tryOut = () => {
  if (!check.value?.ok || check.value.manifest.kind !== 'step') return
  const { settings: clean, missing } = addonSettings(check.value.manifest, settings.value, SAMPLE_TABLE)
  if (missing.length) {
    trial.value = { error: { code: 'addon_choose', params: { names: missing.join(', ') } } }
    return
  }
  run({ table: SAMPLE_TABLE, settings: clean, files: [] })
}
const tryFiles = async (event) => {
  const chosen = [...(event.target.files || [])]
  event.target.value = ''
  if (!chosen.length || !check.value?.ok) return
  const files = await Promise.all(chosen.map(async file => ({ name: file.name, text: await file.text() })))
  const { settings: clean } = addonSettings(check.value.manifest, settings.value, null)
  run({ table: null, settings: clean, files }, MAX_SOURCE_ROWS)
}

const tryAny = () => {
  if (check.value?.manifest.kind === 'recording') tryRecording()
  else tryOut()
}

const goNext = () => {
  if (!canNext.value) return
  step.value += 1
  if (step.value === 4) {
    prefill()
    tryAny()
  }
}

const save = async () => {
  if (saving.value || !check.value?.ok) return
  saving.value = true
  try {
    const response = await api.post('analysis/addons/', { html: check.value.code }, { hideToast: true })
    emit('saved', response.data)
  } catch (error) {
    reportApiError(error)
  } finally {
    saving.value = false
  }
}

watch(() => props.isOpen, (open) => {
  if (!open) return
  step.value = 1
  Object.assign(form, EMPTY)
  answer.value = ''
  settings.value = {}
  trial.value = null
  copied.value = ''
  copyFailed.value = false
})
</script>

<style scoped>
.assistant-steps { list-style: none; display: flex; flex-wrap: wrap; gap: var(--space-2) var(--space-4); padding: 0; margin: 0 0 var(--space-4); }
.assistant-steps li { display: flex; align-items: center; gap: var(--space-2); color: var(--text-muted); font-size: var(--fs-sm); }
.assistant-steps li.current { color: var(--text); font-weight: var(--fw-semibold); }
.assistant-num { width: 1.6rem; height: 1.6rem; border-radius: var(--radius-full); display: inline-flex; align-items: center; justify-content: center;
  border: 1px solid var(--border); background: var(--surface); }
.assistant-steps li.current .assistant-num, .assistant-steps li.done .assistant-num { background: var(--accent); color: var(--on-accent);
  border-color: var(--accent); }
.assistant-body { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--space-3); }
.kind-choice { border: 0; padding: 0; margin: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr)); gap: var(--space-3); }
.kind-choice legend { font-weight: var(--fw-medium); margin-bottom: var(--space-2); padding: 0; }
.kind-card { display: flex; flex-direction: column; gap: var(--space-1); padding: var(--space-3); border: 2px solid var(--border);
  border-radius: var(--radius); cursor: pointer; background: var(--surface); }
.kind-card.chosen { border-color: var(--accent); background: var(--accent-subtle); }
.kind-card:focus-within { box-shadow: var(--focus-ring); }
.kind-title { font-weight: var(--fw-semibold); }
.kind-desc { font-size: var(--fs-sm); color: var(--text-muted); }
.template-choice { border: 0; padding: 0; margin: 0; display: flex; flex-wrap: wrap; gap: var(--space-2); }
.template-choice legend { font-weight: var(--fw-medium); margin-bottom: var(--space-2); padding: 0; }
.template-chip { display: inline-flex; gap: var(--space-2); align-items: center; padding: var(--space-2) var(--space-3);
  border: 2px solid var(--border); border-radius: var(--radius);
  background: var(--surface); color: var(--text); cursor: pointer; font: inherit; }
.template-chip.chosen { border-color: var(--accent); background: var(--accent-subtle); }
.template-chip:focus-visible { outline: none; box-shadow: var(--focus-ring); }
.python-choice { display: flex; gap: var(--space-2); align-items: flex-start; }
.python-choice input { margin-top: 0.25rem; }
.compare { margin: 0; }
.wish-examples { display: flex; flex-wrap: wrap; gap: var(--space-2); align-items: center; }
.field-label { font-weight: var(--fw-medium); }
.mono { font-family: var(--font-mono, monospace); font-size: var(--fs-sm); }
.plain-steps { margin: 0; padding-left: var(--space-5); display: grid; gap: var(--space-1); }
.order-text summary { cursor: pointer; color: var(--text-muted); }
.order-text textarea { margin-top: var(--space-2); }
.ok-text { color: var(--success-text); margin: 0; font-weight: var(--fw-medium); }
.error-text { color: var(--danger-text); margin: 0; }
.warning-text { color: var(--warning-text); }
.file-button { cursor: pointer; display: inline-flex; align-items: center; gap: var(--space-1); justify-self: start; }
.file-button:focus-within { box-shadow: var(--focus-ring); }
.modal-actions { display: flex; gap: var(--space-2); margin-top: var(--space-4); align-items: center; }
.spacer { flex: 1; }
</style>

<style>
.addon-assistant-dialog { width: min(820px, calc(100vw - 32px)); max-width: none; }
</style>
