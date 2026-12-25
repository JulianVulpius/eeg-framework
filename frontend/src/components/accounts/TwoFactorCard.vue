<template>
  <div class="two-factor" data-testid="two-factor">
    <template v-if="codes">
      <p><strong>{{ $t('two_factor.codes_title') }}</strong></p>
      <p class="hint">{{ $t('two_factor.codes_hint') }}</p>
      <ul class="codes" data-testid="two-factor-codes"><li v-for="item in codes" :key="item"><code>{{ item }}</code></li></ul>
      <div class="line">
        <button type="button" class="btn-secondary btn-sm" @click="copy">{{ $t('two_factor.codes_copy') }}</button>
        <button type="button" class="btn-secondary btn-sm" @click="print"><AppIcon name="printer" /> {{ $t('two_factor.codes_print') }}</button>
      </div>
      <button type="button" class="btn-primary" data-testid="two-factor-saved" @click="finish">{{ $t('two_factor.codes_saved') }}</button>
    </template>

    <template v-else-if="setup">
      <ol class="steps">
        <li>{{ $t('two_factor.step_app') }}</li>
        <li>
          {{ $t('two_factor.step_scan') }}
          <span class="qr" v-html="qrSvg(setup.address, { scale: 4, margin: 3 })"></span>
          <details class="by-hand">
            <summary>{{ $t('two_factor.by_hand') }}</summary>
            <code data-testid="two-factor-secret">{{ spaced(setup.secret) }}</code>
          </details>
        </li>
        <li>{{ $t('two_factor.step_code') }}</li>
      </ol>
      <form @submit.prevent="confirm">
        <div class="form-group">
          <label for="two-factor-code">{{ $t('two_factor.code') }}</label>
          <input id="two-factor-code" v-model="code" class="form-control code" inputmode="numeric" autocomplete="one-time-code" maxlength="7" />
        </div>
        <BaseInputError :message="problem" />
        <p v-if="serverTime" class="hint">{{ $t('two_factor.server_time', { time: serverTime }) }}</p>
        <div class="line">
          <button type="submit" class="btn-primary" :disabled="busy || code.replace(/\s/g, '').length !== 6">{{ $t('two_factor.confirm') }}</button>
          <button v-if="!forced" type="button" class="btn-secondary" @click="reset">{{ $t('actions.cancel') }}</button>
        </div>
      </form>
    </template>

    <template v-else>
      <p v-if="!forced" class="state">
        <AppIcon :name="state.enabled ? 'checkCircle' : 'shield'" :tone="state.enabled ? 'ok' : 'muted'" :size="16" />
        {{ state.enabled ? $t('two_factor.on', { date: formatDate(state.since) }) : $t('two_factor.off') }}
      </p>
      <p v-if="state.enabled" class="hint" :class="{ 'warning-text': state.recovery_left < 3 }">
        {{ $t('two_factor.left', { n: state.recovery_left }) }}
      </p>

      <form v-if="action || forced" @submit.prevent="run">
        <div v-if="!user.by_sso" class="form-group">
          <label for="two-factor-password">{{ $t('auth.current_password') }}</label>
          <PasswordInput id="two-factor-password" v-model="password" autocomplete="current-password" />
        </div>
        <div v-if="state.enabled" class="form-group">
          <label for="two-factor-old">{{ $t('two_factor.current_code') }}</label>
          <input id="two-factor-old" v-model="code" class="form-control code" autocomplete="one-time-code" maxlength="12" />
        </div>
        <BaseInputError :message="problem" />
        <div class="line">
          <button type="submit" :class="action === 'off' ? 'btn-danger' : 'btn-primary'"
                  :disabled="busy || (!user.by_sso && !password) || (state.enabled && !code)">
            {{ $t(`two_factor.do_${action || 'start'}`) }}
          </button>
          <button v-if="!forced" type="button" class="btn-secondary" @click="reset">{{ $t('actions.cancel') }}</button>
        </div>
      </form>
      <div v-else class="line">
        <button type="button" :class="state.enabled ? 'btn-secondary' : 'btn-primary'" data-testid="two-factor-start" @click="choose('start')">
          {{ $t(state.enabled ? 'two_factor.new_device' : 'two_factor.set_up') }}
        </button>
        <template v-if="state.enabled">
          <button type="button" class="btn-secondary" @click="choose('recovery')">{{ $t('two_factor.new_codes') }}</button>
          <button v-if="!state.required" type="button" class="btn-secondary" @click="choose('off')">{{ $t('two_factor.switch_off') }}</button>
        </template>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import PasswordInput from '@/components/accounts/PasswordInput.vue'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { useToast } from '@/composables/useToast'
import { apiErrorMessage } from '@/services/api'
import { printPage } from '@/utils/files/accessSheet'
import { copyText } from '@/utils/files/clipboard'
import { qrSvg } from '@/utils/files/qrcode'
import { recoverySheetHtml, spaced } from '@/utils/accounts/twoFactor'

defineProps({ forced: { type: Boolean, default: false } })
const emit = defineEmits(['done'])

const { t, locale } = useI18n()
const auth = useAuth()
const { formatDate } = useFormatters()
const { showToast } = useToast()
const user = auth.user
const state = computed(() => user.value?.two_factor || {})

const action = ref('')
const password = ref('')
const code = ref('')
const setup = ref(null)
const codes = ref(null)
const problem = ref('')
const serverTime = ref('')
const busy = ref(false)

const reset = () => {
  action.value = ''
  password.value = ''
  code.value = ''
  setup.value = null
  problem.value = ''
  serverTime.value = ''
}
const choose = (next) => {
  reset()
  action.value = next
}

const attempt = async (work) => {
  busy.value = true
  problem.value = ''
  serverTime.value = ''
  try {
    await work()
  } catch (error) {
    const data = error.response?.data || {}
    problem.value = [].concat(data.password || data.code || []).join(' ') || apiErrorMessage(error, t('errors.save_failed'))
    if (data.server_time) serverTime.value = new Date([].concat(data.server_time)[0]).toLocaleTimeString(locale.value)
  } finally {
    busy.value = false
  }
}

const run = () => attempt(async () => {
  const wanted = action.value || 'start'
  const answer = await auth.twoFactor(wanted, { password: password.value, code: code.value })
  reset()
  if (wanted === 'start') setup.value = answer
  else if (wanted === 'recovery') codes.value = answer.recovery_codes
  else showToast(t('two_factor.switched_off'), 'success')
})

const confirm = () => attempt(async () => {
  const answer = await auth.twoFactor('confirm', { code: code.value })
  reset()
  codes.value = answer.recovery_codes
})

const copy = async () => {
  showToast(t((await copyText(codes.value.join('\n'))) ? 'two_factor.copied' : 'errors.save_failed'), 'info')
}
const print = () => printPage(recoverySheetHtml(codes.value, {
  title: t('two_factor.sheet_title'), who: user.value.username, hint: t('two_factor.sheet_hint')
}, locale.value))
const finish = () => {
  codes.value = null
  emit('done')
}
</script>

<style scoped>
.hint { font-size: var(--fs-sm); color: var(--text-2); margin: 0 0 var(--space-3); }
.warning-text { color: var(--warning-text); }
.state { display: flex; align-items: center; gap: var(--space-2); font-weight: var(--fw-semibold); font-size: var(--fs-sm);
  margin: 0 0 var(--space-2);
  }
.steps { padding-left: 1.2em; margin: 0 0 var(--space-4); display: grid; gap: var(--space-2); }
.qr { display: block; width: max-content; margin: var(--space-2) 0; padding: var(--space-1); background: #fff; border: 1px solid var(--border);
  border-radius: var(--radius); }
.by-hand { font-size: var(--fs-sm); color: var(--text-2); }
.by-hand code { display: block; margin-top: var(--space-1); word-break: break-word; }
.code { font-family: Consolas, 'Courier New', monospace; font-size: var(--fs-lg); letter-spacing: 0.1em; max-width: 14rem; }
.codes { list-style: none; padding: var(--space-3); margin: 0 0 var(--space-3); display: grid;
  grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr)); gap: var(--space-2); background: var(--surface-2); border: 1px solid var(--border);
  border-radius: var(--radius); }
.line { display: flex; gap: var(--space-3); flex-wrap: wrap; margin-bottom: var(--space-3); }
</style>
