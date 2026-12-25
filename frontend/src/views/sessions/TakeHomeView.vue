<template>
  <div class="take-home">
    <div class="page-header">
      <h1>{{ $t('take_home.title') }}</h1>
      <router-link to="/sessions/list" class="btn-secondary no-underline"><AppIcon name="list" /> {{ $t('nav.sessions') }}</router-link>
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
      <div class="form-row">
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
              {{ $t('take_home.appointment_option',
                { n: option.order, names: option.names.join(' / ') }) }}{{ option.usable ? '' : `, ${$t('take_home.appointment_none')}` }}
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
            <span v-for="(item, index) in content.leftOut"
                  :key="item.type">{{ index ? '; ' : ' ' }}{{ kindLabel(item.type) }}<template v-if="item.names.length"> ({{ item.names.join(', ') }})</template></span>.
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
                  <small v-if="row.status === 'waiting'" class="state-date">
                    {{ $t('take_home.state_since',
                      { date: formatDate(row.take_home.created_at) }) }}<template v-if="renewed(row)">, {{ $t('take_home.state_renewed',
                        { date: formatDate(row.take_home.last_made_at) }) }}</template>
                  </small>
                  <small v-else-if="row.status === 'linked'" class="state-date">
                    {{ $t('take_home.state_until', { date: formatDate(row.link.valid_until) }) }}
                  </small>
                  <small v-else-if="row.status === 'answered'" class="state-date">{{ formatDate(row.take_home.imported_at) }}</small>
                  <small v-if="row.selectable === false && row.status !== 'none'" class="state-date">{{ $t('take_home.no_right') }}</small>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="canEdit && missingRows.length" class="action-line">
          <button type="button" class="btn-secondary btn-sm" @click="chosen = missingRows.map(row => row.key)">
            {{ $t('take_home.choose_waiting', { n: missingRows.length }) }}
          </button>
          <button
            v-if="remindRows.length" type="button" class="btn-secondary btn-sm" data-testid="remind" :aria-expanded="showReminder ? 'true' : 'false'"
            @click="showReminder = !showReminder"
          ><AppIcon name="mail" /> {{ $t('take_home.remind', { n: remindRows.length }) }}</button>
        </div>
        <TakeHomeMail
          v-if="canEdit && showReminder && remindRows.length" kind="reminder" :way="wayOf(remindRows)" :study="currentStudy" :appointment="order"
          :reply-to="replyTo.trim()" :identifiers="remindRows.map(row => row.identifier)"
        />

        <template v-if="currentAppointment.usable && canEdit">
          <div class="form-row options">
            <div class="form-group flex-1">
              <label for="take-home-reply">{{ $t('take_home.reply_to') }}</label>
              <input
                id="take-home-reply" v-model="replyTo" type="email" class="form-control" maxlength="254" autocomplete="email"
                :class="{ 'input-invalid': !replyOk }" :aria-invalid="replyOk ? null : 'true'" aria-describedby="take-home-reply-hint"
              />
              <small id="take-home-reply-hint" class="hint-text">
                {{ replyOk ? $t('take_home.reply_to_hint') : $t('take_home.reply_to_invalid') }}
              </small>
            </div>
            <div class="form-group flex-1">
              <label for="take-home-note">{{ $t('take_home.note') }}</label>
              <textarea id="take-home-note" v-model="note" class="form-control" rows="2" maxlength="600"
                        aria-describedby="take-home-note-hint"></textarea>
              <small id="take-home-note-hint" class="hint-text">{{ $t('take_home.note_hint') }}</small>
            </div>
          </div>
          <label class="checkbox-line">
            <input v-model="drafts" type="checkbox" aria-describedby="take-home-drafts-hint" data-testid="drafts" />
            <span>{{ $t('take_home.drafts') }}</span>
          </label>
          <small id="take-home-drafts-hint" class="hint-text">{{ $t('take_home.drafts_hint') }}</small>
          <p v-if="drafts" class="note note-info drafts-note">{{ $t('take_home.drafts_programs') }}</p>
          <TakeHomeMail v-if="drafts" draft :study="currentStudy" :appointment="order" :reply-to="replyTo.trim()" @change="mail = $event" />
          <div class="action-line">
            <button type="button" class="btn-primary" data-test="make-files" :disabled="!chosen.length || !replyOk || busy" @click="makeFiles">
              <AppIcon name="download" /> {{ makeLabel }}
            </button>
            <button v-if="byPhone" type="button" class="btn-secondary" data-testid="links" :disabled="!chosen.length && !showLinks"
                    :aria-expanded="showLinks ? 'true' : 'false'" @click="showLinks = !showLinks">
              {{ $t('take_home.links', { n: chosen.length }) }}
            </button>
            <small class="hint m-0">{{ $t('take_home.make_hint') }}</small>
          </div>
          <TakeHomeLinks v-if="showLinks" :key="order" :study="currentStudy" :appointment="order" :items="chosenItems(rows, chosen)"
                         :lab-only="Boolean(overview.links_lab_only)" @made="loadOverview(true)" />
        </template>
        <p v-if="problem" class="note note-danger" role="alert">{{ problem }}</p>
        <div v-if="made" class="note note-success made" role="status" data-test="made">
          <strong>{{ $t(made.count > 1 ? 'take_home.made_many' : 'take_home.made_one', { file: made.file, n: made.count }) }}</strong>
          <ol>
            <template v-if="made.drafts">
              <li>{{ $t('take_home.made_step_unpack') }}</li>
              <li>{{ $t('take_home.made_step_draft') }}</li>
            </template>
            <template v-else>
              <li>{{ $t('take_home.made_step_open') }}</li>
              <li>{{ $t(made.count > 1 ? 'take_home.made_step_send_many' : 'take_home.made_step_send') }}</li>
            </template>
            <li>{{ $t('take_home.made_step_read') }}</li>
          </ol>
          <button v-if="!made.drafts" type="button" class="btn-link" data-testid="mail-toggle" :aria-expanded="showMail ? 'true' : 'false'"
                  @click="showMail = !showMail">
            {{ $t('take_home.mail_toggle') }}
          </button>
          <TakeHomeMail v-if="showMail && !made.drafts" :study="currentStudy" :appointment="order" :reply-to="replyTo.trim()"
                        :many="made.count > 1" />
        </div>
      </template>
    </section>

    <section class="card block" data-test="read">
      <h2 class="block-title">{{ $t('take_home.read_title') }}</h2>
      <p class="hint m-0">{{ $t('take_home.read_hint') }}</p>
      <template v-if="canEdit">
        <div class="action-line">
          <label for="take-home-files" class="sr-only">{{ $t('take_home.files_label') }}</label>
          <FileField ref="fileInput" input-id="take-home-files" multiple
                     accept=".json,.txt,.zip,.eml,.msg,application/json,text/plain,application/zip,message/rfc822" @change="onFiles" />
          <button type="button" class="btn-link" :aria-expanded="showCode ? 'true' : 'false'" aria-controls="take-home-code-box"
                  @click="showCode = !showCode">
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
        <p v-if="total" class="total" data-test="total">{{ total }}</p>
        <ul class="answers">
          <TakeHomeAnswer v-for="(row, index) in shownRows" :key="index" :row="row" :checked="result.dry_run" :short="result.rows.length >= 6" />
        </ul>
        <label v-if="result.summary.kept || mode === 'overwrite'" class="checkbox-line">
          <input v-model="overwrite" type="checkbox" data-test="overwrite" @change="readAnswers(true)" />
          <span>{{ $t('take_home.overwrite') }}</span>
        </label>
        <div class="action-line">
          <button v-if="result.dry_run && result.summary.save" type="button" class="btn-primary" data-test="save" :disabled="busy"
                  @click="readAnswers(false)">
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
import { downloadBlob, fileNameOf } from '@/utils/files/files'
import { phonesReachThis } from '@/utils/participants/invitation'
import { latestOnly } from '@/utils/latest'
import TakeHomeAnswer from '@/components/domain/sessions/TakeHomeAnswer.vue'
import TakeHomeLinks from '@/components/domain/sessions/TakeHomeLinks.vue'
import TakeHomeMail from '@/components/domain/sessions/TakeHomeMail.vue'
import FileField from '@/components/ui/FileField.vue'
import { useStudyMemory } from '@/composables/useStudyMemory'
import {
  answersFormData, appointments, chosenItems, contentOf, filesRequest, missing, problemsFirst, problemText, reminded,
  replyAddressOk, rowsOf, startOrder, suggested, wayOf
} from '@/utils/participants/takeHome'

const { t, te } = useI18n()
const route = useRoute()
const auth = useAuth()
const { formatDate, formatDay } = useFormatters()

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
const drafts = ref(false)
const mail = ref(null)
const showReminder = ref(false)
const showLinks = ref(false)
const byPhone = computed(() => phonesReachThis(auth.user.value))
const currentStudy = computed(() => events.value.find(event => String(event.id) === eventId.value)?.name || '')

const appointmentOptions = computed(() => appointments(overview.value))
const currentAppointment = computed(() => appointmentOptions.value.find(option => option.order === order.value) || null)
const rows = computed(() => (order.value === null ? [] : rowsOf(overview.value, order.value)))
const selectableRows = computed(() => rows.value.filter(row => row.selectable))
const content = computed(() => contentOf(overview.value, order.value))
const missingRows = computed(() => missing(rows.value))
const remindRows = computed(() => reminded(rows.value))
const renewed = (row) => row.take_home.last_made_at && formatDay(row.take_home.last_made_at) !== formatDay(row.take_home.created_at)
const makeLabel = computed(() => {
  const n = chosen.value.length
  if (drafts.value) return t('take_home.make_drafts', { n }, Math.max(1, n))
  return n > 1 ? t('take_home.make_many', { n }) : t('take_home.make_one')
})
const allChosen = computed(() => selectableRows.value.length > 0 && selectableRows.value.every(row => chosen.value.includes(row.key)))
const someChosen = computed(() => chosen.value.length > 0)
const replyOk = computed(() => replyAddressOk(replyTo.value))

const kindLabel = (type) => (te(`take_home.kind_${type}`) ? t(`take_home.kind_${type}`) : t('take_home.kind_other'))
const toggleAll = (on) => { chosen.value = on ? selectableRows.value.map(row => row.key) : [] }

const REPLY_KEY = 'eeg-take-home-reply'
try { replyTo.value = window.localStorage.getItem(REPLY_KEY) || '' } catch {}

const askOverview = latestOnly()
const loadOverview = async (keepChoice = false) => {
  const isLatest = askOverview()
  if (!eventId.value) {
    overview.value = null
    return
  }
  loading.value = !keepChoice
  try {
    const { data } = await api.get('take-home/overview/', { params: { event: eventId.value } })
    if (!isLatest()) return
    overview.value = data
    if (!appointments(overview.value).some(option => option.order === order.value)) order.value = startOrder(overview.value)
    if (!keepChoice) chosen.value = suggested(rows.value)
  } catch (error) {
    if (isLatest()) overview.value = null
    reportApiError(error)
  } finally {
    if (isLatest()) loading.value = false
  }
}

const { recallStudy, rememberStudy } = useStudyMemory()
watch(eventId, (id) => {
  if (id) rememberStudy(id)
  order.value = null
  made.value = null
  problem.value = ''
  loadOverview()
})
watch(order, () => {
  showReminder.value = false
  showLinks.value = false
  chosen.value = suggested(rows.value)
  made.value = null
  problem.value = ''
})

const makeFiles = async () => {
  const body = filesRequest(rows.value, chosen.value, replyTo.value, note.value, drafts.value ? mail.value : null)
  if (!body.items.length) return
  busy.value = true
  problem.value = ''
  made.value = null
  try {
    const response = await api.post('take-home/files/', body, { responseType: 'blob', timeout: 0, hideToast: true })
    const file = fileNameOf(response, body.items.length > 1 || body.mail ? 'Frageboegen.zip' : 'Fragebogen.html')
    downloadBlob(response.data, file)
    made.value = { file, count: body.items.length, drafts: !!body.mail }
    try { window.localStorage.setItem(REPLY_KEY, body.reply_to) } catch {}
    await loadOverview(true)
    chosen.value = []
  } catch (error) {
    const data = error.response?.data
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

const shownRows = computed(() => problemsFirst(result.value?.rows || []))
const total = computed(() => {
  const { files: n = 0, ok = 0, error = 0, skipped = 0 } = result.value?.summary || {}
  if (n < 2) return ''
  const parts = Object.entries({ ok, error, skipped })
    .filter(([, amount]) => amount)
    .map(([key, amount]) => t(`take_home.total_${key}`, amount))
  return t('take_home.total', { n, parts: parts.join(', ') })
})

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
    const response = await api.post('take-home/answers/', answersFormData(files.value, codeText.value, mode.value, dryRun), {
      timeout: 0, headers: { 'Content-Type': 'multipart/form-data' }, hideToast: true
    })
    result.value = response.data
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

onMounted(async () => {
  try {
    events.value = (await api.get('events/')).data
  } catch (error) { reportApiError(error) }
  eventId.value = String(recallStudy(events.value, route.query.event) ?? '')
})
</script>

<style scoped>
.way { list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: var(--space-3); margin: 0 0 var(--space-5);
  padding: 0; }
.way li { display: flex; gap: var(--space-3); align-items: flex-start; padding: var(--space-3); border: 1px solid var(--border);
  border-radius: var(--radius); background: var(--surface); }
.way-number { flex: none; width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; background: var(--accent-subtle);
  color: var(--accent-text); font-weight: var(--fw-semibold); font-size: var(--fs-sm); }
.way strong { display: block; }
.way small { color: var(--text-muted); font-size: var(--fs-sm); line-height: 1.4; display: block; margin-top: 2px; }
.block { margin-bottom: var(--space-4); }
.block-title { margin-top: 0; }
.content-box { display: grid; gap: 4px; padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius);
  background: var(--surface-2); font-size: var(--fs-sm); margin-bottom: var(--space-3); line-height: 1.5; }
.table-wrap { max-height: 46vh; overflow: auto; border: 1px solid var(--border); border-radius: var(--radius); }
.check-cell { width: 44px; text-align: center; }
.check-cell input { width: 18px; height: 18px; }
.row-label { font-weight: var(--fw-semibold); cursor: pointer; }
tr.is-off td { color: var(--text-muted); }
tr.is-off .row-label { font-weight: normal; cursor: default; }
.state { display: inline-block; padding: 1px 10px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface-2);
  font-size: var(--fs-sm); }
.state-answered { border-color: var(--success); color: var(--success-text); background: var(--success-subtle); }
.state-waiting { border-color: var(--warning-border, var(--border)); color: var(--warning-text); background: var(--warning-subtle); }
.state-date { color: var(--text-muted); font-size: var(--fs-xs); margin-left: var(--space-2); }
.options { margin-top: var(--space-4); }
.action-line { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; margin-top: var(--space-3); }
.btn-link { background: none; border: none; padding: 0; color: var(--accent-text); text-decoration: underline; cursor: pointer; font: inherit;
  font-size: var(--fs-sm); }
.code-box { margin-top: var(--space-3); }
.code { font-family: var(--font-mono, ui-monospace, Consolas, monospace); font-size: var(--fs-sm); }
.made { padding: var(--space-3) var(--space-4); margin-top: var(--space-3); }
.made ol { margin: var(--space-2) 0 0; padding-left: 1.3em; line-height: 1.5; }
.result { margin-top: var(--space-4); border-top: 1px solid var(--border); padding-top: var(--space-3); }
.result-title { margin: 0 0 var(--space-2); font-size: var(--fs-md); }
.answers { list-style: none; margin: 0 0 var(--space-3); padding: 0; display: grid; gap: var(--space-2); }
.drafts-note { margin: var(--space-2) 0 0; }
.total { margin: 0 0 var(--space-2); font-weight: var(--fw-semibold); }
.checkbox-line { display: flex; align-items: center; gap: var(--space-2); font-weight: normal; margin-top: var(--space-2); }
.limits ul { margin: 0; padding-left: 1.2em; color: var(--text-2); font-size: var(--fs-sm); line-height: 1.6; }
</style>
