<template>
  <AuthCard
    :title="$t(heading.title)" :subtitle="heading.hint ? $t(heading.hint) : ''"
  >
    <p v-if="ssoProblem && !codeStep" class="notice" role="alert">{{ $t(`sso.${ssoProblem}`) }}</p>
    <p v-else-if="expired && !auth.needsSetup.value && !codeStep" class="notice" role="status">{{ $t('auth.session_expired') }}</p>

    <form v-if="auth.needsSetup.value" @submit.prevent="submitSetup" novalidate>
      <div class="form-row form-columns">
        <div class="form-group">
          <label for="setup-first">{{ $t('auth.first_name') }}</label>
          <input id="setup-first" v-model="setupForm.first_name" class="form-control" autocomplete="given-name" />
        </div>
        <div class="form-group">
          <label for="setup-last">{{ $t('auth.last_name') }}</label>
          <input id="setup-last" v-model="setupForm.last_name" class="form-control" autocomplete="family-name" />
        </div>
      </div>
      <div class="form-group">
        <label for="setup-user">{{ $t('auth.username') }} *</label>
        <input id="setup-user" v-model="setupForm.username" class="form-control" autocomplete="username" required
               aria-describedby="setup-user-hint" />
        <small id="setup-user-hint" class="hint m-0">{{ $t('pw_rules.username', { n: rules.username_min_length }) }}</small>
        <BaseInputError :message="errors.username" />
      </div>
      <div class="form-group">
        <label for="setup-pass">{{ $t('auth.password') }} *</label>
        <PasswordInput id="setup-pass" v-model="setupForm.password" autocomplete="new-password" required />
      </div>
      <div class="form-group">
        <label for="setup-pass2">{{ $t('auth.password_repeat') }} *</label>
        <PasswordInput id="setup-pass2" v-model="setupForm.password2" autocomplete="new-password" required />
        <BaseInputError :message="errors.password" />
      </div>
      <PasswordRules :password="setupForm.password" :repeat="setupForm.password2" :rules="rules" />
      <BaseInputError :message="errors.general" />
      <button type="submit" class="btn-primary btn-block" :disabled="busy">{{ $t('auth.setup_submit') }}</button>
    </form>

    <form v-else-if="codeStep" novalidate @submit.prevent="submitCode">
      <div class="form-group">
        <label for="login-code">{{ $t('two_factor.code') }}</label>
        <input id="login-code" ref="codeInput" v-model="code" class="form-control login-code" autocomplete="one-time-code" maxlength="12"
               spellcheck="false" />
      </div>
      <BaseInputError :message="errors.general" />
      <button type="submit" class="btn-primary btn-block" :disabled="busy || code.trim().length < 6">{{ $t('auth.login_submit') }}</button>
      <p class="hint forgot">{{ $t('two_factor.lost_hint') }}</p>
      <p class="other-ways"><button type="button" class="btn-link" @click="backToPassword">{{ $t('actions.back') }}</button></p>
    </form>

    <form v-else @submit.prevent="submitLogin" novalidate>
      <div class="form-group">
        <label for="login-user">{{ $t('auth.username') }}</label>
        <input id="login-user" ref="userInput" v-model="username" class="form-control" autocomplete="username" required />
      </div>
      <div class="form-group">
        <label for="login-pass">{{ $t('auth.password') }}</label>
        <PasswordInput id="login-pass" v-model="password" autocomplete="current-password" required />
      </div>
      <BaseInputError :message="errors.general" />
      <button type="submit" class="btn-primary btn-block" :disabled="busy || !username || !password">{{ $t('auth.login_submit') }}</button>
      <a v-if="auth.sso.value" :href="ssoAddress" class="btn-secondary btn-block no-underline" data-testid="sso-login">
        {{ auth.sso.value.label || $t('sso.button') }}
      </a>
      <p v-if="!auth.participantsOnly.value" class="hint forgot"><IconText :text="$t('auth.forgot_hint')" /></p>
      <p v-if="auth.hasInvitations.value || auth.participantsOnly.value" class="other-ways">
        <router-link :to="{ name: 'join' }" data-testid="to-join">{{ $t('invitation.have_code') }}</router-link>
      </p>
    </form>
  </AuthCard>
</template>

<script setup>
import IconText from '@/components/ui/IconText.vue'
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import AuthCard from '@/components/auth/AuthCard.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import PasswordInput from '@/components/auth/PasswordInput.vue'
import PasswordRules from '@/components/auth/PasswordRules.vue'
import { DEFAULT_PASSWORD_RULES, usernameOk } from '@/utils/passwordRules'
import { apiErrorMessage } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { safeRedirect } from '@/utils/permissions'

const { t, locale } = useI18n()
const route = useRoute()
const router = useRouter()
const auth = useAuth()

const username = ref(typeof route.query.username === 'string' ? route.query.username : '')
const password = ref('')
const userInput = ref(null)
const busy = ref(false)
const errors = reactive({ general: '', username: '', password: '' })
const setupForm = reactive({ first_name: '', last_name: '', username: '', password: '', password2: '' })
const expired = route.query.expired === '1'
const SSO_PROBLEMS = ['off', 'missing', 'unknown', 'participants', 'place']
const ssoProblem = SSO_PROBLEMS.includes(route.query.sso) ? route.query.sso : ''
const ssoAddress = computed(() => `/api/auth/sso/?next=${encodeURIComponent(safeRedirect(route.query.next))}`)
const code = ref('')
const codeInput = ref(null)
const codeStep = computed(() => auth.codeNeeded.value)
const heading = computed(() => {
  if (auth.needsSetup.value) return { title: 'auth.setup_title', hint: 'auth.setup_hint' }
  if (codeStep.value) return { title: 'two_factor.title', hint: 'two_factor.login_hint' }
  return { title: 'auth.login_title', hint: auth.participantsOnly.value ? 'invitation.entrance_hint' : '' }
})
watch(codeStep, async (on) => {
  if (!on) return
  await nextTick()
  codeInput.value?.focus()
})
const rules = computed(() => ({ ...DEFAULT_PASSWORD_RULES, ...(auth.passwordRules.value || {}) }))

const clearErrors = () => { errors.general = ''; errors.username = ''; errors.password = '' }

const goOn = (user) => {
  if (user.must_change_password) return router.replace({ name: 'change-password' })
  if (user.two_factor?.must_set_up) return router.replace({ name: 'two-factor' })
  return router.replace(safeRedirect(route.query.next))
}

const submitLogin = async () => {
  clearErrors()
  busy.value = true
  try {
    const user = await auth.login(username.value.trim(), password.value)
    if (user) goOn(user)
    else password.value = ''
  } catch (error) {
    const problem = error.response?.data?.error_code
    if (problem === 'ACCOUNT_LOCKED') errors.general = t('auth.locked')
    else if (problem === 'LOGIN_FAILED') errors.general = t('auth.login_failed')
    else if (problem === 'PLACE_NOT_ALLOWED') errors.general = apiErrorMessage(error)
    else errors.general = t('auth.server_unreachable')
    password.value = ''
  } finally {
    busy.value = false
  }
}

const submitCode = async () => {
  clearErrors()
  busy.value = true
  try {
    goOn(await auth.sendCode(code.value))
  } catch (error) {
    const problem = error.response?.data?.error_code
    if (problem === 'ACCOUNT_LOCKED') errors.general = t('auth.locked')
    else errors.general = error.response ? apiErrorMessage(error) : t('auth.server_unreachable')
    if (problem === 'CODE_EXPIRED') auth.codeNeeded.value = false
    code.value = ''
  } finally {
    busy.value = false
  }
}

const backToPassword = () => {
  clearErrors()
  code.value = ''
  auth.cancelCode()
}

const submitSetup = async () => {
  clearErrors()
  if (!setupForm.username.trim()) { errors.username = t('errors.required_field'); return }
  if (!usernameOk(setupForm.username, rules.value)) { errors.username = t('pw_rules.username', { n: rules.value.username_min_length }); return }
  if (setupForm.password !== setupForm.password2) { errors.password = t('auth.passwords_differ'); return }
  busy.value = true
  try {
    const payload = { ...setupForm, language: locale.value }
    delete payload.password2
    goOn(await auth.setup(payload))
  } catch (error) {
    const data = error.response?.data || {}
    if (data.password) errors.password = [].concat(data.password).join(' ')
    else if (data.username) errors.username = [].concat(data.username).join(' ')
    else errors.general = apiErrorMessage(error, t('auth.server_unreachable'))
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  try { await auth.refresh() } catch { errors.general = t('auth.server_unreachable') }
  if (auth.isLoggedIn.value) return goOn(auth.user.value)
  await nextTick()
  if (codeStep.value) return codeInput.value?.focus()
  if (username.value) document.getElementById('login-pass')?.focus()
  else userInput.value?.focus()
})
</script>

<style scoped>
.btn-block { width: 100%; justify-content: center; margin-top: var(--space-2); }
.hint { font-size: var(--fs-xs); color: var(--text-muted); margin: 0 0 var(--space-3); }
.forgot { margin-top: var(--space-4); text-align: center; }
.login-code { font-family: Consolas, 'Courier New', monospace; font-size: var(--fs-lg); letter-spacing: 0.15em; }
.other-ways { text-align: center; font-size: var(--fs-sm); margin: var(--space-2) 0 0; }
.notice { background: var(--warning-subtle); color: var(--warning-text); padding: 8px 12px; border-radius: var(--radius); font-size: var(--fs-sm); }
.form-columns { display: flex; gap: var(--space-3); }
</style>
