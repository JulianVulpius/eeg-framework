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
import { apiErrorMessage } from '@/services/api'

const props = defineProps({ isOpen: { type: Boolean, default: false } })
defineEmits(['close'])
const { t } = useI18n()
const auth = useAuth()
const router = useRouter()
const secret = ref('')
const error = ref('')
const busy = ref(false)

watch(() => props.isOpen, (open) => { if (open) { secret.value = ''; error.value = '' } })

const submit = async () => {
  busy.value = true
  error.value = ''
  try {
    await auth.exitKiosk(secret.value, () => {
      if (document.fullscreenElement) document.exitFullscreen?.().catch(() => {})
      try { sessionStorage.removeItem('kiosk-scope') } catch {}
      return router.push('/sessions/list')
    })
  } catch (failure) {
    const code = failure.response?.data?.error_code
    error.value = code === 'WRONG_SECRET' ? t('kiosk.wrong_secret') : code === 'ACCOUNT_LOCKED' ? t('auth.locked') : apiErrorMessage(failure, t('errors.server_unreachable'))
    secret.value = ''
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.hint { color: var(--text-2); font-size: var(--fs-sm); margin: 0 0 var(--space-3); }
</style>
