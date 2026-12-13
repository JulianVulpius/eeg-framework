<template>
  <AuthCard
    :title="auth.needsSetup.value ? $t('auth.setup_title') : $t('auth.login_title')"
    :subtitle="auth.needsSetup.value ? $t('auth.setup_hint') : ''"
  >
    <p v-if="expired && !auth.needsSetup.value" class="notice" role="status">{{ $t('auth.session_expired') }}</p>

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
        <input id="setup-user" v-model="setupForm.username" class="form-control" autocomplete="username" required aria-describedby="setup-user-hint" />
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
      <p class="hint forgot"><IconText :text="$t('auth.forgot_hint')" /></p>
    </form>
  </AuthCard>
</template>

<script setup>
import IconText from '@/components/ui/IconText.vue'
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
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
const rules = computed(() => ({ ...DEFAULT_PASSWORD_RULES, ...(auth.passwordRules.value || {}) }))

const clearErrors = () => { errors.general = ''; errors.username = ''; errors.password = '' }

const goOn = (user) => {
  if (user.must_change_password) return router.replace({ name: 'change-password' })
  return router.replace(safeRedirect(route.query.next))
}

const submitLogin = async () => {
  clearErrors()
  busy.value = true
  try {
    goOn(await auth.login(username.value.trim(), password.value))
  } catch (error) {
    const code = error.response?.data?.error_code
    if (code === 'ACCOUNT_LOCKED') errors.general = t('auth.locked')
    else if (code === 'LOGIN_FAILED') errors.general = t('auth.login_failed')
    else errors.general = t('auth.server_unreachable')
    password.value = ''
  } finally {
    busy.value = false
  }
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
  if (username.value) document.getElementById('login-pass')?.focus()
  else userInput.value?.focus()
})
</script>

<style scoped>
.btn-block { width: 100%; justify-content: center; margin-top: var(--space-2); }
.hint { font-size: var(--fs-xs); color: var(--text-muted); margin: 0 0 var(--space-3); }
.forgot { margin-top: var(--space-4); text-align: center; }
.notice { background: var(--warning-subtle); color: var(--warning-text); padding: 8px 12px; border-radius: var(--radius); font-size: var(--fs-sm); }
.form-columns { display: flex; gap: var(--space-3); }
</style>
