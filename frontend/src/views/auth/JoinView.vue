<template>
  <AuthCard :title="title" :subtitle="subtitle">
    <p v-if="loading" class="hint">{{ $t('common.loading') }}</p>

    <template v-else-if="state === 'other'">
      <p>{{ $t('invitation.other_account', { name: auth.user.value.display_name }) }}</p>
      <BaseInputError :message="problem" />
      <button type="button" class="btn-primary btn-block" :disabled="busy" data-testid="join-anyway" @click="redeem">{{ $t('invitation.switch') }}</button>
      <p class="footer-links"><router-link to="/">{{ $t('actions.cancel') }}</router-link></p>
    </template>

    <template v-else-if="state === 'ready'">
      <dl class="facts">
        <dt>{{ $t('my_data.study') }}</dt><dd>{{ invitation.study }}</dd>
        <dt>{{ $t('my_data.appointment') }}</dt><dd>{{ $t('my_data.appointment_n', { n: invitation.appointment }) }}</dd>
      </dl>
      <p class="hint">{{ $t('invitation.ready_hint') }}</p>
      <router-link
        :to="{ path: '/my-data/fill', query: { sessionId: invitation.session } }" class="btn-primary btn-block no-underline"
        data-testid="join-start"
      >{{ $t('invitation.start') }}</router-link>
    </template>

    <template v-else-if="state === 'done' || state === 'ended'">
      <p class="hint" data-testid="join-closed">{{ $t(state === 'done' ? 'invitation.done_hint' : 'invitation.ended_hint') }}</p>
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
import AuthCard from '@/components/auth/AuthCard.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import { useAuth } from '@/composables/useAuth'
import { apiErrorMessage } from '@/services/api'
import { codeComplete, shownCode } from '@/utils/invitation'

const { t } = useI18n()
const route = useRoute()
const auth = useAuth()
const code = ref(shownCode(route.params.code))
const codeInput = ref(null)
const loading = ref(true)
const busy = ref(false)
const problem = ref('')
const closed = ref('')

const invitation = computed(() => auth.user.value?.invitation || null)
const state = computed(() => {
  if (closed.value) return closed.value
  if (auth.isInvited.value) return invitation.value ? 'ready' : 'ended'
  return auth.isLoggedIn.value && codeComplete(code.value) ? 'other' : 'ask'
})
const title = computed(() => t(`invitation.title_${state.value}`))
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
    await auth.join(code.value)
    await settle()
  } catch (error) {
    const kind = error.response?.data?.error_code
    if (kind === 'INVITATION_DONE') closed.value = 'done'
    else if (kind === 'INVITATION_ENDED') closed.value = 'ended'
    else problem.value = error.response ? apiErrorMessage(error) : t('auth.server_unreachable')
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  try { await auth.refresh() } catch { problem.value = t('auth.server_unreachable') }
  if (codeComplete(code.value) && !(auth.isLoggedIn.value && !auth.isInvited.value)) await redeem()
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
