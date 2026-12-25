<template>
  <div class="forbidden card" role="alert">
    <div class="icon" aria-hidden="true"><AppIcon name="lock" :size="44" :stroke="1.75" /></div>
    <h1>{{ $t('auth.forbidden_title') }}</h1>
    <p>{{ $t('auth.forbidden_text') }}</p>
    <p v-if="from" class="from"><code>{{ from }}</code></p>
    <router-link to="/" class="btn-primary">{{ $t('auth.to_start') }}</router-link>
  </div>
</template>

<script setup>
import { useRoute } from 'vue-router'
import AppIcon from '@/components/ui/AppIcon.vue'

const route = useRoute()
const from = typeof route.query.from === 'string' ? route.query.from : ''
</script>

<style scoped>
.forbidden { max-width: 520px; margin: var(--space-8, 64px) auto; text-align: center; padding: var(--space-6); }
.icon { display: inline-flex; color: var(--text-muted); }
h1 { font-size: var(--fs-xl); margin: var(--space-3) 0; }
p { color: var(--text-2); }
.from { font-size: var(--fs-sm); }
</style>
