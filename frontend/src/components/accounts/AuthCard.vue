<template>
  <div class="auth-page">
    <div class="auth-tools">
      <ThemeSwitcher />
      <LanguageSwitcher />
    </div>
    <main class="auth-card card">
      <div class="auth-brand">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 24 24" width="18" height="18">
            <path d="M2 12h3.5l2-5 3 10 3-14 3 13 2-4H22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"
                  stroke-linejoin="round" />
          </svg>
        </span>
        <span class="brand-name">{{ $t('nav.title') }}</span>
      </div>
      <h1 class="auth-title">{{ title }}</h1>
      <p v-if="subtitle" class="auth-subtitle">{{ subtitle }}</p>
      <slot></slot>
    </main>
  </div>
</template>

<script setup>
import LanguageSwitcher from '@/components/ui/LanguageSwitcher.vue'
import ThemeSwitcher from '@/components/ui/ThemeSwitcher.vue'

defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' }
})
</script>

<style scoped>
.auth-page { align-self: flex-start; width: 100%; min-height: 100vh; display: flex; align-items: center; justify-content: center; background: var(--bg);
  padding: var(--space-6) var(--space-4); position: relative; }
.auth-tools { position: absolute; top: var(--space-4); right: var(--space-5); display: flex; gap: var(--space-3); align-items: center; }
@media (max-width: 900px) { .auth-page { padding-top: calc(var(--space-4) * 2 + var(--control-height)); } }
.auth-card { width: 100%; max-width: 420px; padding: var(--space-6); }
.auth-brand { display: flex; align-items: center; gap: 10px; margin-bottom: var(--space-5); }
.brand-mark { display: inline-flex; align-items: center; justify-content: center; width: 30px; height: 30px; border-radius: var(--radius);
  background: var(--accent); color: var(--on-accent); }
.brand-name { font-size: var(--fs-md); font-weight: var(--fw-bold); }
.auth-title { font-size: var(--fs-xl); margin: 0 0 var(--space-2); }
.auth-subtitle { color: var(--text-2); font-size: var(--fs-sm); margin: 0 0 var(--space-5); }
</style>
