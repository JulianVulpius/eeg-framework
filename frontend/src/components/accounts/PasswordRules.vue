<template>
  <ul class="pw-rules" :aria-label="$t('pw_rules.title')" data-testid="password-rules">
    <li v-for="check in checks" :key="check.key" :class="{ 'is-ok': check.ok }">
      <span class="pw-mark" aria-hidden="true"><AppIcon :name="check.ok ? 'check' : 'circle'" :tone="check.ok ? 'ok' : 'muted'" :size="14" /></span>
      <span>{{ $t(`pw_rules.${check.key}`, check.params) }}</span>
      <span class="sr-only">{{ check.ok ? $t('pw_rules.met') : $t('pw_rules.open') }}</span>
    </li>
    <li class="pw-server">{{ $t('pw_rules.server_hint') }}</li>
  </ul>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import { computed } from 'vue'
import { passwordChecks } from '@/utils/accounts/passwordRules'

const props = defineProps({
  password: { type: String, default: '' },
  repeat: { type: String, default: undefined },
  rules: { type: Object, default: null }
})
const checks = computed(() => passwordChecks(props.password, props.rules, props.repeat))
</script>

<style scoped>
.pw-rules { list-style: none; margin: 0 0 var(--space-3); padding: 0; display: flex; flex-direction: column; gap: 2px; font-size: var(--fs-sm);
  color: var(--text-muted); }
.pw-rules li { display: flex; align-items: center; gap: var(--space-2); }
.pw-rules li.is-ok { color: var(--success-text); }
.pw-server { margin-top: 2px; font-size: var(--fs-xs); }
.pw-mark { width: 1em; text-align: center; font-weight: var(--fw-semibold); }
</style>
