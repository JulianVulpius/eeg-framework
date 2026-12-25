<template>
  <div class="session-runner">
    
    <header class="runner-header">
      <div
        v-if="blueprint && !isEmptyBlueprint" class="runner-bar" role="progressbar" :aria-label="$t('views.runner.progress')"
        aria-valuemin="0" aria-valuemax="100" :aria-valuenow="percent"
      ><span :style="{ width: `${percent}%` }"></span></div>
      <div class="runner-head">
        <div class="header-left">
          <img
            v-if="blueprint?.event_logo && !logoError" :src="getAbsoluteUrl(blueprint.event_logo)" alt=""
            class="event-logo-img" @error="logoError = true"
          />
          <span class="event-name">{{ blueprint?.event_name || '...' }}</span>
          <span class="group-name">{{ plainName(blueprint?.page_group_name) }}</span>
        </div>
        <div class="header-right">
          <span v-if="blueprint && !isEmptyBlueprint && !isFinished" class="progress" data-tour="runner-progress">
            {{ $t('views.runner.page_of', { page: currentPageIndex + 1, total: blueprint.pages.length }) }}
          </span>
          <button v-if="kiosk" type="button" class="kiosk-exit" :title="$t('kiosk.exit_title')" @click="openExit">
            <AppIcon name="lock" /> {{ $t('kiosk.exit_button') }}
          </button>
          <RunnerMenu
            v-else :session-id="sessionId" :team="!selfMode" :info="teamInfo" :pages="selfMode ? [] : blueprint?.pages || []"
            :current="isFinished ? -1 : currentPageIndex" @pause="pause" @go="goTo" @open="refreshPages"
          />
        </div>
      </div>
    </header>
    <KioskExitModal :isOpen="exitOpen" @close="exitOpen = false" />

    <div class="runner-content">
      <div v-if="isLoading" class="loading-state">
        {{ $t('common.loading') }}
      </div>

      <template v-else-if="blueprint">
        
        <div v-if="isEmptyBlueprint" class="finished-state card">
          <h2><AppIcon name="alert" tone="warn" /> {{ $t('views.runner.empty_blueprint') }}</h2>
          <div style="margin-top: 30px; display: flex; justify-content: center; align-items: center;">
            <router-link :to="home" class="btn-secondary no-underline">
              <AppIcon name="arrowLeft" /> {{ $t('actions.back') }}
            </router-link>
          </div>
        </div>

        <div v-else-if="isFinished && kiosk" class="finished-state card">
          <h2>{{ $t('kiosk.finished_title') }}</h2>
          <p>{{ $t('kiosk.finished_text') }}</p>
          <p v-if="openPages.length" class="hint" data-testid="runner-open-pages">
            {{ $t('views.runner.finished_open') }} {{ openPages.map(page => `${page.index + 1}. ${page.name}`).join(', ') }}
          </p>
        </div>

        <div v-else-if="isFinished && selfMode" class="finished-state card">
          <h2>{{ $t('kiosk.finished_title') }}</h2>
          <p>{{ $t(invited ? 'invitation.finished_text' : 'my_data.finished_text') }}</p>
          <div style="margin-top: 30px; display: flex; justify-content: center; gap: 15px;">
            <button class="btn-secondary" @click="goBackFromFinished"><AppIcon name="arrowLeft" /> {{ $t('actions.back') }}</button>
            <button v-if="invited" type="button" class="btn-primary" data-testid="invitation-finish" @click="leave">
              {{ $t('invitation.finish') }}
            </button>
            <router-link v-else to="/my-data" class="btn-primary no-underline">{{ $t('my_data.back_to_my_data') }}</router-link>
          </div>
        </div>

        <div v-else-if="isFinished" class="finished-state card" data-tour="runner-finished">
          <h2>{{ $t(openPages.length ? 'views.runner.finished_open_title' : 'views.runner.finished_title') }}</h2>
          <template v-if="openPages.length">
            <p>{{ $t('views.runner.finished_open') }}</p>
            <div class="open-pages" data-testid="runner-open-pages">
              <button v-for="page in openPages" :key="page.index" type="button" class="btn-secondary btn-sm" @click="goTo(page.index)">
                {{ page.index + 1 }}. {{ page.name }}
              </button>
            </div>
          </template>
          <p v-else>{{ $t('views.runner.finished_desc') }}</p>
          
          <div style="margin-top: 30px; display: flex; gap: 15px; justify-content: center; align-items: center;">
            <button class="btn-secondary" @click="goBackFromFinished" style="margin-right: auto;">
              <AppIcon name="arrowLeft" /> {{ $t('actions.back') }}
            </button>

            <router-link :to="{ path: '/sessions/reports/single', query: { sessionId: sessionId } }" class="btn-primary no-underline">
              <AppIcon name="chart" /> {{ $t('views.runner.view_report') }}
            </router-link>
            
            <router-link to="/sessions/list" class="btn-secondary no-underline">
              {{ $t('views.runner.back_home') }}
            </router-link>
          </div>
        </div>

        <div v-else-if="showPoster" class="poster-start card">
          <img
            :src="getAbsoluteUrl(blueprint.event_poster)"
            :alt="$t('views.runner.poster_alt', { name: blueprint.event_name })"
            class="poster-image"
            @error="showPoster = false"
          />
          <button type="button" class="btn-primary poster-start-btn" @click="showPoster = false">
            {{ $t('views.runner.start') }} <AppIcon name="arrowRight" />
          </button>
        </div>

        <div v-else class="page-container-inner" data-tour="runner-page" @input="markDirty" @change="markDirty">
          <div v-if="resumedAt !== null && resumedAt === currentPageIndex" class="resume-banner">
            <AppIcon name="refresh" :size="14" /> {{ $t('views.runner.resumed_at', { page: resumedAt + 1 }) }}
          </div>
          <div 
            v-for="(page, index) in blueprint.pages" 
            :key="index" 
            v-show="index === currentPageIndex"
          >
            <div v-for="comp in page.components" :key="placeOf(comp)" class="component-wrapper" :class="{ 'is-wide': WIDE.includes(comp.type) }">
              
              <StandardTextBlock 
                v-if="comp.type === 'TEXT_BLOCK'" 
                :ref="el => setComponentRef(el, placeOf(comp))"
                :parameters="comp.parameters" 
              />
              
              <StandardMetadataForm 
                v-else-if="comp.type === 'METADATA_FORM'" 
                :ref="el => setComponentRef(el, placeOf(comp))"
                :parameters="comp.parameters" 
                :form="comp.form"
                :componentId="comp.id"
                :repeat="comp.repeat || 0"
                :sessionId="sessionId"
              />

              <div
                v-else-if="selfMode && ['RECORDING_UPLOAD', 'DEVICE_SETUP', 'PRESENTATION'].includes(comp.type)"
                class="unknown-component card"
              >
                {{ $t('my_data.team_component') }}
              </div>

              <StandardRecordingUpload 
                v-else-if="comp.type === 'RECORDING_UPLOAD'" 
                :ref="el => setComponentRef(el, placeOf(comp))"
                :parameters="comp.parameters" 
                :componentId="comp.id"
                :repeat="comp.repeat || 0"
                :componentName="comp.name"
                :sessionId="sessionId"
                :eventId="blueprint.event_id"
                :pageGroupId="blueprint.page_group_id"
                :eventGroupId="blueprint.event_group_id"
              />
              
              <StandardGalleryBlock
                v-else-if="comp.type === 'MEDIA' && comp.gallery"
                :ref="el => setComponentRef(el, placeOf(comp))"
                :parameters="comp.parameters"
                :gallery="comp.gallery"
                :active="index === currentPageIndex && !showPoster"
              />

              <StandardMediaBlock
                v-else-if="comp.type === 'MEDIA'"
                :ref="el => setComponentRef(el, placeOf(comp))"
                :parameters="comp.parameters"
                :media="comp.media"
                :active="index === currentPageIndex && !showPoster"
              />

              <StandardDocumentBlock
                v-else-if="comp.type === 'DOCUMENT'"
                :ref="el => setComponentRef(el, placeOf(comp))"
                :parameters="comp.parameters"
                :media="comp.media"
                :componentId="comp.id"
                :repeat="comp.repeat || 0"
                :sessionId="sessionId"
                :confirmedAt="comp.confirmed_at || null"
                :active="index === currentPageIndex && !showPoster"
              />

              <StandardAddonBlock
                v-else-if="comp.type === 'ADDON'"
                :ref="el => setComponentRef(el, placeOf(comp))"
                :parameters="comp.parameters"
                :form="comp.form || null"
                :componentId="comp.id"
                :repeat="comp.repeat || 0"
                :componentName="comp.name"
                :sessionId="sessionId"
                :media="comp.addon_media || []"
                :active="index === currentPageIndex && !showPoster && !isFinished"
                :selfMode="selfMode"
                @next="handleContinue"
              />

              <StandardPresentation
                v-else-if="comp.type === 'PRESENTATION'"
                :ref="el => setComponentRef(el, placeOf(comp))"
                :presentation="comp.presentation"
                :shown="!!comp.shown"
                :required="comp.parameters?.required !== false"
                :mayOpen="!kiosk"
                @open="openPresentation(comp)"
              />

              <StandardDeviceSetup
                v-else-if="comp.type === 'DEVICE_SETUP'"
                :ref="el => setComponentRef(el, placeOf(comp))"
                :parameters="comp.parameters"
                :componentId="comp.id"
                :sessionId="sessionId"
                :eventId="blueprint.event_id"
                :pageGroupId="blueprint.page_group_id"
                :eventGroupId="blueprint.event_group_id"
              />

              <div v-else class="unknown-component card">
                <AppIcon name="alert" tone="warn" /> {{ $t('views.runner.unknown_component') }}: {{ comp.type }}
              </div>
              
            </div>

            <div v-if="page.components.length === 0" class="empty-page card">
              <p>{{ $t('views.runner.empty_page') }}</p>
            </div>
          </div>
        </div>

      </template>

      <div v-else class="finished-state card" role="alert" data-testid="runner-load-failed">
        <h2>{{ $t(sessionId ? 'views.runner.load_failed' : 'views.runner.no_session') }}</h2>
        <p class="hint">{{ $t(sessionId ? 'views.runner.load_failed_hint' : 'views.runner.no_session_hint') }}</p>
        <div class="load-failed-actions">
          <button v-if="sessionId" type="button" class="btn-primary" @click="retryLoad">{{ $t('views.runner.retry') }}</button>
          <router-link v-if="!kiosk" :to="home" class="btn-secondary no-underline">
            <AppIcon name="arrowLeft" /> {{ $t('actions.back') }}
          </router-link>
        </div>
      </div>
    </div>

    <div class="unified-bottom-bar" v-if="blueprint && !isEmptyBlueprint && !isFinished && !showPoster">
      <div class="bar-content">
        <button class="btn-secondary" @click="prevPage" :disabled="isProcessingNext || (kiosk && currentPageIndex === 0)">
          <AppIcon name="arrowLeft" /> {{ $t('actions.back') }}
        </button>
        
        <button class="btn-primary" data-tour="runner-next" @click="handleContinue" :disabled="isProcessingNext">
          <template v-if="isProcessingNext">
            {{ $t('common.saving') }}
          </template>
          <template v-else-if="currentPageIndex === blueprint.pages.length - 1">
            {{ $t('views.runner.finish') }} <AppIcon name="arrowRight" />
          </template>
          <template v-else>
            {{ $t('actions.continue') }} <AppIcon name="arrowRight" />
          </template>
        </button>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, computed, nextTick, watch, onMounted, onUnmounted } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import api from '@/services/api'

import StandardTextBlock from '@/components/domain/runner/StandardTextBlock.vue'
import StandardMetadataForm from '@/components/domain/runner/StandardMetadataForm.vue'
import StandardRecordingUpload from '@/components/domain/runner/StandardRecordingUpload.vue'
import StandardDeviceSetup from '@/components/domain/runner/StandardDeviceSetup.vue'
import StandardMediaBlock from '@/components/domain/runner/StandardMediaBlock.vue'
import StandardDocumentBlock from '@/components/domain/runner/StandardDocumentBlock.vue'
import StandardGalleryBlock from '@/components/domain/runner/StandardGalleryBlock.vue'
import StandardAddonBlock from '@/components/domain/runner/StandardAddonBlock.vue'
import StandardPresentation from '@/components/domain/runner/StandardPresentation.vue'
import KioskExitModal from '@/components/auth/KioskExitModal.vue'
import RunnerMenu from '@/components/domain/runner/RunnerMenu.vue'
import { useAuth } from '@/composables/useAuth'
import { setQuietToasts } from '@/composables/useToast'
import { askBeforeLeaving, useUnsaved } from '@/composables/useUnsaved'
import { holdAwake, releaseAwake } from '@/composables/useIdleLogout'
import { useFormatters } from '@/composables/useFormatters'
import { plainName } from '@/utils/names'

const { t } = useI18n()
const { getAbsoluteUrl } = useFormatters()
const route = useRoute()
const router = useRouter()
const auth = useAuth()

const kiosk = computed(() => !!auth.kioskSession.value)
const exitOpen = ref(false)
watch(kiosk, (on) => (on ? holdAwake('kiosk') : releaseAwake('kiosk')), { immediate: true })
onUnmounted(() => releaseAwake('kiosk'))
const openExit = async () => { if (await askBeforeLeaving()) exitOpen.value = true }

const selfMode = computed(() => route.path.startsWith('/my-data'))
const invited = auth.isInvited
const home = computed(() => {
  if (invited.value) return '/join'
  return selfMode.value ? '/my-data' : '/sessions/list'
})
const pause = () => router.push(home.value)
const WIDE = ['ADDON', 'MEDIA', 'DOCUMENT', 'RECORDING_UPLOAD', 'DEVICE_SETUP', 'PRESENTATION']
const leave = async () => {
  await auth.refresh()
  router.push('/join')
}

const sessionId = route.query.sessionId
const scope = selfMode.value ? 'SUBJECT' : (route.query.scope || 'ALL')

const blueprint = ref(null)
const isLoading = ref(true)
const isFinished = ref(false)
const isEmptyBlueprint = ref(false)
const currentPageIndex = ref(0)
const isProcessingNext = ref(false)
const componentRefs = ref({})

const logoError = ref(false)
const showPoster = ref(false)
const resumedAt = ref(null)

const percent = computed(() => {
  const total = blueprint.value?.pages?.length || 0
  if (!total) return 0
  return isFinished.value ? 100 : Math.round((currentPageIndex.value + 1) / total * 100)
})
const teamInfo = computed(() => [blueprint.value?.subject_identifier, blueprint.value?.event_group_name].filter(Boolean).join(' · '))
const showFirstError = async () => {
  await nextTick()
  const visible = [...document.querySelectorAll('.runner-content .inline-error-message')].find(el => el.offsetParent)
  const place = visible?.closest('.form-group, tr, .component-wrapper')
  const shown = place?.classList.contains('error-row') ? place.previousElementSibling : place
  shown?.scrollIntoView({ block: 'center' })
}
const toStart = () => nextTick(() => document.querySelector('.session-runner')?.closest('.page-container, .kiosk-wrapper')?.scrollTo(0, 0))

const placeOf = (comp) => `${comp.id}:${comp.repeat || 0}`
const setComponentRef = (el, place) => {
  if (el) componentRefs.value[place] = el
}


const loadBlueprint = async () => {
  if (!sessionId) {
    isLoading.value = false
    return
  }
  try {
    const response = await api.get(`sessions/${sessionId}/blueprint/?scope=${scope}`)
    blueprint.value = response.data
    
    logoError.value = false
    
    if (blueprint.value.pages.length === 0) {
      isEmptyBlueprint.value = true
    } else {
      const cameFrom = Number(route.query.page) || 0
      if (cameFrom > 0 && cameFrom <= blueprint.value.pages.length) {
        currentPageIndex.value = cameFrom - 1
        return
      }
      const allDone = blueprint.value.pages.every(page => page.complete)
      const resumeIndex = allDone ? 0 : blueprint.value.resume_page_index || 0
      if (resumeIndex > 0 && resumeIndex < blueprint.value.pages.length) {
        currentPageIndex.value = resumeIndex
        resumedAt.value = resumeIndex
      }
      showPoster.value = !!blueprint.value.event_poster && resumeIndex === 0 && !blueprint.value.pages[0]?.complete
    }
  } catch (error) { 
    console.error(error) 
  } finally { 
    isLoading.value = false 
  }
}

const dirtyPages = ref([])
const pageDirty = computed(() => dirtyPages.value.length > 0)
const edits = {}
const markDirty = () => {
  const index = currentPageIndex.value
  edits[index] = (edits[index] || 0) + 1
  if (!dirtyPages.value.includes(index)) dirtyPages.value.push(index)
}

const savePage = async (index = currentPageIndex.value) => {
  const seen = edits[index]
  for (const comp of blueprint.value.pages[index].components) {
    const compInstance = componentRefs.value[placeOf(comp)]
    if (typeof compInstance?.submit !== 'function') continue
    try {
      await compInstance.submit()
    } catch (e) {
      console.warn(`Validation or upload failed for component ${comp.id}:`, e)
      currentPageIndex.value = index
      showFirstError()
      return false
    }
  }
  if (edits[index] !== seen) return savePage(index)
  dirtyPages.value = dirtyPages.value.filter(entry => entry !== index)
  return true
}

const handleContinue = async () => {
  if (isProcessingNext.value) return
  isProcessingNext.value = true
  try {
    if (await savePage()) await nextPage()
  } finally {
    isProcessingNext.value = false
  }
}

const openPresentation = async (comp) => {
  if (pageDirty.value && !(await savePage())) return
  router.push({ path: '/sessions/control', query: {
    sessionId, component: comp.id, repeat: comp.repeat || 0, from: 'runner', scope, page: currentPageIndex.value + 1
  } })
}

const openPages = computed(() =>
  selfMode.value ? [] : (blueprint.value?.pages || []).map((page, index) => ({ ...page, index })).filter((page) => !page.complete)
)

const refreshPages = async () => {
  if (selfMode.value) return
  try {
    const { data } = await api.get(`sessions/${sessionId}/blueprint/?scope=${scope}`, { silentErrors: true })
    blueprint.value.pages.forEach((page, index) => { page.complete = data.pages[index]?.complete ?? page.complete })
  } catch (error) { console.warn('The state of the pages is not up to date:', error) }
}

const goTo = async (index) => {
  if (index !== currentPageIndex.value && !(await askBeforeLeaving())) return
  isFinished.value = false
  showPoster.value = false
  resumedAt.value = null
  currentPageIndex.value = index
  toStart()
}

const retryLoad = () => {
  isLoading.value = true
  loadBlueprint()
}

useUnsaved(() => pageDirty.value && !isFinished.value, {
  text: t('unsaved.runner'),
  save: async () => { for (const index of [...dirtyPages.value]) if (!(await savePage(index))) throw new Error('page not complete') },
  discard: () => { dirtyPages.value = [] }
})

const nextPage = async () => {
  if (currentPageIndex.value < blueprint.value.pages.length - 1) {
    currentPageIndex.value++
    toStart()
    return
  }
  await api.post(`sessions/${sessionId}/finish/`, null, { hideToast: true, silentErrors: true })
    .catch(error => console.warn('The end of the session was not stored:', error))
  await refreshPages()
  isFinished.value = true
}

const prevPage = () => {
  if (kiosk.value && currentPageIndex.value === 0) return
  if (currentPageIndex.value > 0) {
    currentPageIndex.value--
    toStart()
  } else {
    router.push(home.value)
  }
}

const goBackFromFinished = () => {
  isFinished.value = false
}

onMounted(() => {
  setQuietToasts(true)
  loadBlueprint()
})
onUnmounted(() => setQuietToasts(false))
</script>

<style scoped>
.resume-banner {
  margin-bottom: var(--space-4); padding: var(--space-3) var(--space-4);
  background: var(--accent-subtle); color: var(--accent-text);
  border: 1px solid var(--accent-border); border-radius: var(--radius);
  font-size: var(--fs-sm);
}

.session-runner { min-height: 100%; display: flex; flex-direction: column; }

.runner-header { position: sticky; top: 0; z-index: 90; background: var(--surface); border-bottom: 1px solid var(--border); }
.runner-bar { height: 4px; background: var(--surface-3); }
.runner-bar span { display: block; height: 100%; background: var(--accent); transition: width var(--transition); }
.runner-head { max-width: 1200px; margin: 0 auto; padding: var(--space-2) var(--page-pad); min-height: 48px; display: flex;
  justify-content: space-between; align-items: center; gap: var(--space-3); }
.header-left { display: flex; align-items: center; gap: var(--space-3); min-width: 0; font-size: var(--fs-sm); color: var(--text-muted); }
.event-logo-img { height: 32px; max-width: 160px; object-fit: contain; }
.event-name { font-weight: var(--fw-semibold); color: var(--text); }
.header-left span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.header-right { display: flex; align-items: center; gap: var(--space-3); flex-shrink: 0; }
.progress { font-size: var(--fs-sm); color: var(--text-muted); font-variant-numeric: tabular-nums; }

.poster-start { display: flex; flex-direction: column; align-items: center; gap: var(--space-5); text-align: center; }
.poster-image { max-width: 100%; max-height: 70vh; object-fit: contain; border-radius: var(--radius); }
.poster-start-btn { min-width: 180px; }

.runner-content { flex: 1; width: 100%; max-width: 1200px; margin: 0 auto; padding: var(--space-6) var(--page-pad); }
.load-failed-actions { margin-top: var(--space-4); display: flex; justify-content: center; gap: var(--space-3); flex-wrap: wrap; }
.component-wrapper, .resume-banner, .finished-state { max-width: 760px; margin-inline: auto; }
.component-wrapper { margin-bottom: 20px; }
.component-wrapper.is-wide { max-width: none; }
.finished-state { text-align: center; padding: 60px 20px; }
.open-pages { display: flex; flex-wrap: wrap; justify-content: center; gap: var(--space-2); margin-top: var(--space-3); }
.empty-page, .unknown-component { text-align: center; color: var(--text-muted); }

.unified-bottom-bar { position: sticky; bottom: 0; z-index: 80; background: var(--surface); border-top: 1px solid var(--border); }
.bar-content { max-width: calc(760px + 2 * var(--page-pad)); margin: 0 auto; padding: var(--space-3) var(--page-pad); display: flex;
  justify-content: space-between; gap: var(--space-3); }
.unified-bottom-bar button { min-width: 150px; font-size: var(--fs-lg); padding: 12px 24px; }
@media (max-width: 560px) {
  .group-name { display: none; }
  .unified-bottom-bar button { min-width: 0; flex: 1; padding-inline: var(--space-3); }
  .runner-content { padding-block: var(--space-4); }
}
.kiosk-exit { background: none; border: 1px solid var(--border); border-radius: var(--radius); color: var(--text-muted); font-size: var(--fs-xs);
  padding: 4px 10px; cursor: pointer; }
.kiosk-exit:hover { color: var(--text); background: var(--surface-3); }
</style>