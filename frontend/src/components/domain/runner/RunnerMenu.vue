<template>
  <div ref="root" class="runner-menu">
    <button type="button" class="menu-button" data-testid="runner-menu" :aria-expanded="open ? 'true' : 'false'" aria-haspopup="menu"
            :aria-label="$t(team ? 'views.runner.team' : 'views.runner.menu')" @click="toggle">
      <AppIcon name="more" :size="15" /> <span class="menu-label">{{ $t(team ? 'views.runner.team' : 'views.runner.menu') }}</span>
      <AppIcon name="chevronDown" :size="13" />
    </button>
    <div v-if="open" class="menu-panel card" role="menu" @keydown.esc="open = false">
      <div v-if="team && info" class="menu-info">{{ info }}</div>
      <div v-if="pages.length > 1" class="menu-pages" role="group" :aria-label="$t('views.runner.pages')">
        <span class="menu-caption">{{ $t('views.runner.pages') }}</span>
        <button
          v-for="(page, index) in pages" :key="index" type="button" class="menu-item" role="menuitem" data-testid="runner-page"
          :class="{ current: index === current }" :aria-current="index === current ? 'page' : null" @click="$emit('go', index); open = false"
        >
          <span class="page-no">{{ index + 1 }}</span>
          <span class="page-name">{{ page.name }}</span>
          <AppIcon v-if="page.complete" name="check" :size="14" tone="ok" :label="$t('views.runner.page_done')" />
          <span v-else class="page-open">{{ $t('views.runner.page_open') }}</span>
        </button>
      </div>
      <template v-if="team">
        <button v-if="mayNote" type="button" class="menu-item" role="menuitem" data-testid="runner-note" @click="$emit('note'); open = false">
          <AppIcon name="pencil" /> {{ $t('views.runner.note') }}
        </button>
        <router-link :to="{ path: '/sessions/control', query: { sessionId } }" target="_blank" class="menu-item presentation-link" role="menuitem"
                     @click="open = false">
          <AppIcon name="film" /> {{ $t('views.runner.open_presentation') }}
        </router-link>
        <router-link v-if="auth.offers('/sessions/devices')" :to="{ path: '/sessions/devices', query: { sessionId } }" target="_blank"
                     class="menu-item" role="menuitem" @click="open = false">
          <AppIcon name="waves" /> {{ $t('nav.devices') }}
        </router-link>
      </template>
      <div class="menu-tools">
        <FullscreenButton />
        <LanguageSwitcher />
      </div>
      <button type="button" class="menu-item" role="menuitem" data-testid="runner-pause" @click="$emit('pause')">
        <AppIcon name="pause" /> {{ $t('views.runner.pause') }}
      </button>
      <p class="menu-note">
        {{ auth.isInvited.value ? $t('views.runner.pause_hint_code')
          : $t('views.runner.pause_hint', { where: $t(team ? 'nav.sessions' : 'nav.my_data') }) }}
      </p>
    </div>
  </div>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import FullscreenButton from '@/components/ui/FullscreenButton.vue'
import LanguageSwitcher from '@/components/ui/LanguageSwitcher.vue'
import { useAuth } from '@/composables/useAuth'
import { useDropdown } from '@/composables/useDropdown'

defineProps({
  sessionId: { type: [String, Number], default: null },
  team: { type: Boolean, default: false },
  mayNote: { type: Boolean, default: false },
  info: { type: String, default: '' },
  pages: { type: Array, default: () => [] },
  current: { type: Number, default: -1 }
})
const emit = defineEmits(['pause', 'go', 'open', 'note'])

const auth = useAuth()
const { open, root } = useDropdown()
const toggle = () => {
  open.value = !open.value
  if (open.value) emit('open')
}
</script>

<style scoped>
.runner-menu { position: relative; }
.menu-button { display: inline-flex; align-items: center; gap: 6px; padding: 5px 10px; background: none; border: 1px solid var(--border);
  border-radius: var(--radius); color: var(--text-muted); font-size: var(--fs-sm); cursor: pointer; }
.menu-button:hover { background: var(--surface-3); color: var(--text); }
.menu-panel { position: absolute; right: 0; top: calc(100% + 6px); z-index: 120; width: 280px; max-width: calc(100vw - 2 * var(--space-4));
  padding: var(--space-2); box-shadow: var(--shadow-md); }
.menu-info { padding: var(--space-2) var(--space-3); font-size: var(--fs-sm); color: var(--text-muted); border-bottom: 1px solid var(--border);
  margin-bottom: var(--space-1); }
.menu-item { display: flex; align-items: center; gap: var(--space-2); width: 100%; padding: var(--space-2) var(--space-3); background: none;
  border: 0;
  border-radius: var(--radius); color: var(--text); font-size: var(--fs-base); text-align: left; text-decoration: none; cursor: pointer; }
.menu-item:hover { background: var(--surface-3); }
.menu-pages { max-height: 40vh; overflow-y: auto; border-bottom: 1px solid var(--border); margin-bottom: var(--space-1);
  padding-bottom: var(--space-1); }
.menu-caption { display: block; padding: var(--space-1) var(--space-3); color: var(--text-muted); font-size: var(--fs-xs);
  font-weight: var(--fw-semibold); }
.menu-item.current { background: var(--accent-subtle); color: var(--accent-text); font-weight: var(--fw-semibold); }
.page-no { min-width: 1.4em; color: var(--text-muted); font-variant-numeric: tabular-nums; }
.page-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.page-open { color: var(--warning-text); font-size: var(--fs-xs); white-space: nowrap; }
.menu-tools { display: flex; align-items: center; gap: var(--space-2); padding: var(--space-2) var(--space-3); border-block: 1px solid var(--border);
  margin-block: var(--space-1); }
@media (max-width: 480px) { .menu-label { display: none; } }
.menu-note { margin: 0; padding: 0 var(--space-3) var(--space-2); font-size: var(--fs-xs); color: var(--text-muted); }
</style>
