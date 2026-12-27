<template>
  <form class="password-form" @submit.prevent="submit" novalidate>
    <div class="form-group">
      <label :for="`${idp}-old`">{{ $t('auth.current_password') }}</label>
      <PasswordInput :id="`${idp}-old`" v-model="oldPassword" autocomplete="current-password" required />
      <BaseInputError :message="errors.old" />
    </div>
    <div class="form-group">
      <label :for="`${idp}-new`">{{ $t('auth.new_password') }}</label>
      <PasswordInput :id="`${idp}-new`" v-model="newPassword" autocomplete="new-password" required />
    </div>
    <div class="form-group">
      <label :for="`${idp}-new2`">{{ $t('auth.password_repeat') }}</label>
      <PasswordInput :id="`${idp}-new2`" v-model="newPassword2" autocomplete="new-password" required />
      <BaseInputError :message="errors.new" />
    </div>
    <PasswordRules :password="newPassword" :repeat="newPassword2" :rules="auth.passwordRules.value" />
    <button type="submit" class="btn-primary" :disabled="busy || !oldPassword || !newPassword">{{ $t('auth.change_submit') }}</button>
  </form>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import PasswordInput from '@/components/accounts/PasswordInput.vue'
import PasswordRules from '@/components/accounts/PasswordRules.vue'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import { serverDetail } from '@/utils/apiErrors'

const emit = defineEmits(['changed'])
const { t } = useI18n()
const auth = useAuth()
const { showToast } = useToast()
const idp = `pw-${Math.random().toString(36).slice(2, 7)}`

const oldPassword = ref('')
const newPassword = ref('')
const newPassword2 = ref('')
const busy = ref(false)
const errors = reactive({ old: '', new: '' })

const submit = async () => {
  errors.old = ''
  errors.new = ''
  if (newPassword.value !== newPassword2.value) { errors.new = t('auth.passwords_differ'); return }
  busy.value = true
  try {
    await auth.changePassword(oldPassword.value, newPassword.value)
    oldPassword.value = ''; newPassword.value = ''; newPassword2.value = ''
    showToast(t('auth.password_changed'), 'success')
    emit('changed')
  } catch (error) {
    const data = error.response?.data || {}
    errors.old = [].concat(data.old_password || []).join(' ')
    errors.new = [].concat(data.new_password || []).join(' ')
    if (!errors.old && !data.new_password) errors.new = serverDetail(error) || t('errors.save_failed')
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
</style>
