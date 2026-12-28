<template>
  <div v-if="kioskSession || auth.isInvited.value" class="kiosk-wrapper" :class="{ 'is-calm': calm }">
    <router-view :key="$route.fullPath" />
  </div>

  <div v-else class="layout-wrapper">
    <a v-if="!calm" href="#main-content" class="skip-link" @click.prevent="focusMain">{{ $t('nav.skip_to_content') }}</a>

    <div v-if="over" class="sidebar-backdrop" data-testid="sidebar-backdrop" @click="isSidebarOpen = false"></div>
    <aside v-if="!calm" :class="['sidebar', { 'sidebar-closed': !isSidebarOpen && !fills, 'sidebar-rail': rail, 'sidebar-over': over }]"
           :aria-label="$t('nav.menu')" @keydown.esc="over && toggleSidebar()">
      <div class="sidebar-header">
        <router-link to="/" class="app-brand-link" :aria-label="$t('nav.title')">
          <span class="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="18" height="18">
              <path d="M2 12h3.5l2-5 3 10 3-14 3 13 2-4H22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"
                    stroke-linejoin="round" />
            </svg>
          </span>
          <span class="brand-name">{{ $t('nav.title') }}</span>
        </router-link>
        <button v-if="over" type="button" class="btn-icon sidebar-close" :title="$t('actions.close')" :aria-label="$t('actions.close')"
                @click="toggleSidebar">
          <AppIcon name="x" :size="18" />
        </button>
      </div>

      <nav class="sidebar-nav" data-tour="nav-menu">
        <div v-if="auth.subject.value" class="nav-section">
          <router-link to="/my-data" class="nav-link" active-class="active-nav-link">
            <AppIcon name="user" :size="17" /> <span>{{ $t('nav.my_data') }}</span>
          </router-link>
        </div>
        <div v-if="visibleMenu.length" class="nav-section">
          <router-link to="/" class="nav-link" exact-active-class="active-nav-link" :title="rail ? $t('search.home') : null">
            <AppIcon name="home" :size="17" /> <span>{{ $t('search.home') }}</span>
          </router-link>
        </div>
        <div v-for="section in visibleMenu" :key="section.id" class="nav-section" :data-tour="`menu-${section.id}`" :data-section="section.id">
          <button v-if="section.folds" type="button" class="nav-caption section-toggle" :aria-expanded="adminOpen ? 'true' : 'false'"
                  :data-testid="`menu-toggle-${section.id}`" @click="toggleAdmin">
            <span>{{ $t(section.titleKey) }}</span>
            <AppIcon name="chevronRight" class="chevron" :class="{ 'is-open': adminOpen }" :size="14" />
          </button>
          <div v-else class="nav-caption">{{ $t(section.titleKey) }}</div>
          <template v-if="!section.folds || adminOpen">
            <router-link
              v-for="item in section.items" :key="item.route" :to="item.route" class="nav-link" :class="{ 'active-nav-link': here?.item === item }"
              active-class=""
              :aria-current="here?.item === item ? 'page' : null" :title="rail ? $t(item.labelKey) : null"
            ><AppIcon :name="item.icon" :size="17" /> <span>{{ $t(item.labelKey) }}</span></router-link>
          </template>
        </div>
      </nav>
    </aside>

    <div class="main-content">
      <header v-if="!calm" class="top-bar">
        <button type="button" @click="toggleSidebar" class="btn-icon hamburger-btn" :title="$t('nav.toggle_sidebar')"
                :aria-label="$t('nav.toggle_sidebar')" :aria-expanded="isSidebarOpen ? 'true' : 'false'">
          <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
            <path d="M4 6h16M4 12h16M4 18h16" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
          </svg>
        </button>
        <div class="header-actions">
          <QuickSearch v-if="visibleMenu.length" :menu="visibleMenu" />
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

      <main id="main-content" class="page-container" :class="{ 'is-fill': fills, 'is-calm': calm }" tabindex="-1">
        <SectionTabs v-if="siblings.length" :pages="siblings" :labelKey="here.item.labelKey" />
        <router-view :key="`${$route.meta.keep ? $route.path : $route.fullPath.split('#')[0]}|${tour.state.refresh}`" />
      </main>
    </div>
    <HelpDrawer v-if="help.open.value" />
    <TourOverlay />
    <TourWelcome />
  </div>
</template>

<script setup>
import { ref, computed, defineAsyncComponent, nextTick, onBeforeUnmount, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { menuFor, placeInMenu, siblingPages } from '@/config/menuConfig.js'
import AppIcon from '@/components/ui/AppIcon.vue'
import QuickSearch from '@/components/ui/QuickSearch.vue'
import SectionTabs from '@/components/ui/SectionTabs.vue'
import LanguageSwitcher from '@/components/ui/LanguageSwitcher.vue'
import UserMenu from '@/components/accounts/UserMenu.vue'
import TourMenu from '@/components/help/TourMenu.vue'
import TourOverlay from '@/components/help/TourOverlay.vue'
import TourWelcome from '@/components/help/TourWelcome.vue'
import FullscreenButton from '@/components/ui/FullscreenButton.vue'
import LabNetworkButton from '@/components/ui/LabNetworkButton.vue'
import { isShortcutKey } from '@/utils/help/shortcuts'
import { sidebarStartsOpen } from '@/utils/ui/layout'
import { useAuth } from '@/composables/useAuth'
import { useHelpDrawer } from '@/composables/help/useHelpDrawer'
import { useIdleLogout } from '@/composables/useIdleLogout'
import { useScreenOn } from '@/composables/useScreenOn'
import { useTour } from '@/composables/help/useTour'
import { saveCompleteAnswers } from '@/composables/useUnsaved'
import { isDialogOpen } from '@/utils/ui/openDialogs'
import { wait } from '@/utils/values'

const LONGEST_SAVE_MS = 5000

const auth = useAuth()
const router = useRouter()
const tour = useTour()
const help = useHelpDrawer()
const HelpDrawer = defineAsyncComponent(() => import('@/components/help/HelpDrawer.vue'))
tour.setRouter(router)
watch(() => tour.active.value, (running) => { if (running) help.closeHelp() })
onBeforeUnmount(() => help.closeHelp())

const focusMain = () => document.getElementById('main-content')?.focus()
const kioskSession = auth.kioskSession

const endViewAs = async () => {
  try {
    await auth.setViewAs(null)
    router.push('/admin/roles')
  } catch {}
}
const visibleMenu = computed(() => menuFor(auth.offers))

useScreenOn()
useIdleLogout({
  minutes: () => auth.appSettings.value.idle_logout_minutes,
  isEnabled: () => auth.isLoggedIn.value && !auth.kioskSession.value,
  onSoon: saveCompleteAnswers,
  onIdle: async () => {
    await Promise.race([saveCompleteAnswers(), wait(LONGEST_SAVE_MS)])
    const invited = auth.isInvited.value
    await auth.logout()
    router.push(invited ? { name: 'join' } : { name: 'login', query: { expired: '1' } })
  }
})

const route = useRoute()
const hiddenHere = computed(() => auth.isHidden(route.path))
const here = computed(() => placeInMenu(visibleMenu.value, route.path))
const siblings = computed(() => (here.value && !route.meta.fill && !route.meta.calm ? siblingPages(here.value.item, route.path) : []))
const isSidebarOpen = ref(sidebarStartsOpen(globalThis.innerWidth))
const narrow = ref(!isSidebarOpen.value)
const onResize = () => { narrow.value = !sidebarStartsOpen(globalThis.innerWidth) }
const fills = computed(() => !!route.meta.fill)
const calm = computed(() => !!route.meta.calm)
const rail = computed(() => fills.value && !isSidebarOpen.value)
const over = computed(() => narrow.value && isSidebarOpen.value && !calm.value)
let openElsewhere = null
watch(fills, (now) => {
  if (now) {
    openElsewhere = isSidebarOpen.value
    if (!tour.active.value) isSidebarOpen.value = false
  } else if (openElsewhere !== null) {
    isSidebarOpen.value = openElsewhere
    openElsewhere = null
  }
}, { immediate: true })

const adminOpen = ref(false)
watch(() => here.value?.section.folds, (inside) => { if (inside) adminOpen.value = true }, { immediate: true })
const showInMenu = async (selector) => {
  await nextTick()
  document.querySelector(`.sidebar ${selector}`)?.scrollIntoView({ block: 'nearest' })
}
const showActiveLink = () => showInMenu('.active-nav-link')
const toggleAdmin = () => {
  adminOpen.value = !adminOpen.value
  if (adminOpen.value) showInMenu('[data-section="admin"]')
}
watch(() => here.value?.item.labelKey, showActiveLink, { flush: 'post' })

const toggleSidebar = () => { isSidebarOpen.value = !isSidebarOpen.value }
watch(narrow, (now) => { if (now || !fills.value) isSidebarOpen.value = !now })
watch(() => route.fullPath, () => { if (narrow.value) isSidebarOpen.value = false })
watch(() => [tour.active.value, tour.step.value?.target], ([running, target]) => {
  if (running) isSidebarOpen.value = !narrow.value || /^(nav-menu|menu-)/.test(target || '')
})

const onShortcutKey = (event) => {
  if (!isShortcutKey(event)) return
  if (calm.value || tour.active.value || isDialogOpen() || auth.isSubjectOnly.value) return
  event.preventDefault()
  router.push({ path: '/guides', query: { tab: 'keys' } })
}

onMounted(() => {
  showActiveLink()
  setTimeout(() => {
    tour.maybeWelcome()
  }, 800)
  window.addEventListener('keydown', onShortcutKey)
  window.addEventListener('resize', onResize)
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onShortcutKey)
  window.removeEventListener('resize', onResize)
})
watch(() => [auth.isLoggedIn.value, auth.kioskSession.value], ([loggedIn, kiosk]) => {
  if ((!loggedIn || kiosk) && tour.active.value) tour.finish(false)
  if (!loggedIn || kiosk) help.closeHelp()
})

watch(() => route.path, (path) => {
  if (path === '/help') help.closeHelp()
})
</script>

<style scoped>
.skip-link { position: absolute; left: var(--space-3); top: -60px; z-index: 3000; padding: var(--space-2) var(--space-4);
  border-radius: var(--radius);
  background: var(--accent); color: var(--on-accent); font-weight: var(--fw-semibold); text-decoration: none; transition: top var(--transition); }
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

.sidebar-over { position: fixed; inset: 0 auto 0 0; z-index: 910; width: min(var(--sidebar-width), 85vw); box-shadow: var(--shadow-lg); }
.sidebar-backdrop { position: fixed; inset: 0; z-index: 900; background: var(--overlay); }
.sidebar-close { margin-left: auto; }
.sidebar-header { height: var(--topbar-height); display: flex; align-items: center; padding: 0 var(--space-4); border-bottom: 1px solid var(--border);
  flex-shrink: 0; }
.app-brand-link { display: flex; align-items: center; gap: 10px; text-decoration: none; color: var(--text); }
.brand-mark { display: inline-flex; align-items: center; justify-content: center; width: 30px; height: 30px; border-radius: var(--radius);
  background: var(--accent); color: var(--on-accent); }
.brand-name { font-size: var(--fs-md); font-weight: var(--fw-bold); letter-spacing: -0.01em; }
.app-brand-link:hover .brand-name { color: var(--accent-text); }
.sidebar-nav { position: relative; flex-grow: 1; padding: var(--space-3) 0 var(--space-5); overflow-y: auto; overflow-x: hidden; }

.nav-section { padding: 0 var(--space-2); }
.nav-section + .nav-section { margin-top: var(--space-3); }
.nav-caption { padding: 4px 10px; font-size: var(--fs-xs); font-weight: var(--fw-semibold); letter-spacing: 0.05em; text-transform: uppercase;
  color: var(--text-muted); }
.section-toggle {
  display: flex; align-items: center; justify-content: space-between; width: 100%; min-height: 32px; border: none; background: none;
  border-radius: var(--radius-sm); cursor: pointer; font-family: inherit;
}
.section-toggle:hover { color: var(--text); }
.chevron { transition: transform var(--transition); }
.chevron.is-open { transform: rotate(90deg); }
.nav-link {
  display: flex; align-items: center; gap: 10px; min-height: 34px; padding: 5px 10px; border-radius: var(--radius);
  color: var(--text-2); text-decoration: none; font-weight: var(--fw-medium); transition: background-color var(--transition), color var(--transition);
}
.nav-link > .app-icon { flex: none; color: var(--text-muted); }
.nav-link > span { overflow: hidden; text-overflow: ellipsis; }
.nav-link:hover { background-color: var(--surface-3); color: var(--text); }
.active-nav-link { background-color: var(--accent-subtle); color: var(--accent-text); font-weight: var(--fw-semibold); }
.active-nav-link > .app-icon { color: inherit; }

.main-content { flex-grow: 1; display: flex; flex-direction: column; background-color: var(--bg); min-width: 0; }
.top-bar {
  height: var(--topbar-height); flex-shrink: 0;
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 var(--space-5);
  background-color: var(--surface);
  border-bottom: 1px solid var(--border);
}
.header-actions { display: flex; gap: var(--space-3); align-items: center; }
.kiosk-wrapper { flex: 1; min-width: 0; min-height: 100vh; background: var(--bg); padding: var(--space-5) var(--page-pad); overflow-y: auto; }

.page-container { position: relative; padding: var(--space-6) var(--page-pad); flex-grow: 1; min-height: 0; overflow-y: auto; }
.page-container.is-fill, .page-container.is-calm { padding: 0; }
.page-container.is-calm, .kiosk-wrapper.is-calm { scroll-padding-block: 64px 96px; }
.kiosk-wrapper.is-calm { padding: 0; height: 100vh; }

.sidebar-rail { width: 60px; }
.sidebar-rail .brand-name, .sidebar-rail .nav-caption, .sidebar-rail [data-section="admin"] { display: none; }
.sidebar-rail .sidebar-header { padding: 0; justify-content: center; }
.sidebar-rail .nav-section + .nav-section { margin-top: var(--space-2); padding-top: var(--space-2); border-top: 1px solid var(--border); }
.sidebar-rail .nav-link { justify-content: center; height: 38px; padding: 0; }
.sidebar-rail .nav-link > span { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0, 0, 0, 0); }
@media (max-width: 700px) { .sidebar-rail { display: none; } }
@media (max-width: 640px) {
  .top-bar { padding: 0 var(--space-2); }
  .header-actions { gap: var(--space-1); }
  .top-bar :deep(.fullscreen-button) { display: none; }
  .top-bar :deep(.lab-network-button .label), .top-bar :deep(.switcher-btn .lang-name), .top-bar :deep(.user-name),
  .top-bar :deep(.caret) { display: none; }
  .top-bar :deep(.user-button) { padding: 3px; border-radius: var(--radius-full); }
}
@media print {
  .layout-wrapper, .main-content { display: block; height: auto; width: auto; overflow: visible; }
  .page-container { overflow: visible; padding: 0; }
  .layout-wrapper > :not(.main-content), .top-bar { display: none; }
}
</style>
