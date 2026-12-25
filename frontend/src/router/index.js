import { createRouter, createWebHistory } from 'vue-router'
import MainLayout from '@/layouts/MainLayout.vue'
import HomeView from '@/views/HomeView.vue'
import { useAuth } from '@/composables/useAuth'
import { askBeforeLeaving, hasUnsaved } from '@/composables/useUnsaved'
import { isSubjectPath } from '@/utils/permissions'
import { invitedMayOpen } from '@/utils/invitation'
import { isSame } from '@/utils/values'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/auth/LoginView.vue'),
      meta: { public: true }
    },
    {
      path: '/join/:code?',
      name: 'join',
      component: () => import('@/views/auth/JoinView.vue'),
      meta: { public: true }
    },
    {
      path: '/two-factor',
      name: 'two-factor',
      component: () => import('@/views/auth/TwoFactorSetupView.vue')
    },
    {
      path: '/change-password',
      name: 'change-password',
      component: () => import('@/views/auth/ChangePasswordView.vue')
    },
    {
      path: '/',
      component: MainLayout,
      children: [
        { 
          path: '', 
          name: 'home', 
          component: HomeView 
        },
        { 
          path: 'events', 
          component: () => import('@/views/events/EventManagementView.vue') 
        },
        {
          path: 'events/templates',
          redirect: '/events/page-groups'
        },
        {
          path: 'events/assistant',
          redirect: '/events'
        },
        { 
          path: 'events/page-groups', 
          component: () => import('@/views/events/PageGroupView.vue') 
        },
        { 
          path: 'events/pages', 
          component: () => import('@/views/events/PageManagerView.vue') 
        },
        { 
          path: 'events/components', 
          component: () => import('@/views/events/ComponentManagerView.vue') 
        },
        {
          path: 'events/page-groups/:id',
          component: () => import('@/views/events/PageView.vue'),
          props: { kind: 'page_group' }
        },
        {
          path: 'events/pages/:id',
          component: () => import('@/views/events/PageView.vue'),
          props: { kind: 'page' }
        },
        { 
          path: 'events/:id', 
          meta: { keep: true },
          component: () => import('@/views/events/EventDetailView.vue') 
        },
        { 
          path: 'stimuli/playlists', 
          component: () => import('@/views/stimuli/PlaylistView.vue') 
        },
        { 
          path: 'stimuli/items', 
          component: () => import('@/views/stimuli/StimulusView.vue') 
        },
        { 
          path: 'triggers/groups', 
          component: () => import('@/views/triggers/TriggerGroupView.vue') 
        },
        { 
          path: 'triggers/pairs', 
          component: () => import('@/views/triggers/TriggerPairView.vue') 
        },
        { 
          path: 'triggers/definitions', 
          component: () => import('@/views/triggers/TriggerDefinitionView.vue') 
        },
        { 
          path: 'metadata/registry', 
          component: () => import('@/views/metadata/MetaDataRegistryView.vue') 
        },
        { 
          path: 'metadata/groups', 
          component: () => import('@/views/metadata/MetaDataGroupView.vue') 
        },
        {
          path: 'metadata/groups/:id',
          component: () => import('@/views/metadata/FormView.vue')
        },
        { 
          path: 'metadata/definitions', 
          component: () => import('@/views/metadata/MetaDataDefinitionView.vue') 
        },
        { 
          path: 'masterdata/subjects', 
          component: () => import('@/views/masterdata/SubjectProfileView.vue') 
        },
        { 
          path: 'masterdata/locations', 
          component: () => import('@/views/masterdata/LocationView.vue') 
        },
        { 
          path: 'masterdata/device-models', 
          component: () => import('@/views/masterdata/DeviceModelView.vue') 
        },
        { 
          path: 'masterdata/manufacturers', 
          component: () => import('@/views/masterdata/ManufacturerView.vue') 
        },
        { 
          path: 'masterdata/frequency-bands', 
          component: () => import('@/views/masterdata/FrequencyBandView.vue') 
        },
        { 
          path: 'masterdata/eeg-channels', 
          component: () => import('@/views/masterdata/EEGChannelView.vue') 
        },
        {
          path: 'masterdata/modalities',
          component: () => import('@/views/masterdata/ModalityView.vue')
        },
        { 
          path: 'masterdata/component-types',
          redirect: '/events/components'
        },
        { 
          path: 'categories/:categoryType', 
          component: () => import('@/views/categories/CategoryManagerView.vue'),
          props: true 
        },
        {
          path: 'sessions/list',
          component: () => import('@/views/session/SessionsView.vue')
        },
        {
          path: 'sessions/launcher',
          redirect: (to) => ({ path: '/sessions/list', query: to.query })
        },
        { 
          path: 'sessions/runner', 
          meta: { calm: true },
          component: () => import('@/views/session/SessionRunnerView.vue') 
        },
        { 
          path: 'sessions/control', 
          meta: { fill: true },
          component: () => import('@/views/session/SessionControlView.vue') 
        },
        {
          path: 'sessions/devices',
          meta: { fill: true },
          component: () => import('@/views/session/DevicesView.vue')
        },
        {
          path: 'sessions/heartrate',
          redirect: (to) => ({ path: '/sessions/devices', query: { ...to.query, signal: 'pulse' } })
        },
        {
          path: 'sessions/lsl',
          redirect: (to) => ({ path: '/sessions/devices', query: to.query })
        },
        {
          path: 'sessions/history',
          redirect: (to) => ({ path: '/sessions/list', query: to.query })
        },
        {
          path: 'sessions/export',
          component: () => import('@/views/session/SessionExportView.vue')
        },
        {
          path: 'sessions/import',
          component: () => import('@/views/session/DataImportView.vue')
        },
        {
          path: 'sessions/take-home',
          component: () => import('@/views/session/TakeHomeView.vue')
        },
        {
          path: 'sessions/analysis',
          component: () => import('@/views/session/StudyAnalysisView.vue')
        },
        {
          path: 'sessions/analysis/builder',
          component: () => import('@/views/analysis/AnalysisBuilderListView.vue')
        },
        {
          path: 'sessions/analysis/builder/:id(\\d+)',
          component: () => import('@/views/analysis/AnalysisBuilderView.vue')
        },
        { 
          path: 'sessions/reports/single', 
          component: () => import('@/views/session/SingleSessionReportView.vue') 
        },
        { 
          path: 'sessions/reports/combined', 
          component: () => import('@/views/session/CombinedReportView.vue'),
          props: { of: 'subject' }
        },
        { 
          path: 'sessions/reports/page-groups', 
          component: () => import('@/views/session/CombinedReportView.vue'),
          props: { of: 'page_group' }
        },
        {
          path: 'account',
          component: () => import('@/views/auth/AccountView.vue')
        },
        {
          path: 'admin/users',
          component: () => import('@/views/admin/UserManagementView.vue')
        },
        {
          path: 'admin/roles',
          component: () => import('@/views/admin/RoleManagementView.vue')
        },
        {
          path: 'admin/audit-log',
          component: () => import('@/views/admin/AuditLogView.vue')
        },
        {
          path: 'admin/mail',
          component: () => import('@/views/admin/MailView.vue')
        },
        {
          path: 'admin/settings',
          component: () => import('@/views/admin/SystemSettingsView.vue')
        },
        {
          path: 'admin/areas',
          component: () => import('@/views/admin/AreasView.vue')
        },
        {
          path: 'admin/tests',
          component: () => import('@/views/admin/TestCentreView.vue')
        },
        {
          path: 'admin/backups',
          component: () => import('@/views/admin/BackupView.vue')
        },
        {
          path: 'admin/server',
          component: () => import('@/views/admin/ServerView.vue')
        },
        {
          path: 'my-data',
          component: () => import('@/views/auth/MyDataView.vue')
        },
        {
          path: 'my-data/fill',
          meta: { calm: true },
          component: () => import('@/views/session/SessionRunnerView.vue')
        },
        {
          path: 'help',
          component: () => import('@/views/HandbookView.vue')
        },
        {
          path: 'guides',
          component: () => import('@/views/GuidesView.vue')
        },
        {
          path: 'guides/:id',
          component: () => import('@/views/GuidesView.vue')
        },
        {
          path: 'forbidden',
          name: 'forbidden',
          component: () => import('@/views/auth/ForbiddenView.vue')
        },
        {
          path: ':pathMatch(.*)*',
          name: 'not-found',
          component: () => import('@/views/NotFoundView.vue')
        }
      ]
    }
  ]
})

const only = (to, name) => (to.name === name ? true : { name })

const forGuests = (to, auth) => {
  if (to.meta.public) return true
  if (auth.participantsOnly.value) return { name: 'join' }
  return { name: 'login', query: to.fullPath !== '/' ? { next: to.fullPath } : {} }
}

const forKiosk = (to, session) => {
  if (to.path === '/sessions/runner' && isSame(to.query.sessionId, session)) return true
  let scope = 'ALL'
  try { scope = sessionStorage.getItem('kiosk-scope') || 'ALL' } catch {}
  return { path: '/sessions/runner', query: { sessionId: session, scope, kiosk: '1' } }
}

const duty = (to, auth) => {
  const user = auth.user.value
  if (user.invited) return invitedMayOpen(to, user.invitation) ? true : { name: 'join' }
  if (user.must_change_password) return only(to, 'change-password')
  if (user.two_factor?.must_set_up) return only(to, 'two-factor')
  return user.kiosk_session && !auth.switchingKiosk.value ? forKiosk(to, user.kiosk_session) : null
}

const byRights = (to, auth) => {
  const user = auth.user.value
  if (to.name === 'join') return true
  if (user.subject_only) return isSubjectPath(to.path) ? true : '/my-data'
  if (to.path.startsWith('/my-data') && !user.subject) return '/'
  return auth.canOpen(to.path) ? true : { name: 'forbidden', query: { from: to.fullPath } }
}

router.beforeEach(async (to, from) => {
  const auth = useAuth()
  if (to.path !== from.path && auth.isLoggedIn.value && hasUnsaved() && !(await askBeforeLeaving())) return false
  await auth.ensureLoaded()

  if (!auth.isLoggedIn.value) return forGuests(to, auth)
  if (to.name === 'login') return '/'
  return duty(to, auth) ?? byRights(to, auth)
})

export default router
