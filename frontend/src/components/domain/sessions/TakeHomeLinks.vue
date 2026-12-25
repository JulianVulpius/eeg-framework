<template>
  <div class="link-box" data-testid="take-home-links">
    <p class="m-0">{{ $t('take_home.links_intro') }}</p>
    <p v-if="labOnly" class="note note-warning m-0" data-testid="links-lab">{{ $t('take_home.links_lab') }}</p>
    <div class="line">
      <label for="take-home-days">{{ $t('invitation.days') }}</label>
      <select id="take-home-days" v-model.number="days" class="form-control narrow">
        <option v-for="day in INVITATION_DAYS" :key="day" :value="day">{{ $t('invitation.days_n', day) }}</option>
      </select>
      <button type="button" class="btn-primary" :disabled="!items.length || busy" data-testid="links-make" @click="make">
        {{ $t('take_home.links_make', { n: items.length }) }}
      </button>
    </div>
    <p v-if="problem" class="note note-danger m-0" role="alert">{{ problem }}</p>
    <div v-if="made" class="note note-success made" role="status" data-testid="links-made">
      <strong v-if="made.rows.length">{{ $t('take_home.links_made', { n: made.rows.length, file: fileName }, made.rows.length) }}</strong>
      <p v-if="made.left_out.length" class="m-0">{{ $t('take_home.links_left_out', { names: leftOut }) }}</p>
      <template v-if="made.rows.length">
        <p class="m-0">{{ $t('take_home.links_secret') }}</p>
        <div class="line">
          <button type="button" class="btn-secondary btn-sm" @click="table"><AppIcon name="download" /> {{ $t('take_home.links_table') }}</button>
          <button type="button" class="btn-secondary btn-sm" @click="print"><AppIcon name="printer" /> {{ $t('take_home.links_print') }}</button>
          <button type="button" class="btn-link" :aria-expanded="showMail ? 'true' : 'false'" @click="showMail = !showMail">
            {{ $t('take_home.mail_toggle') }}
          </button>
        </div>
        <TakeHomeMail v-if="showMail" kind="link" :study="study" :appointment="appointment" />
      </template>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import TakeHomeMail from '@/components/domain/sessions/TakeHomeMail.vue'
import { useFormatters } from '@/composables/useFormatters'
import api, { reportApiError } from '@/services/api'
import { printPage } from '@/utils/files/accessSheet'
import { csvText } from '@/utils/files/csv'
import { downloadText } from '@/utils/files/files'
import { INVITATION_DAYS, invitationSheetsHtml } from '@/utils/participants/invitation'
import { problemText } from '@/utils/participants/takeHome'

const props = defineProps({
  study: { type: String, required: true },
  appointment: { type: Number, required: true },
  items: { type: Array, required: true },
  labOnly: { type: Boolean, default: false }
})
const emit = defineEmits(['made'])

const { t, te, locale } = useI18n()
const { formatDate } = useFormatters()
const days = ref(14)
const busy = ref(false)
const problem = ref('')
const made = ref(null)
const showMail = ref(false)
const fileName = computed(() => `Einladungen_Termin${props.appointment}.csv`)
const leftOut = computed(() => made.value.left_out.map(row => `${row.identifier} (${t(`take_home.links_reason_${row.reason}`)})`).join(', '))

const table = () => downloadText(csvText([
  [t('take_home.subject'), t('take_home.links_column_link'), t('take_home.links_column_code'), t('take_home.links_column_until')],
  ...made.value.rows.map(row => [row.identifier, row.addresses[0] || '', row.code, formatDate(row.valid_until)])
]), fileName.value, 'text/csv')

const make = async () => {
  busy.value = true
  problem.value = ''
  made.value = null
  try {
    made.value = (await api.post('take-home/links/', { items: props.items, days: days.value }, { hideToast: true, timeout: 0 })).data
    if (made.value.rows.length) table()
    emit('made')
  } catch (error) {
    const data = error.response?.data
    if (data?.error_code === 'TAKE_HOME') problem.value = problemText(data, t, te)
    else reportApiError(error)
  } finally {
    busy.value = false
  }
}

const print = () => printPage(invitationSheetsHtml(made.value.rows, {
  title: t('invitation.sheet_title'), study: props.study,
  who: (row) => t('take_home.links_sheet_who', { id: row.identifier }),
  steps: [...(made.value.lab_network ? [t('invitation.sheet_step_wifi')] : []), t('take_home.links_sheet_open'), t('invitation.sheet_step_code')],
  until: (row) => t('invitation.valid_until', { date: formatDate(row.valid_until) })
}, locale.value))
</script>

<style scoped>
.link-box { display: grid; gap: var(--space-3); margin-top: var(--space-3); padding: var(--space-3) var(--space-4); border: 1px solid var(--border);
  border-radius: var(--radius); background: var(--surface-2); }
.line { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; }
.narrow { width: auto; min-width: 8rem; }
.made { display: grid; gap: var(--space-2); padding: var(--space-3) var(--space-4); }
</style>
