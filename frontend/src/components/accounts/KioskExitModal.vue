<template>
  <BaseModal :isOpen="isOpen" :title="$t('kiosk.exit_title')" :confirmDiscard="false" @close="$emit('close')">
    <form @submit.prevent="submit">
      <p class="hint">{{ $t('kiosk.exit_hint') }}</p>
      <div class="form-group">
        <label for="kiosk-secret">{{ $t('kiosk.secret_label') }}</label>
        <input id="kiosk-secret" v-model="secret" type="password" class="form-control" autocomplete="off" />
        <BaseInputError :message="error" />
      </div>
      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="!secret || busy">{{ $t('kiosk.exit_submit') }}</button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import { useAuth } from '@/composables/useAuth'
import api, { apiErrorMessage } from '@/services/api'

const props = defineProps({ isOpen: { type: Boolean, default: false }, sessionId: { type: [String, Number], default: null } })
defineEmits(['close'])
const { t } = useI18n()
const auth = useAuth()
const router = useRouter()
const secret = ref('')
const error = ref('')
const busy = ref(false)

watch(() => props.isOpen, (open) => { if (open) { secret.value = ''; error.value = '' } })

const nextPlace = async () => {
  try {
    const { data } = await api.get(`sessions/${props.sessionId}/blueprint/?scope=ALL`, { silentErrors: true })
    const open = data.pages.findIndex(page => !page.complete)
    if (open >= 0) return { path: '/sessions/runner', query: { sessionId: props.sessionId, scope: 'ALL', page: open + 1 } }
  } catch (failure) { console.warn('The open pages of the session are not known:', failure) }
  return '/sessions/list'
}

const submit = async () => {
  busy.value = true
  error.value = ''
  try {
    await auth.exitKiosk(secret.value, async () => {
      if (document.fullscreenElement) document.exitFullscreen?.().catch(() => {})
      return router.push(await nextPlace())
    })
  } catch (failure) {
    const known = { WRONG_SECRET: 'kiosk.wrong_secret', ACCOUNT_LOCKED: 'auth.locked' }[failure.response?.data?.error_code]
    error.value = known ? t(known) : apiErrorMessage(failure, t('errors.server_unreachable'))
    secret.value = ''
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.hint { color: var(--text-2); font-size: var(--fs-sm); margin: 0 0 var(--space-3); }
</style>
