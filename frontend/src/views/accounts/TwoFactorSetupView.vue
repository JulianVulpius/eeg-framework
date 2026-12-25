<template>
  <AuthCard :title="$t('two_factor.title')" :subtitle="$t('two_factor.forced_hint')">
    <TwoFactorCard forced @done="router.replace('/')" />
    <p class="footer-links"><button type="button" class="btn-link" @click="logout">{{ $t('auth.logout') }}</button></p>
  </AuthCard>
</template>

<script setup>
import { useRouter } from 'vue-router'
import AuthCard from '@/components/accounts/AuthCard.vue'
import TwoFactorCard from '@/components/accounts/TwoFactorCard.vue'
import { useAuth } from '@/composables/useAuth'

const router = useRouter()
const auth = useAuth()
const logout = async () => {
  await auth.logout()
  router.replace({ name: 'login' })
}
</script>

<style scoped>
.footer-links { margin: var(--space-4) 0 0; text-align: center; font-size: var(--fs-sm); }
</style>
