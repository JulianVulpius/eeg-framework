<template>
  <div class="study-overview" data-testid="study-overview">
    <dl class="facts card">
      <div v-if="period"><dt>{{ $t('study.period') }}</dt><dd>{{ period }}</dd></div>
      <div v-if="place"><dt>{{ $t('master_data.location') }}</dt><dd>{{ place }}</dd></div>
      <div v-if="category"><dt>{{ $t('master_data.category') }}</dt><dd>{{ category }}</dd></div>
      <div v-for="fact in counts"
           :key="fact.key"><dt>{{ $t(fact.label) }}</dt><dd><router-link v-if="fact.to" :to="fact.to">{{ fact.value }}</router-link>
      <template v-else>{{ fact.value }}</template></dd></div>
      <div v-if="event.description" class="wide"><dt>{{ $t('common.description') }}</dt><dd class="text">{{ event.description }}</dd></div>
    </dl>
    <RoadmapCard :studies="[event]" :roadmap="roadmap" :loading="loading" :failed="failed" within @retry="load" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import RoadmapCard from '@/components/home/RoadmapCard.vue'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'

const props = defineProps({
  event: { type: Object, required: true },
  locations: { type: Array, default: () => [] },
  categories: { type: Array, default: () => [] },
  tabs: { type: Array, default: () => [] }
})

const { t } = useI18n()
const auth = useAuth()
const { formatDay } = useFormatters()
const roadmap = ref(null)
const loading = ref(true)
const failed = ref(false)

const day = (value) => (value ? formatDay(String(value)) : '')
const period = computed(() => {
  const [from, to] = [day(props.event.event_start), day(props.event.event_end)]
  if (from && to) return t('common.range', { from, to })
  if (from) return t('study.from', { day: from })
  return to ? t('study.until', { day: to }) : ''
})
const nameIn = (list, id) => list.find(entry => entry.id === id)?.name || ''
const place = computed(() => nameIn(props.locations, props.event.location))
const category = computed(() => nameIn(props.categories, props.event.category))

const step = (key) => roadmap.value?.steps?.find(entry => entry.key === key) || {}
const tab = (key) => (props.tabs.includes(key) ? { query: { tab: key } } : null)
const counts = computed(() =>
  !roadmap.value
    ? []
    : [
        { key: 'groups', label: 'views.events.tab_groups', value: step('design').groups || 0, to: tab('design') },
        { key: 'subjects', label: 'views.events.tab_subjects', value: step('subjects').assigned || 0, to: tab('subjects') },
        step('sessions').expected && {
          key: 'sessions',
          label: 'nav.sessions',
          value: t('study_subjects.progress', { done: step('sessions').complete || 0, expected: step('sessions').expected }),
          to: auth.offers('/sessions/list') ? { path: '/sessions/list', query: { study: props.event.id } } : null
        }
      ].filter(Boolean)
)

const load = async () => {
  loading.value = true
  failed.value = false
  try {
    roadmap.value = (await api.get(`events/${props.event.id}/roadmap/`, { hideToast: true, silentErrors: true, timeout: 30000 })).data
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}
onMounted(load)
</script>

<style scoped>
.facts { display: flex; flex-wrap: wrap; gap: var(--space-4) var(--space-8, 48px); margin: 0 0 var(--space-4); padding: var(--space-4) var(--space-5);
  }
.facts dt { color: var(--text-muted); font-size: var(--fs-sm); }
.facts dd { margin: 2px 0 0; font-weight: var(--fw-semibold); }
.facts .wide { flex: 1 1 100%; }
.facts .text { font-weight: normal; white-space: pre-wrap; max-width: 90ch; }
</style>
