<template>
  <AuthCard :title="title" :subtitle="subtitle">
    <p v-if="loading" class="hint">{{ $t('common.loading') }}</p>

    <template v-else-if="state === 'other'">
      <p>{{ $t('invitation.other_account', { name: auth.user.value.display_name }) }}</p>
      <BaseInputError :message="problem" />
      <button type="button" class="btn-primary btn-block" :disabled="busy" data-testid="join-anyway" @click="redeem">
        {{ $t('invitation.switch') }}
      </button>
      <p class="footer-links"><router-link to="/">{{ $t('actions.cancel') }}</router-link></p>
    </template>

    <EnrolmentPanel
      v-else-if="state === 'enrol'" :key="link.code + link.token" :code="link.code" :token="link.token" :enrolment="link.enrolment"
      @step="step = $event" @accepted="accepted" @restart="nextPerson"
    />

    <template v-else-if="state === 'ready'">
      <dl class="facts">
        <dt>{{ $t('my_data.study') }}</dt><dd>{{ invitation.study }}</dd>
        <dt>{{ $t('my_data.appointment') }}</dt><dd>{{ $t('my_data.appointment_n', { n: invitation.appointment }) }}</dd>
      </dl>
      <EnrolmentCode :identifier="identifier" />
      <p class="hint">{{ $t(identifier ? 'enrolment.ready_hint' : 'invitation.ready_hint') }}</p>
      <router-link
        :to="{ path: '/my-data/fill', query: { sessionId: invitation.session } }" class="btn-primary btn-block no-underline"
        data-testid="join-start"
      >{{ $t('invitation.start') }}</router-link>
    </template>

    <template v-else-if="state === 'done' || state === 'ended'">
      <p class="hint" data-testid="join-closed">{{ $t(state === 'done' ? 'invitation.done_hint' : 'invitation.ended_hint') }}</p>
      <p v-if="lastLink" class="footer-links">
        <button type="button" class="btn-link" data-testid="join-next" @click="nextPerson">{{ $t('enrolment.other_person') }}</button>
      </p>
    </template>

    <form v-else novalidate @submit.prevent="redeem">
      <div class="form-group">
        <label for="join-code">{{ $t('invitation.code') }}</label>
        <input
          id="join-code" ref="codeInput" :value="code" class="form-control code" autocomplete="off" autocapitalize="characters"
          spellcheck="false" maxlength="14" placeholder="ABCDE-FGHJK" @input="code = shownCode($event.target.value)"
        />
      </div>
      <BaseInputError :message="problem" />
      <button type="submit" class="btn-primary btn-block" :disabled="busy || !codeComplete(code)">{{ $t('actions.continue') }}</button>
      <p class="footer-links"><router-link :to="{ name: 'login' }">{{ $t('invitation.with_account') }}</router-link></p>
    </form>
  </AuthCard>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import AuthCard from '@/components/accounts/AuthCard.vue'
import EnrolmentCode from '@/components/accounts/EnrolmentCode.vue'
import EnrolmentPanel from '@/components/accounts/EnrolmentPanel.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import { useAuth } from '@/composables/useAuth'
import { apiErrorMessage } from '@/services/api'
import { keepEnrolment, recallEnrolment, sameCode } from '@/utils/participants/enrolment'
import { codeComplete, shownCode } from '@/utils/participants/invitation'

const { t } = useI18n()
const route = useRoute()
const auth = useAuth()
const code = ref(shownCode(route.params.code))
const codeInput = ref(null)
const loading = ref(true)
const busy = ref(false)
const problem = ref('')
const closed = ref('')
const link = ref(null)
const step = ref('form')
const identifier = ref('')
const lastLink = ref(recallEnrolment()?.code || '')

const invitation = computed(() => auth.user.value?.invitation || null)
const state = computed(() => {
  if (closed.value) return closed.value
  if (link.value) return 'enrol'
  if (auth.isInvited.value) return invitation.value ? 'ready' : 'ended'
  return auth.isLoggedIn.value && codeComplete(code.value) ? 'other' : 'ask'
})
const title = computed(() => t(state.value === 'enrol' ? `enrolment.title_${step.value}` : `invitation.title_${state.value}`))
const subtitle = computed(() => (state.value === 'ask' ? t('invitation.ask_hint') : ''))

const settle = async () => {
  if (!auth.isInvited.value) return
  if (invitation.value && !invitation.value.done) return
  closed.value = invitation.value ? 'done' : 'ended'
  await auth.logout()
}

const redeem = async () => {
  problem.value = ''
  busy.value = true
  try {
    const answer = await auth.join(code.value)
    if (answer?.enrolment) link.value = { code: code.value, token: '', enrolment: answer.enrolment }
    else await settle()
  } catch (error) {
    const kind = error.response?.data?.error_code
    if (kind === 'INVITATION_DONE') closed.value = 'done'
    else if (kind === 'INVITATION_ENDED') closed.value = 'ended'
    else problem.value = error.response ? apiErrorMessage(error) : t('auth.server_unreachable')
  } finally {
    busy.value = false
  }
}

const accepted = async (answer) => {
  identifier.value = answer.identifier
  code.value = answer.code
  link.value = null
  if (!auth.isLoggedIn.value || auth.isInvited.value) await redeem()
}

const nextPerson = async () => {
  const next = link.value?.code || lastLink.value
  if (auth.isInvited.value) await auth.logout()
  keepEnrolment(next)
  step.value = 'form'
  link.value = null
  closed.value = ''
  identifier.value = ''
  lastLink.value = next
  code.value = shownCode(next)
  await redeem()
}

onMounted(async () => {
  try { await auth.refresh() } catch { problem.value = t('auth.server_unreachable') }
  const saved = recallEnrolment()
  if (saved?.token && sameCode(saved.code, code.value)) link.value = { ...saved, enrolment: null }
  else if (codeComplete(code.value) && !(auth.isLoggedIn.value && !auth.isInvited.value)) await redeem()
  else await settle()
  loading.value = false
  await nextTick()
  codeInput.value?.focus()
})
</script>

<style scoped>
.btn-block { width: 100%; justify-content: center; margin-top: var(--space-3); display: flex; }
.code { font-family: Consolas, 'Courier New', monospace; font-size: var(--fs-lg); letter-spacing: 0.1em; text-transform: uppercase; }
.hint { font-size: var(--fs-sm); color: var(--text-2); }
.facts { display: grid; grid-template-columns: max-content 1fr; gap: 6px var(--space-4); margin: 0 0 var(--space-3); }
.facts dt { color: var(--text-2); font-size: var(--fs-sm); }
.facts dd { margin: 0; font-weight: var(--fw-semibold); }
.footer-links { margin: var(--space-4) 0 0; text-align: center; font-size: var(--fs-sm); }
</style>
