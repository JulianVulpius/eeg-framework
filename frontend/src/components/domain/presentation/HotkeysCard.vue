<template>
  <div class="card" :class="{ dimmed }">
    <h3 class="card-title">{{ $t('views.session_control.manual_hotkeys') }}</h3>

    <template v-if="hotkeys.length > 0">
      <label class="toggle">
        <input type="checkbox" v-model="enabled" />
        <strong>{{ $t('views.session_control.enable_hotkeys') }}</strong>
      </label>

      <ul class="hotkey-list">
        <li v-for="hotkey in hotkeys" :key="hotkey.id" :class="{ inactive: !enabled }">
          <kbd>{{ hotkey.key_code.toUpperCase() }}</kbd> <AppIcon name="arrowRight" :size="14" /> {{ hotkey.triggerName }} ({{ hotkey.triggerChar }})
        </li>
      </ul>
    </template>
    <p v-else class="empty">{{ $t('views.session_control.all_triggers_used') }}</p>
  </div>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
defineProps({
  hotkeys: { type: Array, default: () => [] },
  dimmed: { type: Boolean, default: false }
})

const enabled = defineModel('enabled', { type: Boolean })
</script>

<style scoped>
.dimmed { opacity: 0.7; }
.toggle { display: flex; align-items: center; gap: 8px; cursor: pointer; margin-bottom: 10px; }
.hotkey-list { list-style: none; padding: 0; margin: 0; }
.hotkey-list li { padding: 8px 0; border-bottom: 1px dashed var(--border); }
.hotkey-list li.inactive { opacity: 0.5; }
kbd { background: var(--surface-3); padding: 2px 6px; border-radius: var(--radius-sm); border: 1px solid var(--border-strong); }
.empty { color: var(--text-muted); font-style: italic; margin: 0; font-size: var(--fs-base); }
</style>
