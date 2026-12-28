<template>
  <div>
    <div class="incoming-head">
      <small class="text-muted">{{ $t('lsl.incoming.folder') }}: <code>{{ folder || '-' }}</code></small>
      <button type="button" class="btn btn-secondary btn-sm" :disabled="loading || !!busy" @click="load">
        <AppIcon name="refresh" /> {{ $t('lsl.incoming.refresh') }}
      </button>
    </div>
    <div v-if="canImport" class="incoming-other">
      <label for="incoming-files" class="hint-text">{{ $t('lsl.incoming.other') }}</label>
      <FileField ref="field" input-id="incoming-files" multiple :accept="RECORDING_KINDS" :disabled="!!busy" @change="addFiles" />
    </div>
    <ul v-if="results.length" class="result-list" aria-live="polite" data-testid="incoming-results">
      <li v-for="(result, index) in results" :key="index" class="note" :class="result.tone">{{ result.text }}</li>
    </ul>
    <p v-if="!files.length" class="hint">{{ loading ? $t('common.loading') : $t('lsl.incoming.empty') }}</p>
    <template v-else>
      <p class="hint">{{ $t(sessionId ? 'lsl.incoming.choose_or_above' : 'lsl.incoming.choose_session') }}</p>
      <button v-if="ready.length" type="button" class="btn btn-primary btn-sm" data-testid="incoming-all" :disabled="!!busy" @click="importAll">
        {{ $t('lsl.incoming.import_all', { n: ready.length }) }}
      </button>
      <p v-if="busy" class="hint" role="status">{{ $t('lsl.incoming.running', { n: running, total: amount, file: busy }) }}</p>
      <ul class="file-list">
        <li v-for="entry in files" :key="entry.key" data-testid="incoming-file">
          <strong>{{ entry.name }}</strong>
          <small class="text-muted">
            {{ formatDate(entry.modified) }}<template v-if="entry.duration_s"> · {{ formatElapsed(entry.duration_s) }}</template>
            · {{ formatBytes(entry.size) }}<template v-if="entry.kind"> · {{ entry.kind }}</template>
            <template v-if="entry.upload"> · {{ $t('lsl.incoming.from_here') }}</template>
          </small>
          <span v-if="entry.in_use" class="badge badge-warning">{{ $t('lsl.incoming.in_use') }}</span>
          <span v-else-if="entry.error" class="error-text">{{ entry.error }}</span>
          <template v-else>
            <span v-if="entry.streams">
              <span v-for="{ name, type } in entry.streams" :key="name + type" class="stream-chip">{{ type }}: {{ name }}</span>
              <small v-if="entry.warnings?.length" class="d-block warning-text"><AppIcon name="alert" /> {{ entry.warnings[0] }}</small>
            </span>
            <div v-if="canImport" class="file-target">
              <BaseSearchSelect
                :model-value="assigned(entry)" :input-id="`incoming-session-${entry.key}`" :options="options" :disabled="!!busy"
                :label="$t('lsl.incoming.session')" @update:model-value="chosen[entry.key] = $event"
                :null-label="$t(sessionId ? 'lsl.incoming.session_above' : 'lsl.incoming.session_none')"
                :placeholder="$t('lsl.incoming.session_none')"
              />
              <button type="button" class="btn btn-secondary btn-sm" :disabled="!sessionOf(entry) || !!busy" @click="importOne(entry)">
                {{ $t('lsl.incoming.import') }}
              </button>
            </div>
            <p v-if="foreign(entry)" class="note note-warning m-0" data-testid="foreign-name">
              {{ $t('lsl.incoming.foreign', { named: foreign(entry), own: subjectOf(entry) }) }}
            </p>
          </template>
        </li>
      </ul>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import FileField from '@/components/ui/FileField.vue'
import { useI18n } from 'vue-i18n'
import api, { failureText, reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { formatElapsed } from '@/utils/signals/biosignal'
import { localDay } from '@/utils/dates'
import { formatBytes } from '@/utils/files/files'
import { shownNumber } from '@/utils/numberText'
import { triggerCheckState } from '@/utils/signals/lsl'
import { foreignName, RECORDING_KINDS, targetLabel } from '@/utils/files/recordingMatch'

const props = defineProps({
  sessionId: { type: Number, default: null },
  sessions: { type: Array, default: () => [] },
  recordingFile: { type: String, default: '' }
})
const emit = defineEmits(['imported'])
const QUIET = { hideToast: true, silentErrors: true, timeout: 0 }
const { t } = useI18n()
const auth = useAuth()
const { formatDate, formatDay } = useFormatters()

const field = ref(null)
const inFolder = ref([])
const fromHere = ref([])
const chosen = reactive({})
const folder = ref('')
const loading = ref(false)
const busy = ref('')
const running = ref(0)
const amount = ref(0)
const results = ref([])
const canImport = computed(() => auth.canSomewhere('sessions', 'edit'))
const files = computed(() => [
  ...fromHere.value,
  ...inFolder.value.map(file => ({ ...file, in_use: file.in_use || file.name === props.recordingFile }))
])
const known = computed(() => new Map(props.sessions.map(session => [session.id, session])))
const options = computed(() => props.sessions.map(session => ({ id: session.id, name: targetLabel(session, formatDay) })))

const usable = (file) => !file.in_use && !file.error
const assigned = (file) => {
  if (file.key in chosen) return chosen[file.key]
  return known.value.has(file.match?.session) ? file.match.session : null
}
const sessionOf = (file) => assigned(file) || props.sessionId
const subjectOf = (file) => known.value.get(sessionOf(file))?.subject_identifier || ''
const foreign = (file) => foreignName(file.match?.named, subjectOf(file))
const ready = computed(() => files.value.filter(file => usable(file) && assigned(file)))

const load = async () => {
  loading.value = true
  try {
    const response = await api.get('lsl/incoming/')
    inFolder.value = response.data.files.map(file => ({ ...file, key: `folder-${file.name}` }))
    folder.value = response.data.folder
  } catch (error) {
    reportApiError(error)
  } finally {
    loading.value = false
  }
}

let counter = 0
const addFiles = async (event) => {
  const picked = [...(event.target.files || [])]
  field.value?.clear()
  if (!picked.length) return
  let matches = []
  try {
    matches = (
      await api.post('lsl/match/', { files: picked.map((file) => ({ name: file.name, day: localDay(file.lastModified) })) }, { hideToast: true })
    ).data.files
  } catch (error) { reportApiError(error) }
  fromHere.value = [...fromHere.value, ...picked.map((file, index) => ({
    key: `here-${counter++}`, name: file.name, size: file.size, modified: new Date(file.lastModified).toISOString(),
    upload: file, match: matches[index]
  }))]
}

const send = (file, session) => {
  if (!file.upload) return api.post('lsl/import/', { session, file: file.name }, QUIET)
  const data = new FormData()
  data.append('session', session)
  data.append('upload', file.upload, file.name)
  return api.post('lsl/import/', data, { ...QUIET, headers: { 'Content-Type': 'multipart/form-data' } })
}

const importedText = (file, place) => {
  if (!place) return t('lsl.incoming.imported', { file: file.name })
  const session = [place.subject_identifier, place.page_group_name].filter(Boolean).join(' · ')
  return t('lsl.incoming.imported_into', { file: file.name, session })
}
const syncText = (state, check) => {
  if (state === 'ok') return t('lsl.sync.ok', { n: check.matched, ms: shownNumber(check.max_deviation_ms ?? 0) })
  return state === 'warn' ? t('lsl.sync.warn', { matched: check.matched, total: check.triggers_in_file_window }) : ''
}

const take = async (file) => {
  const session = sessionOf(file)
  busy.value = file.name
  try {
    const { recording } = (await send(file, session)).data
    const check = recording.metadata?.trigger_check
    const state = triggerCheckState(check)
    results.value.push({
      tone: state === 'warn' ? 'note-warning' : 'note-success',
      text: `${importedText(file, known.value.get(session))} ${syncText(state, check)}`
    })
    fromHere.value = fromHere.value.filter(entry => entry !== file)
    delete chosen[file.key]
  } catch (error) {
    results.value.push({ tone: 'note-danger', text: `${file.name}: ${failureText(error, t('lsl.card.import_failed'))}` })
  }
}

const importMany = async (list) => {
  results.value = []
  amount.value = list.length
  for (const [index, file] of list.entries()) {
    running.value = index + 1
    await take(file)
  }
  busy.value = ''
  emit('imported')
  await load()
}
const importOne = (file) => importMany([file])
const importAll = () => importMany([...ready.value])

onMounted(load)

defineExpose({ load })
</script>

<style scoped>
.incoming-head { display: flex; justify-content: space-between; align-items: center; gap: var(--space-3); margin-bottom: var(--space-3);
  flex-wrap: wrap; }
.file-list { list-style: none; margin: var(--space-3) 0 0; padding: 0; }
.file-list li { display: grid; gap: 4px; justify-items: start; padding: var(--space-3) 0; border-top: 1px solid var(--border); word-break: break-word;
  }
.incoming-other { display: grid; gap: var(--space-1); justify-items: start; margin-bottom: var(--space-3); }
.file-target { display: flex; align-items: flex-end; gap: var(--space-2); flex-wrap: wrap; width: 100%; }
.file-target > :first-child { flex: 1 1 14rem; min-width: 0; }
.result-list { list-style: none; margin: 0 0 var(--space-3); padding: 0; }
.stream-chip { display: inline-block; font-size: var(--fs-xs); background: var(--surface-2); border-radius: var(--radius); padding: 1px 6px;
  margin: 0 4px 2px 0; }
.note { font-size: var(--fs-sm); padding: 6px 10px; border-radius: var(--radius); margin: var(--space-3) 0 0; }
.error-text { color: var(--danger-text); font-size: var(--fs-sm); }
.text-muted { color: var(--text-muted); }
</style>
