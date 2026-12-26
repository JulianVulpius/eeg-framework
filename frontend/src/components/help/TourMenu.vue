<template>
  <div ref="root" class="tour-menu" data-tour="help-button" @keydown.esc="close">
    <button
      type="button" class="btn-icon help-button" :class="{ 'is-hinted': tour.showHelpHint.value }"
      :aria-expanded="tour.menuOpen.value ? 'true' : 'false'" aria-haspopup="dialog"
      :title="$t('tour.menu_title')" :aria-label="$t('tour.menu_title')" @click="toggle"
    >
      <span aria-hidden="true">?</span>
    </button>
    <div v-if="tour.showHelpCallout.value && !tour.menuOpen.value" ref="callout" class="help-callout" role="status" data-testid="help-hint">
      <strong>{{ $t('tour.hint_title') }}</strong>
      <span>{{ $t('tour.hint_text') }}</span>
      <button type="button" class="btn-secondary btn-sm" @click="tour.helpHintSeen()">{{ $t('tour.hint_ok') }}</button>
    </div>

    <div v-if="tour.menuOpen.value" class="help-panel" role="dialog" :aria-label="$t('tour.menu_title')">
      <button v-if="pageHelp" type="button" class="help-row page-help" data-testid="page-help" @click="showPageHelp">
        <AppIcon name="book" :size="18" />
        <span><strong>{{ $t('help.this_page') }}</strong><small>{{ $t('help.this_page_hint') }}</small></span>
      </button>
      <button v-if="pageTour" type="button" class="help-row" data-testid="page-tour" :disabled="tour.state.busy"
              @click="tour.start(pageTour.id, route.path)">
        <AppIcon name="compass" :size="18" />
        <span><strong>{{ $t('tour.this_page') }}</strong><small>{{ $t(`tour.${pageTour.id}.desc`) }}</small></span>
      </button>
      <button v-if="tour.suggested.value" type="button" class="next-tour" data-testid="next-tour" :disabled="tour.state.busy"
              @click="tour.start(tour.suggested.value.id)">
        <span class="next-label">{{ $t('tour.next_up') }} · {{ $t('tour.progress', tour.progress.value) }}</span>
        <span class="next-title">{{ $t(`tour.${tour.suggested.value.id}.title`) }}</span>
        <span class="next-go" aria-hidden="true"><AppIcon name="arrowRight" :size="18" /></span>
      </button>

      <nav v-if="!auth.isSubjectOnly.value" class="panel-links" :aria-label="$t('tour.more')">
        <router-link :to="{ path: '/guides', query: { tab: 'tours' } }" data-testid="open-tours" @click="close"><AppIcon name="steps" />
        {{ $t('tour.all_tours') }}</router-link>
        <router-link to="/guides" data-testid="open-guides" @click="close"><AppIcon name="file" /> {{ $t('guides.menu') }}</router-link>
        <router-link to="/help" @click="close"><AppIcon name="book" /> {{ $t('tour.handbook') }}</router-link>
        <LabNetworkButton variant="menu" />
      </nav>
      <p v-if="auth.version.value" class="panel-version" data-testid="app-version">
        EEG Framework · {{ $t('help.version', { version: auth.version.value }) }}
      </p>
      <p class="panel-version" data-testid="app-license">
        {{ COPYRIGHT }} · {{ $t('help.license') }}
        <a :href="SOURCE_URL" target="_blank" rel="noopener">{{ $t('help.source') }}</a>
      </p>
    </div>
  </div>
</template>

<script setup>
import { COPYRIGHT, SOURCE_URL } from '@/config/project'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { helpAnchorFor } from '@/config/helpTopics'
import { useAuth } from '@/composables/useAuth'
import { useHelpDrawer } from '@/composables/help/useHelpDrawer'
import { useTour } from '@/composables/help/useTour'
import AppIcon from '@/components/ui/AppIcon.vue'
import LabNetworkButton from '@/components/ui/LabNetworkButton.vue'

const tour = useTour()
const auth = useAuth()
const root = ref(null)
const route = useRoute()
const { openHelp, toggleHelp } = useHelpDrawer()

const pageHelp = computed(() => (auth.isSubjectOnly.value ? null : helpAnchorFor(route.path)))
const pageTour = computed(() => tour.forPage(route.path) || (auth.isSubjectOnly.value ? tour.tours.value[0] || null : null))
const onKeydown = (event) => {
  if (event.key !== 'F1' || event.ctrlKey || event.altKey || event.metaKey) return
  event.preventDefault()
  if (!pageHelp.value || tour.active.value) return
  close()
  toggleHelp(pageHelp.value)
}
const showPageHelp = () => {
  close()
  openHelp(pageHelp.value)
}

const close = () => { tour.menuOpen.value = false }
const toggle = () => {
  tour.menuOpen.value = !tour.menuOpen.value
  if (tour.menuOpen.value) tour.helpHintSeen()
}

const callout = ref(null)
const onDocumentClick = (event) => {
  if (tour.menuOpen.value && root.value && !root.value.contains(event.target)) close()
  if (callout.value && !callout.value.contains(event.target)) tour.hideHelpCallout()
}

onMounted(() => {
  document.addEventListener('click', onDocumentClick, true)
  window.addEventListener('keydown', onKeydown)
})
onBeforeUnmount(() => {
  document.removeEventListener('click', onDocumentClick, true)
  window.removeEventListener('keydown', onKeydown)
})
</script>

<style scoped>
.tour-menu { position: relative; }
.help-button { position: relative; width: 34px; height: 34px; border-radius: 50%; font-weight: var(--fw-semibold); font-size: var(--fs-md);
  border: 1px solid var(--border); }
.help-button.is-hinted { border-color: var(--accent); color: var(--accent-text); animation: help-pulse 1.8s ease-out infinite; }
@keyframes help-pulse { 0% { box-shadow: 0 0 0 0 rgba(37, 99, 235, 0.55); } 70% { box-shadow: 0 0 0 12px rgba(37, 99, 235, 0);
  } 100% { box-shadow: 0 0 0 0 rgba(37, 99, 235, 0); } }
.help-callout {
  position: absolute; right: -8px; top: calc(100% + 12px); z-index: 1900; width: 260px; padding: var(--space-3);
  display: flex; flex-direction: column; gap: var(--space-2); align-items: flex-start;
  background: var(--accent); color: var(--on-accent); border-radius: var(--radius-lg); box-shadow: 0 12px 28px rgba(37, 99, 235, 0.35);
  font-size: var(--fs-sm); line-height: 1.45;
}
.help-callout::before { content: ''; position: absolute; top: -6px; right: 20px; width: 12px; height: 12px; background: var(--accent);
  transform: rotate(45deg); }
.help-callout .btn-secondary { background: var(--surface); color: var(--accent-text); border-color: var(--surface); }
.help-panel {
  position: absolute; right: 0; top: calc(100% + 8px); z-index: 2000; width: min(380px, calc(100vw - 24px));
  max-height: min(78vh, 680px); overflow: auto; background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius-lg, 12px); box-shadow: 0 14px 34px rgba(0, 0, 0, 0.2); padding: var(--space-3);
  display: flex; flex-direction: column; gap: var(--space-2);
}
.help-row {
  display: flex; align-items: center; gap: var(--space-3); padding: var(--space-2) var(--space-3);
  border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface);
  color: var(--text); width: 100%; text-align: left; font: inherit; cursor: pointer;
}
.help-row:hover, .help-row:focus-visible { border-color: var(--accent); background: var(--surface-2); }
.help-row span:last-child { display: flex; flex-direction: column; min-width: 0; }
.help-row small { color: var(--text-muted); font-size: var(--fs-xs); }
.page-help { border-color: var(--accent-border); background: var(--accent-subtle); color: var(--accent-text); }
.next-tour {
  width: 100%; display: grid; grid-template-columns: 1fr auto; grid-template-rows: auto auto; column-gap: var(--space-2); align-items: center;
  padding: var(--space-2) var(--space-3); text-align: left; font: inherit; cursor: pointer;
  border: 1px solid var(--accent); border-radius: var(--radius); background: var(--accent); color: var(--on-accent);
}
.next-tour:hover, .next-tour:focus-visible { background: var(--accent-hover); }
.next-label { grid-column: 1; font-size: var(--fs-xs); opacity: 0.9; }
.next-title { grid-column: 1; font-weight: var(--fw-semibold); }
.next-go { grid-column: 2; grid-row: 1 / span 2; display: inline-flex; align-items: center; }
.panel-links { display: flex; flex-wrap: wrap; gap: var(--space-2) var(--space-4); padding-top: var(--space-2); border-top: 1px solid var(--border); }
.panel-links a { display: inline-flex; align-items: center; gap: 6px; color: var(--accent-text); font-size: var(--fs-sm); }
.panel-version { margin: 0; font-size: var(--fs-xs); color: var(--text-muted); }
</style>
