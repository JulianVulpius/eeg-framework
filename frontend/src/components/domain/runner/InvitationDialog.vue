<template>
  <BaseModal :is-open="!!sessionId" :title="$t('invitation.dialog_title')" :confirm-discard="false" @close="$emit('close')">
    <p v-if="!state" class="hint">{{ $t('common.loading') }}</p>
    <template v-else>
      <p v-if="!state.reachable" class="note" role="alert" data-testid="invitation-unreachable">{{ $t('invitation.not_reachable') }}</p>
      <p v-if="state.done" class="hint">{{ $t('invitation.dialog_done') }}</p>
      <template v-else-if="state.exists && !state.ended">
        <div class="ticket" data-testid="invitation-ticket">
          <span v-if="state.addresses.length" class="qr" v-html="qrSvg(state.addresses[0], { scale: 5, margin: 3 })"></span>
          <div class="ticket-text">
            <p class="m-0">{{ $t('invitation.dialog_hint') }}</p>
            <code class="code" data-testid="invitation-code">{{ state.code }}</code>
            <small v-for="address in state.addresses" :key="address" class="address">{{ address }}</small>
            <small>{{ $t('invitation.valid_until', { date: formatDate(state.valid_until) }) }}</small>
            <small v-if="state.first_used_at">{{ $t('invitation.opened', { date: formatDate(state.first_used_at) }) }}</small>
          </div>
        </div>
        <div class="line">
          <button v-if="state.addresses.length" type="button" class="btn-secondary btn-sm" @click="copy">{{ $t('invitation.copy') }}</button>
          <button v-if="state.addresses.length" type="button" class="btn-secondary btn-sm" @click="print">
            <AppIcon name="printer" /> {{ $t('invitation.print') }}
          </button>
          <button type="button" class="btn-secondary btn-sm" :disabled="busy" @click="withdraw">{{ $t('invitation.withdraw') }}</button>
        </div>
      </template>
      <template v-else>
        <p v-if="state.ended" class="hint">{{ $t('invitation.dialog_ended') }}</p>
        <p v-else class="hint">{{ $t('invitation.dialog_new') }}</p>
        <div class="form-group">
          <label for="invitation-days">{{ $t('invitation.days') }}</label>
          <select id="invitation-days" v-model.number="days" class="form-control narrow">
            <option v-for="day in INVITATION_DAYS" :key="day" :value="day">{{ $t('invitation.days_n', day) }}</option>
          </select>
        </div>
        <button type="button" class="btn-primary" :disabled="busy" data-testid="invitation-create" @click="create()">
          {{ $t('invitation.create') }}
        </button>
      </template>
      <BaseInputError :message="problem" />
    </template>
    <template #actions>
      <button type="button" class="btn-primary" @click="$emit('close')">{{ $t('actions.close') }}</button>
    </template>
  </BaseModal>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import { useFormatters } from '@/composables/useFormatters'
import { useToast } from '@/composables/useToast'
import api, { apiErrorMessage } from '@/services/api'
import { printPage } from '@/utils/files/accessSheet'
import { copyText } from '@/utils/files/clipboard'
import { INVITATION_DAYS, invitationSheetHtml } from '@/utils/participants/invitation'
import { qrSvg } from '@/utils/files/qrcode'

const props = defineProps({
  sessionId: { type: [Number, String], default: null },
  study: { type: String, default: '' },
  createNow: { type: Boolean, default: false }
})
defineEmits(['close'])

const { t, locale } = useI18n()
const { formatDate } = useFormatters()
const { showToast } = useToast()
const state = ref(null)
const days = ref(14)
const busy = ref(false)
const problem = ref('')

const url = () => `sessions/${props.sessionId}/invitation/`
const attempt = async (work) => {
  busy.value = true
  problem.value = ''
  try {
    state.value = (await work()).data
  } catch (error) {
    if (!state.value) state.value = { exists: false, reachable: true }
    problem.value = [].concat(error.response?.data?.detail || []).join(' ') || apiErrorMessage(error, t('errors.save_failed'))
  } finally {
    busy.value = false
  }
}
const create = () => attempt(() => api.post(url(), { days: days.value }, { hideToast: true }))
const withdraw = () => attempt(() => api.post(url(), { withdraw: true }, { hideToast: true }))

watch(() => props.sessionId, async (id) => {
  state.value = null
  if (!id) return
  await attempt(() => api.get(url()))
  if (props.createNow && state.value && !state.value.done && (!state.value.exists || state.value.ended)) await create()
}, { immediate: true })

const copy = async () => {
  const ok = await copyText(state.value.addresses[0])
  showToast(ok ? t('lab_network.copied') : state.value.addresses[0], ok ? 'success' : 'info')
}
const print = () => printPage(invitationSheetHtml(state.value, {
  title: t('invitation.sheet_title'), study: props.study,
  steps: [t('invitation.sheet_step_wifi'), t('invitation.sheet_step_scan'), t('invitation.sheet_step_code')],
  until: t('invitation.valid_until', { date: formatDate(state.value.valid_until) })
}, locale.value))
</script>

<style scoped>
.ticket { display: flex; gap: var(--space-4); align-items: flex-start; flex-wrap: wrap; margin-bottom: var(--space-3); }
.ticket-text { display: grid; gap: var(--space-2); flex: 1 1 14rem; }
.ticket-text small { color: var(--text-2); }
.qr { padding: var(--space-1); background: #fff; border: 1px solid var(--border); border-radius: var(--radius); display: inline-flex; }
.code { font-size: var(--fs-xl); letter-spacing: 0.1em; font-weight: var(--fw-bold); }
.address { word-break: break-all; }
.line { display: flex; gap: var(--space-2); flex-wrap: wrap; }
.hint { color: var(--text-2); font-size: var(--fs-sm); }
.note { background: var(--warning-subtle); color: var(--warning-text); padding: 8px 12px; border-radius: var(--radius); font-size: var(--fs-sm); }
.narrow { max-width: 14rem; }
</style>
