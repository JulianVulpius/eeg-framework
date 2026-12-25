<template>
  <AuthCard
    :title="$t('auth.change_title')"
    :subtitle="forced ? $t('auth.change_forced_hint') : $t('auth.change_hint')"
  >
    <PasswordChangeForm @changed="done" />
    <div class="footer-links">
      <router-link v-if="!forced" to="/account"><AppIcon name="arrowLeft" /> {{ $t('auth.back_to_account') }}</router-link>
      <button v-else type="button" class="btn-link" @click="logout">{{ $t('auth.logout') }}</button>
    </div>
  </AuthCard>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import AuthCard from '@/components/accounts/AuthCard.vue'
import PasswordChangeForm from '@/components/accounts/PasswordChangeForm.vue'
import { useAuth } from '@/composables/useAuth'

const router = useRouter()
const auth = useAuth()
const forced = computed(() => !!auth.user.value?.must_change_password)

const done = () => router.replace('/')
const logout = async () => {
  await auth.logout()
  router.replace({ name: 'login' })
}
</script>

<style scoped>
.footer-links { margin-top: var(--space-4); text-align: center; font-size: var(--fs-sm); }
.btn-link { background: none; border: none; color: var(--accent-text); cursor: pointer; font-size: var(--fs-sm); }
</style>
