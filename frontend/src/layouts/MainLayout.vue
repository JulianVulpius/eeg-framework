<template>
  <div v-if="kioskSession" class="kiosk-wrapper">
    <router-view :key="$route.fullPath" />
  </div>

  <div v-else class="layout-wrapper">
    <a href="#main-content" class="skip-link" @click.prevent="focusMain">{{ $t('nav.skip_to_content') }}</a>

    <aside :class="['sidebar', { 'sidebar-closed': !isSidebarOpen }]" :aria-label="$t('nav.menu')">
      <div class="sidebar-header">
        <router-link to="/" class="app-brand-link">
          <span class="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="18" height="18">
              <path d="M2 12h3.5l2-5 3 10 3-14 3 13 2-4H22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </span>
          <span class="brand-name">{{ $t('nav.title') }}</span>
        </router-link>
      </div>

      <nav class="sidebar-nav" data-tour="nav-menu">
        <div v-if="auth.subject.value" class="quick-actions">
          <router-link to="/my-data" class="quick-action" active-class="is-active">
            <span class="qa-icon qa-accent" aria-hidden="true"><AppIcon name="user" :size="15" /></span>
            <span>{{ $t('nav.my_data') }}</span>
          </router-link>
        </div>

        <div v-if="visibleQuickActions.length" class="quick-actions" data-tour="quick-start">
          <template v-for="group in quickGroups" :key="group.id">
            <div class="nav-caption" :data-testid="`quick-group-${group.id}`">{{ $t(`nav.quick_${group.id}`) }}</div>
            <router-link
              v-for="qa in group.items" :key="qa.route"
              :to="qa.route" class="quick-action" active-class="is-active"
            >
              <span class="qa-icon" :class="qa.iconClass" aria-hidden="true"><AppIcon :name="qa.icon" :size="15" /></span>
              <span>{{ $t(qa.labelKey) }}</span>
            </router-link>
          </template>
        </div>

        <div class="nav-section" v-for="section in visibleMenu" :key="section.id">
          <button class="section-toggle" :aria-expanded="!!openSections[section.id]" @click="toggleSection(section.id)">
            <span>{{ $t(section.titleKey) }}</span>
            <AppIcon name="chevronRight" class="chevron" :class="{ 'is-open': openSections[section.id] }" :size="14" />
          </button>

          <div class="section-links" v-show="openSections[section.id]">
            <router-link
              v-for="item in section.items"
              :key="item.route"
              :to="item.route"
              class="nav-link" :class="{ 'active-nav-link': item.match && underRoute(route.path, item.match) }"
              active-class="active-nav-link"
            >
              {{ $t(item.labelKey) }}
            </router-link>
          </div>
        </div>
      </nav>
    </aside>

    <div class="main-content">
      <header class="top-bar">
        <button type="button" @click="toggleSidebar" class="btn-icon hamburger-btn" :title="$t('nav.toggle_sidebar')"
                :aria-label="$t('nav.toggle_sidebar')" :aria-expanded="isSidebarOpen ? 'true' : 'false'">
          <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
            <path d="M4 6h16M4 12h16M4 18h16" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
          </svg>
        </button>
        <div class="header-actions">
          <QuickSearch v-if="visibleMenu.length || visibleQuickActions.length" :menu="visibleMenu" :quick-actions="visibleQuickActions" />
          <LabNetworkButton />
          <TourMenu />
          <FullscreenButton />
          <LanguageSwitcher data-tour="language-switch" />
          <UserMenu data-tour="user-menu" />
        </div>
      </header>

      <div v-if="auth.viewAs.value" class="view-as-banner" role="status">
        <span><AppIcon name="eye" /> {{ $t('admin.view_as_banner', { role: auth.viewAs.value.name }) }}</span>
        <button type="button" class="btn-secondary btn-sm" @click="endViewAs">{{ $t('admin.view_as_end') }}</button>
      </div>

      <div v-if="hiddenHere" class="hidden-area-banner" role="status" data-testid="hidden-area-banner">
        <AppIcon name="eyeOff" />
        <span>{{ $t('modules.hidden_banner') }}</span>
        <router-link v-if="auth.can('areas', 'edit')" to="/admin/areas">{{ $t('modules.hidden_banner_link') }}</router-link>
      </div>

      <main id="main-content" class="page-container" tabindex="-1">
        <router-view :key="`${$route.fullPath.split('#')[0]}|${tour.state.refresh}`" />
      </main>
    </div>
    <HelpDrawer v-if="help.open.value" />
    <TourOverlay />
    <TourWelcome />
  </div>
</template>

<script setup>
import { ref, reactive, computed, defineAsyncComponent, onBeforeUnmount, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { QUICK_GROUPS, menuFor, menuStructure, quickActions, underRoute } from '@/config/menuConfig.js'
import AppIcon from '@/components/ui/AppIcon.vue'
import QuickSearch from '@/components/ui/QuickSearch.vue'
import LanguageSwitcher from '@/components/ui/LanguageSwitcher.vue'
import UserMenu from '@/components/auth/UserMenu.vue'
import TourMenu from '@/components/tour/TourMenu.vue'
import TourOverlay from '@/components/tour/TourOverlay.vue'
import TourWelcome from '@/components/tour/TourWelcome.vue'
import FullscreenButton from '@/components/ui/FullscreenButton.vue'
import LabNetworkButton from '@/components/ui/LabNetworkButton.vue'
import { isShortcutKey } from '@/utils/shortcuts'
import { sidebarStartsOpen } from '@/utils/layout'
import { useAuth } from '@/composables/useAuth'
import { useHelpDrawer } from '@/composables/useHelpDrawer'
import { useIdleLogout } from '@/composables/useIdleLogout'
import { useTour } from '@/composables/useTour'

const auth = useAuth()
const router = useRouter()
const tour = useTour()
const help = useHelpDrawer()
const HelpDrawer = defineAsyncComponent(() => import('@/components/help/HelpDrawer.vue'))
tour.setRouter(router)
watch(() => tour.active.value, (running) => { if (running) help.closeHelp() })
watch(() => tour.active.value, (running) => { if (running) isSidebarOpen.value = true })
onBeforeUnmount(() => help.closeHelp())

const focusMain = () => document.getElementById('main-content')?.focus()
const kioskSession = auth.kioskSession

const visibleQuickActions = computed(() => quickActions.filter(qa => auth.offers(qa.route)))
const quickGroups = computed(() => QUICK_GROUPS
  .map(id => ({ id, items: visibleQuickActions.value.filter(qa => qa.group === id) }))
  .filter(group => group.items.length))

const endViewAs = async () => {
  try {
    await auth.setViewAs(null)
    router.push('/admin/roles')
  } catch {}
}
const visibleMenu = computed(() => menuFor(auth.offers))

useIdleLogout({
  minutes: () => auth.appSettings.value.idle_logout_minutes,
  isEnabled: () => auth.isLoggedIn.value && !auth.kioskSession.value,
  onIdle: async () => {
    await auth.logout()
    router.push({ name: 'login', query: { expired: '1' } })
  }
})

const route = useRoute()
const hiddenHere = computed(() => auth.isHidden(route.path))
const isSidebarOpen = ref(sidebarStartsOpen(globalThis.innerWidth))

const initialSections = {}
menuStructure.forEach(sec => initialSections[sec.id] = false)
const openSections = reactive(initialSections)

const toggleSidebar = () => { isSidebarOpen.value = !isSidebarOpen.value }
const toggleSection = (sectionId) => { openSections[sectionId] = !openSections[sectionId] }

const openActiveSection = () => {
  menuStructure.forEach(section => {
    const hasActiveItem = section.items.some(item => route.path.startsWith(item.match || item.route))
    if (hasActiveItem) {
      openSections[section.id] = true
    }
  })
}

const onShortcutKey = (event) => {
  if (!isShortcutKey(event) || tour.active.value || (globalThis.__eegModalStack || []).length || auth.isSubjectOnly.value) return
  event.preventDefault()
  router.push({ path: '/guides', query: { tab: 'keys' } })
}

onMounted(() => {
  openActiveSection()
  setTimeout(() => {
    tour.maybeWelcome()
  }, 800)
  window.addEventListener('keydown', onShortcutKey)
})
onBeforeUnmount(() => window.removeEventListener('keydown', onShortcutKey))
watch(() => [auth.isLoggedIn.value, auth.kioskSession.value], ([loggedIn, kiosk]) => {
  if ((!loggedIn || kiosk) && tour.active.value) tour.finish(false)
  if (!loggedIn || kiosk) help.closeHelp()
})

watch(() => route.path, (path) => {
  openActiveSection()
  if (path === '/help') help.closeHelp()
})
</script>

<style scoped>
.skip-link { position: absolute; left: var(--space-3); top: -60px; z-index: 3000; padding: var(--space-2) var(--space-4); border-radius: var(--radius); background: var(--accent); color: var(--on-accent); font-weight: var(--fw-semibold); text-decoration: none; transition: top var(--transition); }
.skip-link:focus { top: var(--space-3); }
#main-content:focus { outline: none; }
.hidden-area-banner {
  display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap; padding: var(--space-2) var(--page-pad);
  background: var(--surface-2); border-bottom: 1px solid var(--border); color: var(--text-2); font-size: var(--fs-sm);
}
.view-as-banner {
  display: flex; align-items: center; justify-content: space-between; gap: var(--space-3);
  padding: var(--space-2) var(--page-pad);
  background: var(--warning-subtle); color: var(--warning-text);
  border-bottom: 1px solid var(--warning-border, var(--border));
  font-size: var(--fs-sm); font-weight: var(--fw-medium);
}
.layout-wrapper { display: flex; height: 100vh; width: 100vw; overflow: hidden; }

.sidebar {
  width: var(--sidebar-width); flex-shrink: 0;
  display: flex; flex-direction: column;
  background-color: var(--surface);
  border-right: 1px solid var(--border);
  white-space: nowrap; overflow: hidden;
  transition: width 0.25s ease, opacity 0.2s ease, visibility 0s;
}
.sidebar-closed {
  width: 0; border-right: none; opacity: 0; visibility: hidden;
  transition: width 0.25s ease, opacity 0.2s ease, visibility 0s 0.25s;
}

.sidebar-header { height: var(--topbar-height); display: flex; align-items: center; padding: 0 var(--space-4); border-bottom: 1px solid var(--border); flex-shrink: 0; }
.app-brand-link { display: flex; align-items: center; gap: 10px; text-decoration: none; color: var(--text); }
.brand-mark { display: inline-flex; align-items: center; justify-content: center; width: 30px; height: 30px; border-radius: var(--radius); background: var(--accent); color: var(--on-accent); }
.brand-name { font-size: var(--fs-md); font-weight: var(--fw-bold); letter-spacing: -0.01em; }
.app-brand-link:hover .brand-name { color: var(--accent-text); }
.sidebar-nav { flex-grow: 1; padding: var(--space-3) 0 var(--space-5); overflow-y: auto; overflow-x: hidden; }

.nav-caption, .section-toggle {
  font-size: var(--fs-xs); font-weight: var(--fw-semibold); letter-spacing: 0.05em; text-transform: uppercase; color: var(--text-muted);
}
.nav-caption { padding: var(--space-1) var(--space-4) var(--space-2); }
.quick-actions .nav-caption:not(:first-child) { margin-top: var(--space-3); }

.quick-actions { display: flex; flex-direction: column; gap: 2px; padding: 0 var(--space-2) var(--space-3); margin-bottom: var(--space-2); border-bottom: 1px solid var(--border); }
.quick-action {
  display: flex; align-items: center; gap: 10px;
  padding: 6px var(--space-2); border-radius: var(--radius);
  color: var(--text-2); text-decoration: none; font-weight: var(--fw-medium);
  transition: background-color var(--transition), color var(--transition);
}
.quick-action:hover { background: var(--surface-3); color: var(--text); }
.quick-action.is-active { background: var(--accent-subtle); color: var(--accent-text); font-weight: var(--fw-semibold); }
.qa-icon { display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px; border-radius: var(--radius-sm); font-size: var(--fs-xs); color: var(--on-accent); flex-shrink: 0; }
.qa-success { background: var(--success); }
.qa-accent { background: var(--accent); }
.qa-danger { background: var(--danger); }
.qa-neutral { background: var(--surface-3); color: var(--text-2); }

.nav-section { padding: 0 var(--space-2); }
.section-toggle {
  width: 100%; display: flex; justify-content: space-between; align-items: center;
  padding: 10px var(--space-2) 6px; background: none; border: none; cursor: pointer; font-family: inherit;
  border-radius: var(--radius-sm);
}
.section-toggle:hover { color: var(--text); }
.chevron { transition: transform var(--transition); }
.chevron.is-open { transform: rotate(90deg); }

.section-links { display: flex; flex-direction: column; gap: 1px; padding-bottom: var(--space-1); }
.nav-link {
  display: block; padding: 6px var(--space-3) 6px 14px; border-radius: var(--radius);
  color: var(--text-2); text-decoration: none; font-size: var(--fs-base);
  overflow: hidden; text-overflow: ellipsis;
  transition: background-color var(--transition), color var(--transition);
}
.nav-link:hover { background-color: var(--surface-3); color: var(--text); }
.active-nav-link { background-color: var(--accent-subtle); color: var(--accent-text); font-weight: var(--fw-semibold); }

.main-content { flex-grow: 1; display: flex; flex-direction: column; background-color: var(--bg); min-width: 0; }
.top-bar {
  height: var(--topbar-height); flex-shrink: 0;
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 var(--space-5);
  background-color: var(--surface);
  border-bottom: 1px solid var(--border);
}
.header-actions { display: flex; gap: var(--space-3); align-items: center; }
.kiosk-wrapper { min-height: 100vh; background: var(--bg); padding: var(--space-5) var(--page-pad); overflow-y: auto; }

.page-container { padding: var(--space-6) var(--page-pad); flex-grow: 1; overflow-y: auto; }
</style>
