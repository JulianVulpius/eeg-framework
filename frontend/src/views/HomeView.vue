<template>
  <div class="dashboard-home">
    <header class="dashboard-header">
      <h1 class="page-title">{{ $t('search.home') }}</h1>
      <p v-if="!hasRoadmap" class="page-lead" data-testid="home-hint">{{ $t(mayDoNothing ? 'dashboard.no_role' : 'dashboard.welcome_text') }}</p>
    </header>

    <BackupReminder v-if="auth.can('backups', 'view')" />
    <template v-if="hasRoadmap">
      <MyStudies v-if="studies.length > 1" v-model="eventId" :studies="studies" :own="own" :progress="progress" />
      <RoadmapCard :studies="studies" :roadmap="progress[eventId] || null" :loading="loading" :failed="failed" @retry="load" />
    </template>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import BackupReminder from '@/components/home/BackupReminder.vue'
import MyStudies from '@/components/home/MyStudies.vue'
import RoadmapCard from '@/components/home/RoadmapCard.vue'
import api from '@/services/api'
import { menuFor } from '@/config/menuConfig.js'
import { useAuth } from '@/composables/useAuth'
import { useStudyMemory } from '@/composables/useStudyMemory'
import { STUDY_LIMIT, chooseStudy } from '@/utils/studies/roadmap'

const QUIET = { hideToast: true, silentErrors: true }
const { recallStudy, rememberStudy } = useStudyMemory()

const auth = useAuth()
const mayDoNothing = computed(() => !menuFor(auth.offers).length)
const hasRoadmap = computed(() => auth.canOpen('/events'))
const studies = ref([])
const own = ref(true)
const eventId = ref(null)
const progress = ref({})
const loading = ref(true)
const failed = ref(false)
let left = false

const loadProgress = async (id) => {
  if (!progress.value[id]) progress.value = { ...progress.value, [id]: (await api.get(`events/${id}/roadmap/`, { ...QUIET, timeout: 30000 })).data }
}

const choose = async (id) => {
  if (!id) return
  failed.value = false
  loading.value = !progress.value[id]
  try {
    await loadProgress(id)
  } catch {
    if (eventId.value === id) failed.value = true
  } finally {
    if (eventId.value === id) loading.value = false
  }
}

const load = async () => {
  loading.value = true
  failed.value = false
  try {
    const answer = (await api.get('events/mine/', QUIET)).data
    studies.value = answer.studies
    own.value = answer.own
    eventId.value = chooseStudy(studies.value, recallStudy(studies.value))
    await choose(eventId.value)
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
  for (const study of studies.value.slice(0, STUDY_LIMIT)) {
    if (left || studies.value.length < 2) return
    await loadProgress(study.id).catch(() => {})
  }
}

watch(eventId, (id, before) => {
  if (before === null || id === null) return
  rememberStudy(id)
  choose(id)
})
onMounted(() => { if (hasRoadmap.value) load() })
onBeforeUnmount(() => { left = true })
</script>

<style scoped>
.dashboard-home { max-width: 1200px; }
</style>
