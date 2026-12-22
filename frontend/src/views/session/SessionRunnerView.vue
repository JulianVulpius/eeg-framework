<template>
  <div class="session-runner">
    
    <div class="runner-header">
      <div class="header-left">
        
        <div v-if="blueprint?.event_logo && !logoError" class="logo-wrapper">
          <img 
            :src="getAbsoluteUrl(blueprint.event_logo)" 
            alt="" 
            @error="logoError = true" 
            class="event-logo-img"
          />
        </div>
        
        <div class="breadcrumb">
          <span class="event-name">{{ blueprint?.event_name || '...' }}</span>
          <span class="separator">/</span>
          <span class="group-name">{{ blueprint?.page_group_name || '...' }}</span>
          <template v-if="blueprint?.event_group_name && !kiosk && !selfMode">
            <span class="separator">/</span>
            <span class="group-name">{{ blueprint.event_group_name }}</span>
          </template>
        </div>
      </div>

      <div v-if="blueprint && !isEmptyBlueprint" class="header-right">
        <router-link
          v-if="!kiosk && !selfMode"
          :to="{ path: '/sessions/control', query: { sessionId } }"
          target="_blank"
          class="btn-secondary presentation-link"
        >
          <AppIcon name="film" /> {{ $t('views.runner.open_presentation') }}
        </router-link>
        <div class="progress" data-tour="runner-progress">
          {{ $t('views.runner.page') }} {{ currentPageIndex + 1 }} / {{ blueprint.pages.length }}
        </div>
      </div>
      <button v-if="kiosk" type="button" class="kiosk-exit" :title="$t('kiosk.exit_title')" @click="exitOpen = true">
        <AppIcon name="lock" /> {{ $t('kiosk.exit_button') }}
      </button>
    </div>
    <KioskExitModal :isOpen="exitOpen" @close="exitOpen = false" @exited="onKioskExited" />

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
        </div>

        <div v-else-if="isFinished && selfMode" class="finished-state card">
          <h2>{{ $t('kiosk.finished_title') }}</h2>
          <p>{{ $t(invited ? 'invitation.finished_text' : 'my_data.finished_text') }}</p>
          <div style="margin-top: 30px; display: flex; justify-content: center; gap: 15px;">
            <button class="btn-secondary" @click="goBackFromFinished"><AppIcon name="arrowLeft" /> {{ $t('actions.back') }}</button>
            <button v-if="invited" type="button" class="btn-primary" data-testid="invitation-finish" @click="leave">{{ $t('invitation.finish') }}</button>
            <router-link v-else to="/my-data" class="btn-primary no-underline">{{ $t('my_data.back_to_my_data') }}</router-link>
          </div>
        </div>

        <div v-else-if="isFinished" class="finished-state card" data-tour="runner-finished">
          <h2>{{ $t('views.runner.finished_title') }}</h2>
          <p>{{ $t('views.runner.finished_desc') }}</p>
          
          <div style="margin-top: 30px; display: flex; gap: 15px; justify-content: center; align-items: center;">
            <button class="btn-secondary" @click="goBackFromFinished" style="margin-right: auto;">
              <AppIcon name="arrowLeft" /> {{ $t('actions.back') }}
            </button>

            <router-link :to="{ path: '/sessions/reports/single', query: { sessionId: sessionId } }" class="btn-primary no-underline">
              <AppIcon name="chart" /> {{ $t('views.runner.view_report') }}
            </router-link>
            
            <router-link to="/sessions/history" class="btn-secondary no-underline">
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
            :key="page.id" 
            v-show="index === currentPageIndex"
          >
            <div v-for="comp in page.components" :key="comp.id" class="component-wrapper">
              
              <StandardTextBlock 
                v-if="comp.type === 'TEXT_BLOCK'" 
                :ref="el => setComponentRef(el, comp.id)"
                :parameters="comp.parameters" 
              />
              
              <StandardMetadataForm 
                v-else-if="comp.type === 'METADATA_FORM'" 
                :ref="el => setComponentRef(el, comp.id)"
                :parameters="comp.parameters" 
                :form="comp.form"
                :componentId="comp.id"
                :sessionId="sessionId"
              />

              <div
                v-else-if="selfMode && (comp.type === 'RECORDING_UPLOAD' || comp.type === 'DEVICE_SETUP')"
                class="unknown-component card"
              >
                {{ $t('my_data.team_component') }}
              </div>

              <StandardRecordingUpload 
                v-else-if="comp.type === 'RECORDING_UPLOAD'" 
                :ref="el => setComponentRef(el, comp.id)"
                :parameters="comp.parameters" 
                :componentId="comp.id"
                :componentName="comp.name"
                :sessionId="sessionId"
                :eventId="blueprint.event_id"
                :pageGroupId="blueprint.page_group_id"
                :eventGroupId="blueprint.event_group_id"
              />
              
              <StandardMediaBlock
                v-else-if="comp.type === 'MEDIA'"
                :ref="el => setComponentRef(el, comp.id)"
                :parameters="comp.parameters"
                :media="comp.media"
                :active="index === currentPageIndex && !showPoster"
              />

              <StandardDocumentBlock
                v-else-if="comp.type === 'DOCUMENT'"
                :ref="el => setComponentRef(el, comp.id)"
                :parameters="comp.parameters"
                :media="comp.media"
                :componentId="comp.id"
                :sessionId="sessionId"
                :confirmedAt="comp.confirmed_at || null"
                :active="index === currentPageIndex && !showPoster"
              />

              <StandardGalleryBlock
                v-else-if="comp.type === 'GALLERY'"
                :ref="el => setComponentRef(el, comp.id)"
                :parameters="comp.parameters"
                :gallery="comp.gallery || []"
                :active="index === currentPageIndex && !showPoster"
              />

              <StandardAddonBlock
                v-else-if="comp.type === 'ADDON'"
                :ref="el => setComponentRef(el, comp.id)"
                :parameters="comp.parameters"
                :form="comp.form || null"
                :componentId="comp.id"
                :componentName="comp.name"
                :sessionId="sessionId"
                :media="comp.addon_media || []"
                :active="index === currentPageIndex && !showPoster && !isFinished"
                :selfMode="selfMode"
                @next="handleContinue"
              />

              <StandardDeviceSetup
                v-else-if="comp.type === 'DEVICE_SETUP'"
                :ref="el => setComponentRef(el, comp.id)"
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

    <div class="unified-bottom-bar" v-if="blueprint && !isEmptyBlueprint && !isFinished">
      <div class="bar-content">
        <button class="btn-secondary" @click="prevPage" :disabled="isProcessingNext || (kiosk && currentPageIndex === 0)">
          <AppIcon name="arrowLeft" /> {{ $t('actions.back') }}
        </button>
        
        <button class="btn-primary" data-tour="runner-next" @click="handleContinue" :disabled="isProcessingNext">
          <template v-if="isProcessingNext">
            {{ $t('common.saving') }}...
          </template>
          <template v-else-if="currentPageIndex === blueprint.pages.length - 1">
            {{ $t('views.runner.finish') || 'Fertigstellen' }} <AppIcon name="arrowRight" />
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
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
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
import KioskExitModal from '@/components/auth/KioskExitModal.vue'
import { useAuth } from '@/composables/useAuth'
import { holdAwake, releaseAwake } from '@/composables/useIdleLogout'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const kiosk = computed(() => !!auth.kioskSession.value)
const exitOpen = ref(false)
watch(kiosk, (on) => (on ? holdAwake('kiosk') : releaseAwake('kiosk')), { immediate: true })
onUnmounted(() => releaseAwake('kiosk'))
const onKioskExited = () => {
  exitOpen.value = false
  router.push('/sessions/launcher')
}

const selfMode = computed(() => route.path.startsWith('/my-data'))
const invited = auth.isInvited
const home = computed(() => (invited.value ? '/join' : selfMode.value ? '/my-data' : '/sessions/launcher'))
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

const setComponentRef = (el, compId) => {
  if (el) componentRefs.value[compId] = el
}

const getAbsoluteUrl = (path) => {
  if (!path) return ''
  if (path.startsWith('http')) return path
  const baseUrl = (import.meta.env.VITE_API_URL || '').replace(/\/api\/?$/, '')
  return baseUrl + path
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
      const resumeIndex = blueprint.value.resume_page_index || 0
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

const handleContinue = async () => {
  isProcessingNext.value = true
  let allValid = true
  const currentPage = blueprint.value.pages[currentPageIndex.value]

  if (currentPage.components.length === 0) {
    nextPage()
    isProcessingNext.value = false
    return
  }

  for (const comp of currentPage.components) {
    const compInstance = componentRefs.value[comp.id]
    
    if (compInstance && typeof compInstance.submit === 'function') {
      try {
        await compInstance.submit()
      } catch (e) {
        console.warn(`Validation or upload failed for component ${comp.id}:`, e)
        allValid = false
        break 
      }
    }
  }

  if (allValid) {
    nextPage()
  }
  
  isProcessingNext.value = false
}

const retryLoad = () => {
  isLoading.value = true
  loadBlueprint()
}

const pageDirty = ref(false)
const markDirty = () => { pageDirty.value = true }
const onBeforeUnload = (event) => {
  if (!pageDirty.value || isFinished.value) return
  event.preventDefault()
  event.returnValue = ''
}

const nextPage = () => {
  pageDirty.value = false
  if (currentPageIndex.value < blueprint.value.pages.length - 1) {
    currentPageIndex.value++
    window.scrollTo(0, 0)
  } else {
    isFinished.value = true
  }
}

const prevPage = () => {
  if (kiosk.value && currentPageIndex.value === 0) return
  pageDirty.value = false
  if (currentPageIndex.value > 0) {
    currentPageIndex.value--
    window.scrollTo(0, 0)
  } else {
    router.push(home.value)
  }
}

const goBackFromFinished = () => {
  isFinished.value = false
}

onMounted(() => {
  window.addEventListener('beforeunload', onBeforeUnload)
  loadBlueprint()
})
onUnmounted(() => window.removeEventListener('beforeunload', onBeforeUnload))
</script>

<style scoped>
.resume-banner {
  margin-bottom: var(--space-4); padding: var(--space-3) var(--space-4);
  background: var(--accent-subtle); color: var(--accent-text);
  border: 1px solid var(--accent-border); border-radius: var(--radius);
  font-size: var(--fs-sm);
}

.session-runner { 
  padding-bottom: 80px; 
  position: relative;
  min-height: 100%;
}

.runner-header { 
  display: flex; 
  justify-content: space-between; 
  align-items: center; 
  margin-bottom: 20px;
  padding-bottom: 15px; 
  border-bottom: 1px solid var(--border);
  position: sticky; 
  background-color: var(--bg); 
  z-index: 50; 
}

.header-left {
  display: flex; 
  align-items: center; 
  gap: 15px;
}

.poster-start { display: flex; flex-direction: column; align-items: center; gap: var(--space-5); text-align: center; }
.poster-image { max-width: 100%; max-height: 70vh; object-fit: contain; border-radius: var(--radius); }
.poster-start-btn { min-width: 180px; }

.logo-wrapper {
  height: 90px; 
  border-right: 1px solid var(--border);
  padding-right: 15px;
}

.event-logo-img {
  height: 100%; 
  max-width: 350px;
  object-fit: contain;
}

.breadcrumb { font-size: var(--fs-lg); color: var(--text); display: flex; align-items: center;}
.event-name { font-weight: bold; }
.separator { margin: 0 10px; color: var(--text-faint); }
.group-name { color: var(--text-muted); }
.header-right { display: flex; align-items: center; gap: 12px; }
.presentation-link { text-decoration: none; font-size: var(--fs-base); padding: 6px 12px; }
.progress { font-weight: bold; color: var(--accent-text); background: var(--accent-subtle); padding: 5px 12px; border-radius: var(--radius-full); font-size: var(--fs-base); }

.runner-content { position: relative; z-index: 10; }
.load-failed-actions { margin-top: var(--space-4); display: flex; justify-content: center; gap: var(--space-3); flex-wrap: wrap; }
.component-wrapper { margin-bottom: 20px; }
.finished-state { text-align: center; padding: 60px 20px; }
.empty-page, .unknown-component { text-align: center; color: var(--text-muted); }

.unified-bottom-bar {
  position: absolute; 
  bottom: 0;
  left: calc(-1 * var(--page-pad));
  right: calc(-1 * var(--page-pad));
  
  background-color: var(--surface);
  border-top: 1px solid var(--border);
  box-shadow: 0 -4px 12px rgba(15, 23, 42, 0.06);
  padding: var(--space-3) var(--page-pad);
  z-index: 100;
}

.bar-content {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.unified-bottom-bar button {
  min-width: 150px;
  font-size: var(--fs-lg);
  padding: 12px 24px;
}
.kiosk-exit { margin-left: var(--space-3); background: none; border: 1px solid var(--border); border-radius: var(--radius); color: var(--text-muted); font-size: var(--fs-xs); padding: 4px 10px; cursor: pointer; }
.kiosk-exit:hover { color: var(--text); background: var(--surface-3); }
</style>