<template>
  <section v-if="open && data" class="enrolment" aria-labelledby="enrolment-title" data-testid="enrolment-card">
    <header class="head">
      <h4 id="enrolment-title">{{ $t('enrolment.team_title') }}</h4>
      <span class="line">
        <button v-if="mayLink" type="button" :class="[active.length ? 'btn-secondary' : 'btn-primary', 'btn-sm']" data-testid="enrolment-new"
                @click="startForm">
          {{ $t('enrolment.new_link') }}
        </button>
        <button v-if="!active.length && !data.waiting.length" type="button" class="btn-link" @click="$emit('update:open', false)">
          {{ $t('enrolment.hide') }}
        </button>
      </span>
    </header>
    <p class="hint">{{ $t('enrolment.team_intro') }}</p>
    <p v-if="!data.reachable" class="note" role="alert">{{ $t('invitation.not_reachable') }}</p>

    <div v-for="link in active" :key="link.id" class="ticket" data-testid="enrolment-link">
      <span v-if="link.addresses.length" class="qr" v-html="qrSvg(link.addresses[0], { scale: 5, margin: 3 })"></span>
      <div class="ticket-text">
        <span v-if="link.addresses.length">{{ $t('enrolment.scan') }}</span>
        <code class="code" data-testid="enrolment-code">{{ link.code }}</code>
        <small v-for="address in link.addresses" :key="address" class="address">{{ address }}</small>
        <small>
          {{ $t('enrolment.group_fixed',
            { name: link.group ? link.group_name : $t('enrolment.group_later') }) }} · {{ $t('invitation.valid_until',
              { date: formatDate(link.valid_until) }) }}
        </small>
        <div class="line">
          <button v-if="link.addresses.length" type="button" class="btn-secondary btn-sm" @click="copy(link)">{{ $t('invitation.copy') }}</button>
          <button v-if="link.addresses.length" type="button" class="btn-secondary btn-sm" @click="print(link)">
            <AppIcon name="printer" /> {{ $t('invitation.print') }}
          </button>
          <button v-if="mayLink" type="button" class="btn-secondary btn-sm" :disabled="busy" data-testid="enrolment-end" @click="end(link)">
            {{ $t('enrolment.end') }}
          </button>
        </div>
      </div>
    </div>

    <template v-if="active.length || data.waiting.length">
      <div class="head">
        <h5 aria-live="polite">{{ $t('enrolment.waiting', { n: data.waiting.length }) }}</h5>
        <button
          v-if="mayAccept && data.waiting.length > 1" type="button" class="btn-primary btn-sm" :disabled="busy || groupMissing"
          data-testid="enrolment-accept-all" @click="accept(data.waiting)"
        >{{ $t('enrolment.accept_all') }}</button>
      </div>
      <p v-if="!data.waiting.length" class="hint">{{ $t('enrolment.nobody') }}</p>
      <template v-else>
        <p v-if="data.names_hidden" class="hint">{{ $t('enrolment.names_hidden') }}</p>
        <div v-if="mayAccept" class="line fields">
          <label>{{ $t('enrolment.next_identifier') }}
            <input v-model="identifier" class="form-control" maxlength="100" data-testid="enrolment-identifier" @input="typed = true" />
          </label>
          <label v-if="asksGroup">{{ $t('enrolment.group_for_all') }}
            <select v-model="group" class="form-control" data-testid="enrolment-group">
              <option value="">{{ $t('enrolment.group_choose') }}</option>
              <option v-for="item in eventGroups" :key="item.id" :value="item.id">{{ item.name }}</option>
              <option value="none">{{ $t('enrolment.group_none') }}</option>
            </select>
          </label>
        </div>
        <BaseInputError :message="problem" />
        <table class="data-table">
          <thead>
            <tr>
              <th>
                {{ $t('enrolment.number') }}
              </th><th>{{ $t('enrolment.person') }}</th><th>{{ $t('enrolment.since') }}</th>
              <th class="actions-column">{{ $t('actions.actions') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in data.waiting" :key="row.id" :data-number="row.number">
              <td><strong class="number">{{ row.number }}</strong></td>
              <td>{{ describe(row) }}</td>
              <td>{{ formatDate(row.consented_at) }}</td>
              <td class="actions-cell">
                <span v-if="mayAccept" class="line buttons">
                  <button type="button" class="btn-primary btn-sm" :disabled="busy || (needsGroup(row) && !group)" @click="accept([row])">
                    {{ $t('enrolment.accept') }}
                  </button>
                  <button type="button" class="btn-secondary btn-sm" :disabled="busy" @click="decline(row)">{{ $t('enrolment.decline') }}</button>
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </template>
    </template>

    <details v-if="data.accepted.length" class="accepted" data-testid="enrolment-accepted">
      <summary>{{ $t('enrolment.accepted_list', { n: data.accepted.length }) }}</summary>
      <table class="data-table">
        <thead>
          <tr>
            <th>
              {{ $t('enrolment.number') }}
            </th><th>{{ $t('views.events.subject_identifier') }}</th><th>{{ $t('enrolment.since') }}</th><th>{{ $t('enrolment.consent_text') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in data.accepted" :key="row.id">
            <td>{{ row.number }}</td><td><strong>{{ row.identifier }}</strong></td><td>{{ formatDate(row.consented_at) }}</td>
            <td>
              <button type="button" class="btn-link" @click="shownText = linkOf(row)?.consent_text || ''">{{ $t('enrolment.show_consent') }}</button>
            </td>
          </tr>
        </tbody>
      </table>
    </details>

    <BaseModal :isOpen="!!shownText" :title="$t('enrolment.consent_text')" :confirm-discard="false" @close="shownText = ''">
      <p class="consent">{{ shownText }}</p>
    </BaseModal>

    <BaseModal :isOpen="formOpen" :title="`${$t('enrolment.team_title')}: ${$t('enrolment.new_link')}`" @close="formOpen = false">
      <form id="enrolment-form" @submit.prevent="create">
        <div v-if="eventGroups.length > 1" class="form-group">
          <label for="enrolment-form-group">{{ $t('enrolment.group') }}</label>
          <select id="enrolment-form-group" v-model="form.group" class="form-control">
            <option :value="null">{{ $t('enrolment.group_later') }}</option>
            <option v-for="item in eventGroups" :key="item.id" :value="item.id">{{ item.name }}</option>
          </select>
        </div>
        <fieldset class="form-group asked">
          <legend>{{ $t('enrolment.fields') }}</legend>
          <label v-for="name in ENROLMENT_FIELDS" :key="name">
            <input v-model="form.fields" type="checkbox" :value="name" /> {{ $t(`master_data.${name}`) }}
          </label>
          <small class="hint">{{ $t('enrolment.fields_hint') }}</small>
        </fieldset>
        <div class="form-group">
          <label for="enrolment-text">{{ $t('enrolment.consent_text') }} *</label>
          <textarea id="enrolment-text" v-model="form.consent_text" class="form-control" rows="9" maxlength="20000"></textarea>
          <small class="hint">{{ $t('enrolment.consent_text_hint') }}</small>
        </div>
        <div class="form-group">
          <label for="enrolment-days">{{ $t('invitation.days') }}</label>
          <select id="enrolment-days" v-model.number="form.days" class="form-control narrow">
            <option v-for="day in INVITATION_DAYS" :key="day" :value="day">{{ $t('invitation.days_n', day) }}</option>
          </select>
        </div>
        <BaseInputError :message="problem" />
      </form>
      <template #actions>
        <button type="button" class="btn-secondary" @click="formOpen = false">{{ $t('actions.cancel') }}</button>
        <button type="submit" form="enrolment-form" class="btn-primary" :disabled="busy || !form.consent_text.trim()"
                data-testid="enrolment-create">
          {{ $t('enrolment.new_link') }}
        </button>
      </template>
    </BaseModal>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useToast } from '@/composables/useToast'
import api, { apiErrorMessage } from '@/services/api'
import { printPage } from '@/utils/files/accessSheet'
import { copyText } from '@/utils/files/clipboard'
import { ENROLMENT_FIELDS, POLL_TEAM, personLine } from '@/utils/participants/enrolment'
import { INVITATION_DAYS, invitationSheetHtml } from '@/utils/participants/invitation'
import { qrSvg } from '@/utils/files/qrcode'

const props = defineProps({
  eventId: { type: [String, Number], required: true },
  eventGroups: { type: Array, default: () => [] },
  open: { type: Boolean, default: false }
})
const emit = defineEmits(['update:open', 'accepted'])

const QUIET = { hideToast: true, silentErrors: true }
const { t, locale } = useI18n()
const { can } = useAuth()
const { formatDate, formatDay } = useFormatters()
const { requireConfirmation } = useGlobalModal()
const { showToast } = useToast()

const data = ref(null)
const busy = ref(false)
const problem = ref('')
const formOpen = ref(false)
const shownText = ref('')
const identifier = ref('')
const typed = ref(false)
const group = ref('')
const form = reactive({ group: null, fields: [], consent_text: '', days: 14 })
let timer = null
let left = false

const scope = computed(() => ({ event: Number(props.eventId) }))
const mayLink = computed(() => can('studies.subjects', 'edit', scope.value))
const mayAccept = computed(() => can('sessions', 'edit', scope.value))
const active = computed(() => (data.value?.links || []).filter(link => !link.ended))
const linkOf = (row) => data.value.links.find(link => link.id === row.link)
const needsGroup = (row) => !linkOf(row)?.group && props.eventGroups.length > 1
const asksGroup = computed(() => data.value.waiting.some(needsGroup))
const groupMissing = computed(() => asksGroup.value && !group.value)

const describe = (row) => [
  personLine(row), row.birthday ? formatDay(row.birthday) : '',
  row.gender ? t(`master_data.gender_${{ M: 'male', F: 'female', O: 'other' }[row.gender]}`) : ''
].filter(Boolean).join(', ') || '-'

const take = (answer) => {
  const before = data.value?.accepted.length ?? null
  data.value = answer
  if (!typed.value) identifier.value = answer.next_identifier
  if (before !== null && answer.accepted.length > before) emit('accepted')
}

const load = async () => {
  clearTimeout(timer)
  try {
    if (!document.hidden && !busy.value) take((await api.get('enrolments/', { params: { event: props.eventId }, ...QUIET })).data)
  } catch {}
  if (!left && (props.open || active.value.length)) timer = setTimeout(load, POLL_TEAM)
}

const change = async (work) => {
  busy.value = true
  problem.value = ''
  try {
    take((await work()).data)
    return true
  } catch (error) {
    problem.value = apiErrorMessage(error, t('errors.save_failed'))
    return false
  } finally {
    busy.value = false
  }
}

const startForm = () => {
  const last = data.value.links[0]
  Object.assign(form, {
    group: last?.group ?? null, fields: [...(last?.fields || [])], consent_text: last?.consent_text || '', days: 14
  })
  problem.value = ''
  formOpen.value = true
}
const create = async () => {
  const only = props.eventGroups.length === 1 ? props.eventGroups[0].id : null
  const ok = await change(() => api.post('enrolments/', { event: props.eventId, ...form, group: form.group ?? only }, QUIET))
  if (ok) formOpen.value = false
}
const end = (link) => requireConfirmation(() => change(() => api.post(`enrolments/${link.id}/end/`, {}, QUIET)), {
  title: t('enrolment.end'), message: t('enrolment.end_confirm'), confirmLabel: t('enrolment.end')
})

const send = (action, rows, extra = {}) => {
  const ids = rows.map(row => row.id)
  return change(() => api.post('registrations/', { action, ids, ...extra }, QUIET))
}

const accept = async (rows) => {
  const extra = typed.value && identifier.value.trim() ? { identifier: identifier.value.trim() } : {}
  const free = rows.filter(needsGroup)
  const fixed = rows.filter(row => !needsGroup(row))
  typed.value = false
  if (fixed.length && !await send('accept', fixed, extra)) { typed.value = !!extra.identifier; return load() }
  const own = fixed.length ? {} : extra
  if (free.length && !await send('accept', free, { ...own, group: group.value === 'none' ? null : group.value })) typed.value = !!own.identifier
}
const decline = (row) => requireConfirmation(() => send('decline', [row]), {
  title: t('enrolment.decline'), message: t('enrolment.decline_confirm', { n: row.number }), confirmLabel: t('enrolment.decline')
})

const copy = async (link) => {
  const ok = await copyText(link.addresses[0])
  showToast(ok ? t('lab_network.copied') : link.addresses[0], ok ? 'success' : 'info')
}
const print = (link) => printPage(invitationSheetHtml(link, {
  title: t('enrolment.sheet_title'), study: data.value.study,
  steps: [t('invitation.sheet_step_wifi'), t('invitation.sheet_step_scan'), t('enrolment.sheet_step_form')],
  until: t('invitation.valid_until', { date: formatDate(link.valid_until) })
}, locale.value))

const wake = () => { if (!document.hidden) load() }

watch(() => props.open, (open) => { if (open) load() })
onMounted(async () => {
  document.addEventListener('visibilitychange', wake)
  await load()
  if (active.value.length || data.value?.waiting.length) emit('update:open', true)
})
onBeforeUnmount(() => {
  left = true
  clearTimeout(timer)
  document.removeEventListener('visibilitychange', wake)
})
</script>

<style scoped>
.enrolment { border: 1px solid var(--border); border-radius: var(--radius); padding: var(--space-4); margin-bottom: var(--space-4);
  background: var(--surface); }
.head { display: flex; justify-content: space-between; align-items: center; gap: var(--space-3); flex-wrap: wrap; margin-bottom: var(--space-2); }
.head h4, .head h5 { margin: 0; }
.head h4 { font-size: var(--fs-md); }
.head h5 { font-size: var(--fs-base); }
.line { display: flex; gap: var(--space-2); flex-wrap: wrap; align-items: center; }
.buttons { flex-wrap: nowrap; }
.fields { margin-bottom: var(--space-3); gap: var(--space-4); }
.fields label { display: grid; gap: 4px; font-size: var(--fs-sm); color: var(--text-2); }
.hint { color: var(--text-2); font-size: var(--fs-sm); margin: 0 0 var(--space-3); }
.note { background: var(--warning-subtle); color: var(--warning-text); padding: 8px 12px; border-radius: var(--radius); font-size: var(--fs-sm); }
.ticket { display: flex; gap: var(--space-4); align-items: flex-start; flex-wrap: wrap; margin-bottom: var(--space-4); }
.ticket-text { display: grid; gap: var(--space-2); flex: 1 1 16rem; }
.ticket-text small { color: var(--text-2); }
.qr { padding: var(--space-1); background: #fff; border: 1px solid var(--border); border-radius: var(--radius); display: inline-flex; }
.code { justify-self: start; font-size: var(--fs-xl); letter-spacing: 0.1em; font-weight: var(--fw-bold); }
.address { word-break: break-all; }
.number { font-size: var(--fs-lg); }
.accepted { margin-top: var(--space-4); }
.accepted summary { cursor: pointer; margin-bottom: var(--space-2); }
.consent { white-space: pre-wrap; overflow-wrap: anywhere; }
.asked { border: 0; padding: 0; margin-inline: 0; display: grid; gap: var(--space-2); }
.asked legend { padding: 0; margin-bottom: var(--space-2); font-size: var(--fs-sm); font-weight: var(--fw-semibold); color: var(--text-2); }
.asked label { display: flex; gap: var(--space-2); align-items: center; font-weight: normal; }
.narrow { max-width: 14rem; }
</style>
