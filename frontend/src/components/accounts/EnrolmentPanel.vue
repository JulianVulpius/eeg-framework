<template>
  <form v-if="step === 'form'" ref="form" novalidate data-testid="enrol-form" @submit.prevent="send">
    <dl class="facts"><dt>{{ $t('my_data.study') }}</dt><dd>{{ enrolment.study }}</dd></dl>
    <p class="consent" tabindex="0" data-testid="enrol-text">{{ enrolment.consent_text }}</p>

    <div v-for="name in enrolment.fields" :key="name" class="form-group">
      <label :for="`enrol-${name}`">{{ $t(`master_data.${name}`) }}{{ name === 'gender' ? '' : ' *' }}</label>
      <select v-if="name === 'gender'" :id="`enrol-${name}`" v-model="details.gender" class="form-control">
        <option value="">{{ $t('enrolment.not_said') }}</option>
        <option value="F">{{ $t('master_data.gender_female') }}</option>
        <option value="M">{{ $t('master_data.gender_male') }}</option>
        <option value="O">{{ $t('master_data.gender_other') }}</option>
      </select>
      <DateInput
        v-else-if="name === 'birthday'" :id="`enrol-${name}`" v-model="details.birthday" keep-text
        :autocomplete="AUTOCOMPLETE.birthday" :class="{ 'input-invalid': errors.birthday }"
      />
      <input
        v-else :id="`enrol-${name}`" v-model="details[name]" class="form-control" type="text"
        :autocomplete="AUTOCOMPLETE[name]" maxlength="150" :class="{ 'input-invalid': errors[name] }"
      />
      <BaseInputError :message="errors[name]" />
    </div>

    <label class="agree"><input v-model="consent" type="checkbox" data-testid="enrol-consent" /> <span>{{ $t('enrolment.agree') }}</span></label>
    <BaseInputError :message="errors.consent || problem" />
    <button type="submit" class="btn-primary btn-block" :disabled="busy || !consent">{{ $t('enrolment.send') }}</button>
  </form>

  <div v-else-if="step === 'waiting'" class="waiting" role="status" data-testid="enrol-waiting">
    <p>{{ $t('enrolment.your_number') }}</p>
    <strong class="number" data-testid="enrol-number">{{ status.number }}</strong>
    <p class="hint">{{ $t('enrolment.wait_hint') }}</p>
    <p v-if="offline" class="hint" role="alert">{{ $t('enrolment.offline') }}</p>
    <p class="footer-links"><button type="button" class="btn-link" @click="$emit('restart')">{{ $t('enrolment.other_person') }}</button></p>
  </div>

  <div v-else data-testid="enrol-end">
    <p v-if="step === 'gone'">{{ $t('enrolment.gone') }}</p>
    <template v-else>
      <p>{{ $t('enrolment.accepted_no_form') }}</p>
      <EnrolmentCode :identifier="status.identifier" />
    </template>
    <p class="footer-links"><button type="button" class="btn-link" @click="$emit('restart')">{{ $t('enrolment.other_person') }}</button></p>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import EnrolmentCode from '@/components/accounts/EnrolmentCode.vue'
import DateInput from '@/components/ui/DateInput.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import api, { apiErrorMessage } from '@/services/api'
import { forgetErrorsOnEdit } from '@/composables/useCrud'
import { POLL_PHONE, keepEnrolment } from '@/utils/participants/enrolment'
import { focusFirstInvalid } from '@/utils/ui/firstInvalid'

const props = defineProps({
  code: { type: String, required: true },
  token: { type: String, default: '' },
  enrolment: { type: Object, default: null }
})
const emit = defineEmits(['accepted', 'restart', 'step'])

const AUTOCOMPLETE = { firstname: 'given-name', lastname: 'family-name', birthday: 'bday' }
const QUIET = { authRequest: true, hideToast: true, silentErrors: true }
const { t } = useI18n()
const mine = ref(props.token)
const status = ref({ state: props.token ? 'waiting' : 'form' })
const details = reactive({ firstname: '', lastname: '', birthday: '', gender: '' })
const consent = ref(false)
const form = ref(null)
const errors = ref({})
forgetErrorsOnEdit(errors, details)
const problem = ref('')
const busy = ref(false)
const offline = ref(false)
let timer = null
let left = false

const step = computed(() => status.value.state)

const show = (next) => {
  status.value = next
  emit('step', next.state)
}

const send = async () => {
  problem.value = ''
  errors.value = Object.fromEntries(props.enrolment.fields
    .filter(name => name !== 'gender' && !details[name].trim()).map(name => [name, t('errors.required_field')]))
  if (Object.keys(errors.value).length) return focusFirstInvalid(form.value)
  busy.value = true
  try {
    const asked = Object.fromEntries(props.enrolment.fields.map(name => [name, details[name]]))
    const { data } = await api.post('auth/enrol/', { code: props.code, consent: consent.value, ...asked }, QUIET)
    mine.value = data.token
    keepEnrolment(props.code, data.token)
    show({ state: 'waiting', number: data.number })
    plan()
  } catch (error) {
    const answer = error.response?.data || {}
    errors.value = Object.fromEntries(
      Object.entries(answer)
        .filter(([, value]) => Array.isArray(value))
        .map(([name, value]) => [name, value.join(' ')])
    )
    if (!Object.keys(errors.value).length) problem.value = error.response ? apiErrorMessage(error) : t('auth.server_unreachable')
  } finally {
    busy.value = false
  }
}

const look = async () => {
  clearTimeout(timer)
  try {
    const { data } = await api.post('auth/enrol/status/', { token: mine.value }, QUIET)
    if (left) return
    offline.value = false
    show(data)
    if (data.state === 'accepted' && data.code) return emit('accepted', data)
    if (data.state !== 'waiting') return
  } catch {
    offline.value = true
  }
  plan()
}
const plan = () => { if (!left) timer = setTimeout(look, POLL_PHONE) }
const wake = () => { if (!document.hidden && step.value === 'waiting' && mine.value) look() }

onMounted(() => {
  emit('step', step.value)
  document.addEventListener('visibilitychange', wake)
  if (mine.value) look()
})
onBeforeUnmount(() => {
  left = true
  clearTimeout(timer)
  document.removeEventListener('visibilitychange', wake)
})
</script>

<style scoped>
.btn-block { width: 100%; justify-content: center; margin-top: var(--space-3); display: flex; }
.facts { display: grid; grid-template-columns: max-content 1fr; gap: 6px var(--space-4); margin: 0 0 var(--space-3); }
.facts dt { color: var(--text-2); font-size: var(--fs-sm); }
.facts dd { margin: 0; font-weight: var(--fw-semibold); }
.consent { white-space: pre-wrap; overflow-wrap: anywhere; max-height: 45vh; overflow: auto; padding: var(--space-3); margin: 0 0 var(--space-4);
  background: var(--surface-2); border: 1px solid var(--border); border-radius: var(--radius); font-size: var(--fs-sm); line-height: 1.5; }
.agree { display: flex; gap: var(--space-2); align-items: flex-start; font-weight: var(--fw-semibold); cursor: pointer; }
.agree input { margin-top: 4px; }
.waiting { text-align: center; }
.waiting p { margin: 0 0 var(--space-2); }
.number { display: block; font-size: 72px; line-height: 1.1; color: var(--accent); }
.hint { font-size: var(--fs-sm); color: var(--text-2); }
.footer-links { margin: var(--space-4) 0 0; text-align: center; font-size: var(--fs-sm); }
</style>
