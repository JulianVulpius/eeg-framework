<template>
  <div class="theme-switcher" role="radiogroup" :aria-label="$t('theme.label')">
    <button
      v-for="choice in choices"
      :key="choice"
      type="button"
      class="theme-option"
      :class="{ 'is-active': preference === choice }"
      role="radio"
      :aria-checked="preference === choice"
      :title="$t(`theme.${choice}`)"
      @click="setTheme(choice)"
    >
      <svg v-if="choice === 'light'" viewBox="0 0 24 24" width="15" height="15" aria-hidden="true">
        <circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="2" />
        <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" stroke="currentColor"
              stroke-width="2" stroke-linecap="round" />
      </svg>
      <svg v-else-if="choice === 'system'" viewBox="0 0 24 24" width="15" height="15" aria-hidden="true">
        <rect x="3" y="4" width="18" height="12" rx="2" fill="none" stroke="currentColor" stroke-width="2" />
        <path d="M8 20h8M12 16v4" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
      </svg>
      <svg v-else viewBox="0 0 24 24" width="15" height="15" aria-hidden="true">
        <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" />
      </svg>
    </button>
  </div>
</template>

<script setup>
import { useTheme } from '@/composables/useTheme'

const { preference, choices, setTheme } = useTheme()
</script>

<style scoped>
.theme-switcher {
  display: inline-flex;
  padding: 2px;
  gap: 2px;
  background: var(--surface-3);
  border: 1px solid var(--border);
  border-radius: var(--radius);
}
.theme-option {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 26px;
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--text-muted);
  cursor: pointer;
  transition: background-color var(--transition), color var(--transition);
}
.theme-option:hover { color: var(--text); }
.theme-option.is-active { background: var(--surface); color: var(--text); box-shadow: var(--shadow-sm); }
</style>
