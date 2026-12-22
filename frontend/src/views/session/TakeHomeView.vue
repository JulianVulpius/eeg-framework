<template>
  <div class="take-home">
    <div class="page-header">
      <h1>{{ $t('take_home.title') }}</h1>
      <router-link to="/sessions/history" class="btn-secondary no-underline"><AppIcon name="list" /> {{ $t('nav.session_history') }}</router-link>
    </div>
    <p class="page-lead">{{ $t('take_home.intro') }}</p>

    <ol class="way" :aria-label="$t('take_home.way_label')">
      <li v-for="(step, index) in ['make', 'send', 'fill', 'read']" :key="step">
        <span class="way-number" aria-hidden="true">{{ index + 1 }}</span>
        <div>
          <strong>{{ $t(`take_home.way_${step}`) }}</strong>
          <small>{{ $t(`take_home.way_${step}_text`) }}</small>
        </div>
      </li>
    </ol>

    <section class="card block" data-test="make">
      <h2 class="block-title">{{ $t('take_home.make_title') }}</h2>
      <div class="form-row form-columns">
        <div class="form-group flex-1">
          <label for="take-home-study">{{ $t('take_home.study') }}</label>
          <select id="take-home-study" v-model="eventId" class="form-control">
            <option value="">{{ $t('take_home.choose_study') }}</option>
            <option v-for="event in events" :key="event.id" :value="String(event.id)">{{ event.name }}</option>
          </select>
        </div>
        <div class="form-group flex-1">
          <label for="take-home-appointment">{{ $t('take_home.appointment') }}</label>
          <select id="take-home-appointment" v-model.number="order" class="form-control" :disabled="!appointmentOptions.length">
            <option v-for="option in appointmentOptions" :key="option.order" :value="option.order">
              {{ $t('take_home.appointment_option', { n: option.order, names: option.names.join(' / ') }) }}{{ option.usable ? '' : ` – ${$t('take_home.appointment_none')}` }}
            </option>
          </select>
        </div>
      </div>

      <p v-if="loading" class="hint">{{ $t('common.loading') }}</p>
      <p v-else-if="eventId && overview && !overview.rows.length" class="note note-warning">{{ $t('take_home.no_subjects') }}</p>
      <template v-else-if="eventId && overview && currentAppointment">
        <p v-if="!currentAppointment.usable" class="note note-warning" data-test="no-questionnaire">
          {{ $t('take_home.appointment_none_hint') }}
        </p>
        <div v-else class="content-box" data-test="content">
          <p class="m-0">
            <strong>{{ $t('take_home.content_in') }}</strong>
            {{ $t('take_home.content_summary', { pages: content.pages, questions: content.questions }) }}
          </p>
          <p v-if="content.leftOut.length" class="m-0">
            <strong>{{ $t('take_home.content_out') }}</strong>
            <span v-for="(item, index) in content.leftOut" :key="item.type">{{ index ? '; ' : ' ' }}{{ kindLabel(item.type) }}<template v-if="item.names.length"> ({{ item.names.join(', ') }})</template></span>.
            {{ $t('take_home.content_out_hint') }}
          </p>
          <p v-if="content.teamPages" class="m-0">{{ $t('take_home.content_team', { n: content.teamPages }) }}</p>
        </div>

        <div class="table-wrap">
          <table class="report-table" data-test="subjects">
            <thead>
              <tr>
                <th class="check-cell">
                  <input
                    type="checkbox" :checked="allChosen" :indeterminate.prop="someChosen && !allChosen"
                    :disabled="!selectableRows.length" :aria-label="$t('take_home.choose_all')" @change="toggleAll($event.target.checked)"
                  />
                </th>
                <th>{{ $t('take_home.subject') }}</th>
                <th>{{ $t('take_home.group') }}</th>
                <th>{{ $t('take_home.state') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in rows" :key="row.key" :class="{ 'is-off': !row.selectable }">
                <td class="check-cell">
                  <input
                    :id="`take-home-row-${row.key}`" v-model="chosen" type="checkbox" :value="row.key" :disabled="!row.selectable"
                    :aria-label="$t('take_home.choose_subject', { id: row.identifier })"
                  />
                </td>
                <td><label :for="`take-home-row-${row.key}`" class="row-label">{{ row.identifier }}</label></td>
                <td>{{ row.group_name }}</td>
                <td>
                  <span class="state" :class="`state-${row.status}`">{{ $t(`take_home.state_${row.status}`) }}</span>
                  <small v-if="row.status === 'waiting'" class="state-date">{{ $t('take_home.state_since', { date: formatDate(row.take_home.created_at) }) }}</small>
                  <small v-else-if="row.status === 'answered'" class="state-date">{{ formatDate(row.take_home.imported_at) }}</small>
                  <small v-if="row.selectable === false && row.status !== 'none'" class="state-date">{{ $t('take_home.no_right') }}</small>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <template v-if="currentAppointment.usable && canEdit">
          <div class="form-row form-columns options">
            <div class="form-group flex-1">
              <label for="take-home-reply">{{ $t('take_home.reply_to') }}</label>
              <input
                id="take-home-reply" v-model="replyTo" type="email" class="form-control" maxlength="254" autocomplete="email"
                :class="{ 'input-invalid': !replyOk }" :aria-invalid="replyOk ? null : 'true'" aria-describedby="take-home-reply-hint"
              />
              <small id="take-home-reply-hint" class="hint-text">{{ replyOk ? $t('take_home.reply_to_hint') : $t('take_home.reply_to_invalid') }}</small>
            </div>
            <div class="form-group flex-1">
              <label for="take-home-note">{{ $t('take_home.note') }}</label>
              <textarea id="take-home-note" v-model="note" class="form-control" rows="2" maxlength="600" aria-describedby="take-home-note-hint"></textarea>
              <small id="take-home-note-hint" class="hint-text">{{ $t('take_home.note_hint') }}</small>
            </div>
          </div>
          <div class="action-line">
            <button type="button" class="btn-primary" data-test="make-files" :disabled="!chosen.length || !replyOk || busy" @click="makeFiles">
              <AppIcon name="download" /> {{ chosen.length > 1 ? $t('take_home.make_many', { n: chosen.length }) : $t('take_home.make_one') }}
            </button>
            <button v-if="waitingKeys.length" type="button" class="btn-secondary btn-sm" @click="chosen = [...waitingKeys]">
              {{ $t('take_home.choose_waiting', { n: waitingKeys.length }) }}
            </button>
            <small class="hint m-0">{{ $t('take_home.make_hint') }}</small>
          </div>
        </template>
        <p v-if="problem" class="note note-danger" role="alert">{{ problem }}</p>
        <div v-if="made" class="note note-success made" role="status" data-test="made">
          <strong>{{ $t(made.count > 1 ? 'take_home.made_many' : 'take_home.made_one', { file: made.file, n: made.count }) }}</strong>
          <ol>
            <li>{{ $t('take_home.made_step_open') }}</li>
            <li>{{ $t(made.count > 1 ? 'take_home.made_step_send_many' : 'take_home.made_step_send') }}</li>
            <li>{{ $t('take_home.made_step_read') }}</li>
          </ol>
          <button type="button" class="btn-link" data-testid="mail-toggle" :aria-expanded="showMail ? 'true' : 'false'" @click="showMail = !showMail">{{ $t('take_home.mail_toggle') }}</button>
          <TakeHomeMail v-if="showMail" :study="currentStudy" :appointment="order" :reply-to="replyTo.trim()" :many="made.count > 1" />
        </div>
      </template>
    </section>

    <section class="card block" data-test="read">
      <h2 class="block-title">{{ $t('take_home.read_title') }}</h2>
      <p class="hint m-0">{{ $t('take_home.read_hint') }}</p>
      <template v-if="canEdit">
        <div class="action-line">
          <label for="take-home-files" class="sr-only">{{ $t('take_home.files_label') }}</label>
          <FileField ref="fileInput" input-id="take-home-files" multiple accept=".json,.txt,application/json,text/plain" @change="onFiles" />
          <button type="button" class="btn-link" :aria-expanded="showCode ? 'true' : 'false'" aria-controls="take-home-code-box" @click="showCode = !showCode">
            {{ $t('take_home.code_toggle') }}
          </button>
        </div>
        <div v-show="showCode" id="take-home-code-box" class="form-group code-box">
          <label for="take-home-code">{{ $t('take_home.code_label') }}</label>
          <textarea id="take-home-code" v-model="codeText" class="form-control code" rows="5" spellcheck="false" @input="resetResult"></textarea>
          <small class="hint-text">{{ $t('take_home.code_hint') }}</small>
        </div>
        <div class="action-line">
          <button type="button" class="btn-primary" data-test="check" :disabled="!hasAnswers || busy" @click="readAnswers(true)">
            {{ busy && checking ? $t('take_home.checking') : $t('take_home.check') }}
          </button>
        </div>
      </template>
      <p v-else class="note note-warning">{{ $t('take_home.read_no_right') }}</p>
      <p v-if="readProblem" class="note note-danger" role="alert">{{ readProblem }}</p>

      <div v-if="result" class="result" aria-live="polite" data-test="result">
        <h3 class="result-title">{{ result.dry_run ? $t('take_home.result_check') : $t('take_home.result_done') }}</h3>
        <ul class="answers">
          <li v-for="(row, index) in result.rows" :key="index" class="answer" :class="`is-${answerOutcome(row)}`">
            <div class="answer-head">
              <span class="answer-sign" aria-hidden="true"><AppIcon :name="{ ok: 'check', nothing: 'minus', error: 'x' }[answerOutcome(row)]" :tone="{ ok: 'ok', nothing: 'muted', error: 'error' }[answerOutcome(row)]" :size="14" /></span>
              <div class="answer-text">
                <strong v-if="row.identifier">{{ $t('take_home.answer_of', { id: row.identifier, n: row.appointment, study: row.study }) }}</strong>
                <strong v-else>{{ fileLabel(row.file) }}</strong>
                <small v-if="row.identifier">{{ fileLabel(row.file) }}<template v-if="row.filled_at"> · {{ $t('take_home.filled_at', { date: formatDate(row.filled_at) }) }}</template></small>
                <span v-if="row.status === 'error'" class="answer-problem">{{ rowProblem(row) }}</span>
                <span v-else-if="!row.summary.save">{{ $t('take_home.answer_nothing') }}</span>
                <span v-else>{{ $t(result.dry_run ? 'take_home.answer_would_save' : 'take_home.answer_saved', { n: row.summary.save }) }}</span>
                <span v-if="row.status === 'ok' && row.summary.kept" class="answer-kept">{{ $t('take_home.answer_kept', { n: row.summary.kept }) }}</span>
              </div>
              <router-link
                v-if="!result.dry_run && row.status === 'ok'" class="btn-secondary btn-sm no-underline"
                :to="{ path: '/sessions/reports/single', query: { sessionId: row.session } }"
              >{{ $t('take_home.to_report') }}</router-link>
            </div>
            <details v-if="row.forms && row.forms.length" class="answer-details">
              <summary>{{ $t('take_home.show_answers') }}</summary>
              <table v-for="form in row.forms" :key="form.component" class="report-table answer-table">
                <caption>{{ form.name }}</caption>
                <thead>
                  <tr><th>{{ $t('take_home.question') }}</th><th>{{ $t('take_home.answer') }}</th><th>{{ $t('take_home.what_happens') }}</th></tr>
                </thead>
                <tbody>
                  <tr v-for="question in form.questions" :key="question.id" :class="`q-${question.state}`">
                    <td>{{ question.name }}</td>
                    <td>{{ shown(question, question.value) }}</td>
                    <td>
                      {{ $t(`take_home.q_${question.state}`) }}
                      <small v-if="['kept', 'overwrite'].includes(question.state)" class="state-date">{{ $t('take_home.q_stored', { value: shown(question, question.old) }) }}</small>
                      <small v-if="question.state === 'invalid' && question.message" class="state-date">{{ question.message }}</small>
                    </td>
                  </tr>
                </tbody>
              </table>
            </details>
          </li>
        </ul>
        <label v-if="result.summary.kept || mode === 'overwrite'" class="checkbox-line">
          <input v-model="overwrite" type="checkbox" data-test="overwrite" @change="readAnswers(true)" />
          <span>{{ $t('take_home.overwrite') }}</span>
        </label>
        <div class="action-line">
          <button v-if="result.dry_run && result.summary.save" type="button" class="btn-primary" data-test="save" :disabled="busy" @click="readAnswers(false)">
            {{ $t('take_home.save', { n: result.summary.save }) }}
          </button>
          <button v-if="!result.dry_run" type="button" class="btn-secondary" @click="startOver">{{ $t('take_home.next_answers') }}</button>
          <small v-if="result.dry_run && result.summary.error && result.summary.save" class="hint m-0">{{ $t('take_home.errors_skipped') }}</small>
        </div>
      </div>
    </section>

    <section class="card block limits">
      <h2 class="block-title">{{ $t('take_home.limits_title') }}</h2>
      <ul>
        <li v-for="key in ['questions', 'computer', 'mail', 'identity']" :key="key">{{ $t(`take_home.limit_${key}`) }}</li>
      </ul>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { downloadBlob } from '@/utils/systemSettings'
import { formatAnswer } from '@/utils/metadataValues'
import TakeHomeMail from '@/components/domain/session/TakeHomeMail.vue'
import FileField from '@/components/ui/FileField.vue'
import {
  answerOutcome, answersFormData, appointments, blobJson, contentOf, fileNameOf, filesRequest, problemText,
  replyAddressOk, rowsOf, suggested
} from '@/utils/takeHome'

const { t, te, locale } = useI18n()
const route = useRoute()
const auth = useAuth()
const { formatDate } = useFormatters()

const canEdit = computed(() => auth.canSomewhere('sessions', 'edit'))
const events = ref([])
const eventId = ref('')
const overview = ref(null)
const loading = ref(false)
const order = ref(null)
const chosen = ref([])
const replyTo = ref('')
const note = ref('')
const busy = ref(false)
const problem = ref('')
const made = ref(null)
const showMail = ref(false)
const currentStudy = computed(() => events.value.find(event => String(event.id) === eventId.value)?.name || '')

const appointmentOptions = computed(() => appointments(overview.value))
const currentAppointment = computed(() => appointmentOptions.value.find(option => option.order === order.value) || null)
const rows = computed(() => (order.value === null ? [] : rowsOf(overview.value, order.value)))
const selectableRows = computed(() => rows.value.filter(row => row.selectable))
const content = computed(() => contentOf(overview.value, order.value))
const waitingKeys = computed(() => rows.value.filter(row => row.selectable && row.status === 'waiting').map(row => row.key))
const allChosen = computed(() => selectableRows.value.length > 0 && selectableRows.value.every(row => chosen.value.includes(row.key)))
const someChosen = computed(() => chosen.value.length > 0)
const replyOk = computed(() => replyAddressOk(replyTo.value))

const kindLabel = (type) => (te(`take_home.kind_${type}`) ? t(`take_home.kind_${type}`) : t('take_home.kind_other'))
const toggleAll = (on) => { chosen.value = on ? selectableRows.value.map(row => row.key) : [] }

const REPLY_KEY = 'eeg-take-home-reply'
try { replyTo.value = window.localStorage.getItem(REPLY_KEY) || '' } catch {}

const loadOverview = async (keepChoice = false) => {
  if (!eventId.value) {
    overview.value = null
    return
  }
  loading.value = true
  try {
    overview.value = (await api.get('take-home/overview/', { params: { event: eventId.value } })).data
    const options = appointments(overview.value)
    if (!options.some(option => option.order === order.value)) {
      order.value = (options.find(option => option.usable) || options[0] || { order: null }).order
    }
    if (!keepChoice) chosen.value = suggested(rows.value)
  } catch (error) {
    overview.value = null
    reportApiError(error)
  } finally {
    loading.value = false
  }
}

watch(eventId, () => {
  order.value = null
  made.value = null
  problem.value = ''
  loadOverview()
})
watch(order, () => {
  chosen.value = suggested(rows.value)
  made.value = null
  problem.value = ''
})

const makeFiles = async () => {
  const body = filesRequest(rows.value, chosen.value, replyTo.value, note.value)
  if (!body.items.length) return
  busy.value = true
  problem.value = ''
  made.value = null
  try {
    const res = await api.post('take-home/files/', body, { responseType: 'blob', timeout: 0, hideToast: true })
    const file = fileNameOf(res.headers?.['content-disposition'], body.items.length > 1 ? 'Frageboegen.zip' : 'Fragebogen.html')
    downloadBlob(res.data, file)
    made.value = { file, count: body.items.length }
    try { window.localStorage.setItem(REPLY_KEY, body.reply_to) } catch {}
    await loadOverview(true)
    chosen.value = []
  } catch (error) {
    const data = await blobJson(error.response?.data)
    if (data?.error_code === 'TAKE_HOME') problem.value = problemText(data, t, te)
    else reportApiError(error)
  } finally {
    busy.value = false
  }
}

const fileInput = ref(null)
const files = ref([])
const codeText = ref('')
const showCode = ref(false)
const result = ref(null)
const readProblem = ref('')
const checking = ref(false)
const overwrite = ref(false)
const mode = computed(() => (overwrite.value ? 'overwrite' : 'fill'))
const hasAnswers = computed(() => files.value.length > 0 || codeText.value.trim() !== '')

const resetResult = () => {
  result.value = null
  readProblem.value = ''
}
const onFiles = (event) => {
  files.value = [...(event.target.files || [])]
  resetResult()
}
const startOver = () => {
  resetResult()
  files.value = []
  codeText.value = ''
  overwrite.value = false
  fileInput.value?.clear()
}

const readAnswers = async (dryRun) => {
  if (!hasAnswers.value) return
  busy.value = true
  checking.value = dryRun
  readProblem.value = ''
  try {
    const res = await api.post('take-home/answers/', answersFormData(files.value, codeText.value, mode.value, dryRun), {
      timeout: 0, headers: { 'Content-Type': 'multipart/form-data' }, hideToast: true
    })
    result.value = res.data
    if (!dryRun) await loadOverview(true)
  } catch (error) {
    const data = error.response?.data
    if (error.response?.status === 400 && data?.error_code === 'TAKE_HOME') {
      result.value = null
      readProblem.value = problemText(data, t, te)
    } else {
      reportApiError(error)
    }
  } finally {
    busy.value = false
    checking.value = false
  }
}

const fileLabel = (name) => {
  const match = /^code (\d+)$/.exec(name)
  return match ? t('take_home.code_n', { n: match[1] }) : name
}
const rowProblem = (row) => problemText({ code: row.code, params: row.params, detail: row.message }, t, te)
const shown = (question, value) => formatAnswer(question.type, value, t, null, locale.value)

onMounted(async () => {
  try {
    events.value = (await api.get('events/')).data
  } catch (error) { reportApiError(error) }
  const wanted = String(route.query.event || '')
  if (wanted && events.value.some(event => String(event.id) === wanted)) eventId.value = wanted
  else if (events.value.length === 1) eventId.value = String(events.value[0].id)
})
</script>

<style scoped>
.way { list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: var(--space-3); margin: 0 0 var(--space-5); padding: 0; }
.way li { display: flex; gap: var(--space-3); align-items: flex-start; padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); }
.way-number { flex: none; width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; background: var(--accent-subtle); color: var(--accent-text); font-weight: var(--fw-semibold); font-size: var(--fs-sm); }
.way strong { display: block; }
.way small { color: var(--text-muted); font-size: var(--fs-sm); line-height: 1.4; display: block; margin-top: 2px; }
.block { margin-bottom: var(--space-4); }
.block-title { margin-top: 0; }
.content-box { display: grid; gap: 4px; padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); font-size: var(--fs-sm); margin-bottom: var(--space-3); line-height: 1.5; }
.table-wrap { max-height: 46vh; overflow: auto; border: 1px solid var(--border); border-radius: var(--radius); }
.check-cell { width: 44px; text-align: center; }
.check-cell input { width: 18px; height: 18px; }
.row-label { font-weight: var(--fw-semibold); cursor: pointer; }
tr.is-off td { color: var(--text-muted); }
tr.is-off .row-label { font-weight: normal; cursor: default; }
.state { display: inline-block; padding: 1px 10px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface-2); font-size: var(--fs-sm); }
.state-answered { border-color: var(--success); color: var(--success-text); background: var(--success-subtle); }
.state-waiting { border-color: var(--warning-border, var(--border)); color: var(--warning-text); background: var(--warning-subtle); }
.state-date { color: var(--text-muted); font-size: var(--fs-xs); margin-left: var(--space-2); }
.options { margin-top: var(--space-4); }
.action-line { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; margin-top: var(--space-3); }
.btn-link { background: none; border: none; padding: 0; color: var(--accent-text); text-decoration: underline; cursor: pointer; font: inherit; font-size: var(--fs-sm); }
.code-box { margin-top: var(--space-3); }
.code { font-family: var(--font-mono, ui-monospace, Consolas, monospace); font-size: var(--fs-sm); }
.made { padding: var(--space-3) var(--space-4); margin-top: var(--space-3); }
.made ol { margin: var(--space-2) 0 0; padding-left: 1.3em; line-height: 1.5; }
.result { margin-top: var(--space-4); border-top: 1px solid var(--border); padding-top: var(--space-3); }
.result-title { margin: 0 0 var(--space-2); font-size: var(--fs-md); }
.answers { list-style: none; margin: 0 0 var(--space-3); padding: 0; display: grid; gap: var(--space-2); }
.answer { border: 1px solid var(--border); border-left-width: 4px; border-radius: var(--radius); padding: var(--space-3); background: var(--surface); }
.answer.is-ok { border-left-color: var(--success); }
.answer.is-error { border-left-color: var(--danger); }
.answer-head { display: flex; align-items: flex-start; gap: var(--space-3); }
.answer-sign { flex: none; width: 24px; text-align: center; font-weight: var(--fw-semibold); }
.is-ok .answer-sign { color: var(--success-text); }
.is-error .answer-sign { color: var(--danger-text); }
.answer-text { flex: 1; min-width: 0; display: grid; gap: 2px; overflow-wrap: anywhere; }
.answer-text small { color: var(--text-muted); font-size: var(--fs-xs); }
.answer-problem { color: var(--danger-text); }
.answer-kept { color: var(--warning-text); }
.answer-details { margin: var(--space-2) 0 0 36px; }
.answer-details summary { cursor: pointer; font-size: var(--fs-sm); color: var(--accent-text); }
.answer-table { margin-top: var(--space-2); width: 100%; }
.answer-table caption { text-align: left; font-weight: var(--fw-semibold); font-size: var(--fs-sm); padding: var(--space-2) 0; }
.answer-table td { overflow-wrap: anywhere; }
tr.q-same td, tr.q-empty td { color: var(--text-muted); }
tr.q-invalid td, tr.q-missing td { background: color-mix(in srgb, var(--danger) 8%, transparent); }
tr.q-kept td { background: color-mix(in srgb, var(--warning, #d97706) 8%, transparent); }
.checkbox-line { display: flex; align-items: center; gap: var(--space-2); font-weight: normal; margin-top: var(--space-2); }
.limits ul { margin: 0; padding-left: 1.2em; color: var(--text-2); font-size: var(--fs-sm); line-height: 1.6; }
</style>
