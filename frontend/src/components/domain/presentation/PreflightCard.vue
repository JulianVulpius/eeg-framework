<template>
  <div class="card preflight-card">
    <h2 class="preflight-title">{{ $t('views.session_control.preflight_title') }}</h2>
    <div v-if="!open.length" class="pf-item pf-ok" data-testid="preflight-ready">
      <span class="pf-icon" aria-hidden="true"><AppIcon name="check" tone="ok" :size="14" /></span>
      <span>{{ $t('views.session_control.preflight_ready') }}</span>
    </div>
    <div v-else class="preflight-list" data-testid="preflight-open">
      <component :is="check.go ? 'button' : 'div'" v-for="check in open" :key="check.key" :type="check.go ? 'button' : null" class="pf-item"
                 :class="stateOf(check)"
                 :data-check="check.key" @click="check.go && $emit('go', check.go)">
        <span class="pf-icon" aria-hidden="true"><AppIcon :name="iconOf(check).name" :tone="iconOf(check).tone" :size="14" /></span>
        <span>
          {{ check.label }}
          <small v-if="check.hint" class="pf-hint">{{ check.hint }}</small>
        </span>
        <AppIcon v-if="check.go" name="chevronRight" :size="14" class="pf-go" />
      </component>
    </div>
    <details v-if="done.length" class="pf-done" data-testid="preflight-done">
      <summary>{{ $t('views.session_control.preflight_done', { n: done.length }) }}</summary>
      <div class="preflight-list">
        <div v-for="check in done" :key="check.key" class="pf-item pf-ok" :data-check="check.key">
          <span class="pf-icon" aria-hidden="true"><AppIcon name="check" tone="ok" :size="14" /></span>
          <span>
            {{ check.label }}
            <small v-if="check.hint" class="pf-hint">{{ check.hint }}</small>
          </span>
        </div>
      </div>
    </details>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { preflightIcon, preflightState } from '@/utils/sessions/preflight'

const props = defineProps({
  checks: { type: Array, required: true }
})
defineEmits(['go'])
const open = computed(() => props.checks.filter(check => preflightState(check) !== 'ok'))
const done = computed(() => props.checks.filter(check => preflightState(check) === 'ok'))
const stateOf = (check) => `pf-${preflightState(check)}`
const iconOf = (check) => preflightIcon(preflightState(check))
</script>

<style scoped>
.preflight-title { margin: 0 0 var(--space-3); font-size: var(--fs-md); }
.preflight-list { display: flex; flex-direction: column; gap: var(--space-2); }
.pf-done { margin-top: var(--space-3); font-size: var(--fs-sm); color: var(--text-muted); }
.pf-done summary { cursor: pointer; }
.pf-done .preflight-list { margin-top: var(--space-2); }
.pf-item {
  display: flex; align-items: flex-start; gap: var(--space-2);
  padding: var(--space-2) 10px; border-radius: var(--radius);
  background: var(--surface); border: 1px solid var(--border);
  font-size: var(--fs-sm); font-weight: var(--fw-medium); color: var(--text-2);
}
.pf-go { margin: 3px 0 0 auto; }
button.pf-item { width: 100%; font-family: inherit; text-align: left; cursor: pointer; }
button.pf-item:hover { border-color: var(--accent); }
.pf-icon {
  display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0;
  width: 18px; height: 18px; margin-top: 1px; border-radius: 50%;
  font-size: var(--fs-xs); font-weight: var(--fw-bold); color: var(--on-accent);
}
.pf-ok .pf-icon :deep(svg), .pf-warn .pf-icon :deep(svg), .pf-err .pf-icon :deep(svg) { color: inherit; width: 12px; height: 12px; }
.pf-ok .pf-icon { background: var(--success); }
.pf-err { border-color: var(--danger-border); background: var(--danger-subtle); color: var(--danger-text); }
.pf-err .pf-icon { background: var(--danger); }
.pf-warn { border-color: var(--warning-border); background: var(--warning-subtle); color: var(--warning-text); }
.pf-warn .pf-icon { background: var(--warning); }
.pf-todo .pf-icon, .pf-wait .pf-icon { background: var(--surface-3); color: var(--text-2); border: 1px solid var(--border-strong); }
.pf-wait { color: var(--text-2); }
.pf-hint { display: block; color: var(--text-muted); font-weight: var(--fw-normal); }
</style>
