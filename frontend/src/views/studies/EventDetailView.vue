<template>
  <div class="event-detail-view">
    <div class="header-area">
      <BaseBreadcrumb :items="[{ label: $t('nav.events'), route: '/events' }, { label: event?.name || $t('common.loading') }]" />
      <h1>{{ event?.name }} <span v-if="event?.is_practice" class="badge badge-neutral">{{ $t('tour.practice_badge') }}</span></h1>
    </div>

    <p v-if="missing" class="note note-danger" role="alert">{{ $t('flow.not_found') }}</p>
    <p v-else-if="!event" class="loading-state">{{ $t('common.loading') }}</p>
    <template v-else>
      <BaseTabs :modelValue="active" :tabs="tabs" :label="$t('views.events.tabs_label')" id-prefix="study" @update:modelValue="choose" />
      <div :id="panelIdFor('study')" class="tab-content" role="tabpanel" :aria-labelledby="tabIdFor('study', active)" tabindex="0">
        <StudyOverview v-if="active === 'overview'" :event="event" :locations="locations" :categories="categories" :tabs="tabs.map(tab => tab.key)" />
        <StudyDesign v-else-if="active === 'design'" :event="event" :groups="groups" :appointments="appointments" :devices="devices"
                     @event="loadEvent" @groups="loadGroups" @library="loadAppointments" />
        <EventSubjectsTab v-else-if="active === 'subjects'" :eventId="eventId" :eventGroups="groups"
                          :canEdit="can('subjects')" :canAdd="can('subjects') || auth.can('sessions', 'edit', { event: eventId })"
                          :canDelete="can('subjects', 'delete')" />
        <div v-else-if="active === 'team'" class="team">
          <EventStaffTab v-if="can('staff', 'view')" :key="roleChanges" :eventId="eventId" :eventGroups="groups" :canEdit="can('staff')" />
          <EventRolesTab v-if="can('roles', 'view')" :eventId="eventId" :canEdit="can('roles')" @changed="roleChanges++" />
        </div>
        <StudyDetails v-else-if="active === 'details'" :event="event" :locations="locations" :categories="categories" @event="loadEvent" />
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import EventRolesTab from '@/components/domain/studies/EventRolesTab.vue'
import EventStaffTab from '@/components/domain/studies/EventStaffTab.vue'
import EventSubjectsTab from '@/components/domain/studies/EventSubjectsTab.vue'
import StudyDesign from '@/components/domain/studies/StudyDesign.vue'
import StudyDetails from '@/components/domain/studies/StudyDetails.vue'
import StudyOverview from '@/components/domain/studies/StudyOverview.vue'
import BaseBreadcrumb from '@/components/ui/BaseBreadcrumb.vue'
import BaseTabs from '@/components/ui/BaseTabs.vue'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useStudyMemory } from '@/composables/useStudyMemory'
import { askBeforeLeaving } from '@/composables/useUnsaved'
import { panelIdFor, tabIdFor } from '@/utils/ui/tabs'

const PARTS = {
  overview: [],
  design: ['flow', 'groups', 'phases', 'devices'],
  subjects: ['subjects'],
  team: ['staff', 'roles'],
  details: ['general', 'media', 'gallery']
}

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const auth = useAuth()
const eventId = route.params.id
const can = (part, level = 'edit') => auth.can(`studies.${part}`, level, { event: eventId })

const event = ref(null)
const missing = ref(false)
const groups = ref([])
const appointments = ref([])
const devices = ref([])
const categories = ref([])
const locations = ref([])
const roleChanges = ref(0)

const tabs = computed(() => Object.entries(PARTS)
  .filter(([, parts]) => !parts.length || parts.some(part => can(part, 'view')))
  .map(([key]) => ({ key, label: t(`study.tabs.${key}`) })))
const active = computed(() => (tabs.value.some(tab => tab.key === route.query.tab) ? route.query.tab : 'overview'))
const choose = async (key) => {
  if (key === active.value || !(await askBeforeLeaving())) return
  router.replace({ query: { ...route.query, tab: key } })
}

const finish = async (done) => {
  await nextTick()
  if (typeof done === 'function') await done()
}
const loadEvent = async (done) => {
  try {
    event.value = (await api.get(`events/${eventId}/`, { silentErrors: !event.value })).data
  } catch (error) {
    if (event.value) reportApiError(error)
    else missing.value = true
  }
  await finish(done)
}
const loadGroups = async (done) => {
  try {
    groups.value = (await api.get('event-management/groups/', { params: { event: eventId } })).data
  } catch (error) { reportApiError(error) }
  await finish(done)
}
const loadAppointments = async (done) => {
  try {
    appointments.value = (await api.get('page-groups/')).data
  } catch (error) { reportApiError(error) }
  await finish(done)
}
const loadLists = async () => {
  try {
    const [kinds, places, models] = await Promise.all([api.get('category/event/'), api.get('locations/'), api.get('device-models/')])
    categories.value = kinds.data
    locations.value = places.data
    devices.value = models.data.map(model => {
      const maker = model.manufacturer_name ? ` (${model.manufacturer_name})` : ''
      const state = model.is_active ? '' : `, ${t('common.inactive')}`
      return { ...model, name: `${model.name}${maker}${state}` }
    })
  } catch (error) { reportApiError(error) }
}

const { rememberStudy } = useStudyMemory()

onMounted(async () => {
  rememberStudy(eventId)
  await Promise.all([loadGroups(), loadAppointments(), loadLists()])
  await loadEvent()
})
</script>

<style scoped>
.event-detail-view { display: flex; flex-direction: column; gap: var(--space-4); }
.header-area h1 { margin: 2px 0 0; font-size: var(--fs-2xl); }
.team { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--space-4); }
.team :deep(.panel) { min-height: 0; }
</style>
