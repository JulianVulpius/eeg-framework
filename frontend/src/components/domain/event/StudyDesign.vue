<template>
  <div class="study-design" data-testid="study-design">
    <div class="design-head">
      <p class="page-lead m-0">{{ $t('study.design_hint') }}{{ can('groups') || can('phases') ? ` ${$t('study.design_saved')}` : '' }}</p>
      <div class="header-actions">
        <TemplatePicker v-if="mayFlow" place="appointments" @added="$emit('library')" />
        <button v-if="can('groups')" type="button" class="btn-secondary" data-testid="group-new" @click="editGroup(null)">
          <AppIcon name="plus" /> {{ $t('views.events.new_group') }}
        </button>
      </div>
    </div>

    <div class="group-columns">
      <section v-for="group in columns" :key="group.id ?? 'first'" class="group" :data-group="group.name">
        <header class="group-head">
          <h3>{{ group.name }}</h3>
          <span v-if="group.id && subjectCounts" class="count">
            {{ $t('study.subjects', { n: subjectCounts[group.id] || 0 }, subjectCounts[group.id] || 0) }}
          </span>
          <RowMenu v-if="group.id && can('groups', 'edit', group)" :label="`${$t('list.more_actions')}: ${group.name}`" :actions="[
            { key: 'edit-group', icon: 'pencil', label: $t('views.events.edit_group'), run: () => editGroup(group) },
            can('groups', 'delete', group)
            && { key: 'delete-group', icon: 'trash', danger: true, label: $t('study.delete_group'), run: () => removeGroup(group) }
          ].filter(Boolean)" />
        </header>
        <p v-if="group.description" class="group-text">{{ group.description }}</p>

        <ol class="steps">
          <li v-for="(id, i) in group.page_groups" :key="id" class="step" :data-appointment="nameOf(id)">
            <div class="step-head">
              <span class="step-no" aria-hidden="true">{{ i + 1 }}</span>
              <router-link :to="builderLink(id)" class="step-name">{{ nameOf(id) }}</router-link>
              <span class="step-tools">
                <template v-if="can('phases', 'edit', group)">
                  <button type="button" class="btn-icon" :disabled="i === 0" :title="$t('flow.up')" :aria-label="`${$t('flow.up')}: ${nameOf(id)}`"
                          @click="move(group, id, -1)">
                    <AppIcon name="chevronUp" />
                  </button>
                  <button type="button" class="btn-icon" :disabled="i === group.page_groups.length - 1" :title="$t('flow.down')"
                          :aria-label="`${$t('flow.down')}: ${nameOf(id)}`" @click="move(group, id, 1)">
                    <AppIcon name="chevronDown" />
                  </button>
                </template>
                <RowMenu :label="`${$t('list.more_actions')}: ${nameOf(id)}`" :actions="stepActions(group, id)" />
              </span>
            </div>
            <p v-if="isEmpty(id)" class="step-empty" data-testid="design-empty-step">
              {{ $t('study.no_pages') }} <router-link v-if="mayCreate" :to="builderLink(id)">{{ $t('study.add_pages') }}</router-link>
            </p>
            <div v-if="configsOf(group, id).length || can('phases', 'edit', group)" class="devices">
              <button v-for="config in configsOf(group, id)" :key="config.id" type="button" class="device" :title="$t('study.device_open')"
                      data-testid="design-device" @click="device = config">
                <AppIcon name="plug" :size="13" /> {{ config.device_name }}
                <small>{{ $t('study.channels', { n: (config.expected_channels || []).length }, (config.expected_channels || []).length) }}</small>
              </button>
              <RowMenu v-if="can('phases', 'edit', group) && deviceActions(group, id).length" :text="$t('study.device')"
                       :label="`${$t('views.events.assign_device')}: ${nameOf(id)}`" testid="design-add-device" :actions="deviceActions(group, id)" />
            </div>
          </li>
        </ol>
        <p v-if="!group.page_groups.length" class="empty">{{ $t('study.no_appointments') }}</p>
        <BaseSearchSelect
          v-if="can('phases', 'edit', group)" :key="`${group.id}-${stamp}`" :options="optionsFor(group)" required
          :placeholder="$t(mayFlow && mayCreate ? 'study.add_appointment' : 'study.add_existing')"
          :creator="mayFlow && mayCreate ? createAppointment : null" data-testid="design-add" @update:modelValue="add(group, $event)"
        />
      </section>
    </div>

    <section v-if="unused.length" class="extra" data-testid="design-unused">
      <h3>{{ $t('study.unused_title') }}</h3>
      <p class="hint-text">{{ $t('study.unused_hint') }}</p>
      <div class="devices">
        <span v-for="id in unused" :key="id" class="device is-plain">{{ nameOf(id) }}
          <button v-if="can('flow')" type="button" class="btn-icon" :aria-label="`${$t('study.take_out')}: ${nameOf(id)}`"
                  :title="$t('study.take_out')" @click="takeOut(id)">
            <AppIcon name="x" :size="13" />
          </button>
        </span>
      </div>
    </section>

    <section v-if="can('devices', 'view') && (pool.length || can('devices'))" class="extra" data-testid="design-pool">
      <h3>{{ $t('study.pool_title') }}</h3>
      <p class="hint-text">{{ $t('study.pool_hint') }}</p>
      <div class="devices">
        <span v-for="entry in pool" :key="entry.id" class="device is-plain">{{ entry.name }}
          <button v-if="can('devices')" type="button" class="btn-icon" :aria-label="`${$t('study.pool_remove')}: ${entry.name}`"
                  :title="$t('study.pool_remove')" @click="removeFromPool(entry)">
            <AppIcon name="x" :size="13" />
          </button>
        </span>
        <RowMenu v-if="can('devices') && poolChoices.length" :text="$t('study.device')" :label="$t('study.pool_add')" testid="design-pool-add"
                 :actions="poolChoices" />
      </div>
    </section>

    <BaseModal :isOpen="!!groupForm" :title="$t(groupForm?.id ? 'views.events.edit_group' : 'views.events.new_group')" @close="groupForm = null">
      <form v-if="groupForm" data-testid="group-dialog" @submit.prevent="saveGroup">
        <div class="form-group">
          <label for="group-name">{{ $t('views.events.group_name') }} *</label>
          <input id="group-name" v-model="groupForm.name" type="text" class="form-control" :class="{ 'input-invalid': groupError }" />
          <BaseInputError :message="groupError" />
        </div>
        <div class="form-group">
          <label for="group-description">{{ $t('common.description') }}</label>
          <textarea id="group-description" v-model="groupForm.description" rows="2" class="form-control"></textarea>
        </div>
        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="groupForm = null">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary" data-testid="group-save">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    <PhaseDeviceDialog v-if="device" :config="device" :channels="channelsOf(device)" :canEdit="can('phases')" @close="device = null"
                       @saved="loadConfigs" @removed="device = null; loadConfigs()" />
    <RunnerPreview v-if="preview" :target="preview" @close="preview = null" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import TemplatePicker from '@/components/domain/TemplatePicker.vue'
import PhaseDeviceDialog from '@/components/domain/event/PhaseDeviceDialog.vue'
import RunnerPreview from '@/components/domain/runner/RunnerPreview.vue'
import RowMenu from '@/components/table/RowMenu.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useSaveQueue } from '@/composables/useSaveQueue'

const props = defineProps({
  event: { type: Object, required: true },
  groups: { type: Array, required: true },
  appointments: { type: Array, required: true },
  devices: { type: Array, required: true }
})
const emit = defineEmits(['library', 'groups', 'event'])

const QUIET = { hideToast: true }
const { t } = useI18n()
const router = useRouter()
const auth = useAuth()
const { requireConfirmation } = useGlobalModal()

const configs = ref([])
const subjectCounts = ref(null)
const stamp = ref(0)
const device = ref(null)
const preview = ref(null)
const groupForm = ref(null)
const groupError = ref('')

const can = (part, level = 'edit', group = null) =>
  auth.can(`studies.${part}`, level, { event: props.event.id, ...(group?.id ? { group: group.id } : {}) })
const mayFlow = computed(() => can('flow'))
const mayCreate = computed(() => auth.can('studies', 'edit'))

const columns = computed(() => {
  if (props.groups.length || !can('groups')) return props.groups
  return [{ id: null, name: t('study.first_group'), description: '', page_groups: [] }]
})
const nameOf = (id) => props.appointments.find(entry => entry.id === id)?.name || `#${id}`
const isEmpty = (id) => props.appointments.find(entry => entry.id === id)?.pages?.length === 0
const builderLink = (id) => ({ path: `/events/page-groups/${id}`, query: { from: `/events/${props.event.id}?tab=design` } })
const inStudy = computed(() => props.event.page_groups || [])
const unused = computed(() => inStudy.value.filter(id => !props.groups.some(group => group.page_groups.includes(id))))
const optionsFor = (group) =>
  props.appointments
    .filter((entry) => !group.page_groups.includes(entry.id) && (mayFlow.value || inStudy.value.includes(entry.id)))
    .map((entry) => ({ id: entry.id, name: entry.name, also: entry.description || '' }))

const poolIds = computed(() => (props.event.devices || []).map(entry => (typeof entry === 'object' ? entry.id : entry)))
const pool = computed(() => poolIds.value.map(id => props.devices.find(entry => entry.id === id)).filter(Boolean))
const poolChoices = computed(() => props.devices.filter(entry => entry.is_active && !poolIds.value.includes(entry.id))
  .map(entry => ({ key: `pool-${entry.id}`, icon: 'plug', label: entry.name, run: () => addToPool(entry.id) })))
const channelsOf = (config) => props.devices.find(entry => entry.id === config.device_model_id)?.channel_names || []
const configsOf = (group, id) => configs.value.filter(entry => entry.group === group.id && entry.page_group_id === id)
const deviceActions = (group, id) => {
  if (!group.id) return []
  const used = configsOf(group, id).map(entry => entry.device_model_id)
  const offered = props.devices.filter(entry => !used.includes(entry.id) && (poolIds.value.includes(entry.id) || (entry.is_active && can('devices'))))
  return offered.map(entry => ({ key: `device-${entry.id}`, icon: 'plug', label: entry.name, run: () => addDevice(group, id, entry) }))
}
const stepActions = (group, id) => [
  { key: 'build', icon: 'blocks', label: t('flow.action'), run: () => router.push(builderLink(id)) },
  { key: 'preview', icon: 'eye', label: t('preview.action'), run: () => { preview.value = { kind: 'page_group', id, name: nameOf(id) } } },
  ...(can('phases', 'edit', group) ? [{ key: 'remove-step', icon: 'x', label: t('study.remove_step'), run: () => remove(group, id) }] : [])
]

const loadConfigs = async () => {
  try {
    const lists = await Promise.all(
      props.groups.map((group) => api.get('event-management/phase-device-configs/', { params: { phase__event_group: group.id } }))
    )
    configs.value = lists.flatMap((answer, i) => answer.data.map(entry => ({ ...entry, group: props.groups[i]?.id })))
  } catch (error) { reportApiError(error) }
}
const loadCounts = async () => {
  if (!can('subjects', 'view')) return
  try {
    const { data } = await api.get('event-management/subject-assignments/', { params: { event: props.event.id }, silentErrors: true })
    const counts = {}
    data.forEach(entry => { if (entry.group) counts[entry.group] = (counts[entry.group] || 0) + 1 })
    subjectCounts.value = counts
  } catch {}
}

const { enqueue } = useSaveQueue(async (error) => {
  reportApiError(error)
  await refresh()
})
const refresh = () => new Promise(resolve => emit('groups', async () => {
  await loadConfigs()
  stamp.value += 1
  resolve()
}))
const refreshEvent = () => new Promise(resolve => emit('event', resolve))
const change = (work) => enqueue(async () => {
  await work()
  await refresh()
})
const now = (group) => props.groups.find(entry => entry.id === group.id) || group
const saveSteps = (group, next) => api.patch(`event-management/groups/${group.id}/`, { page_groups: next(now(group).page_groups) }, QUIET)

const ensureInStudy = async (id) => {
  if (inStudy.value.includes(id) || !mayFlow.value) return
  await api.patch(`events/${props.event.id}/`, { page_groups: [...inStudy.value, id] }, QUIET)
  await refreshEvent()
}
const add = (group, id) => {
  if (!id) return
  change(async () => {
    await ensureInStudy(id)
    if (group.id) return saveSteps(group, ids => (ids.includes(id) ? ids : [...ids, id]))
    await api.post('event-management/groups/', { event: props.event.id, name: group.name, description: '', page_groups: [] }, QUIET)
      .then(({ data }) => api.patch(`event-management/groups/${data.id}/`, { page_groups: [id] }, QUIET))
  })
}
const createAppointment = async (name) => {
  try {
    const { data } = await api.post('page-groups/', { name, description: '', category: null, pages: [] }, QUIET)
    await new Promise(resolve => emit('library', resolve))
    return data
  } catch (error) {
    reportApiError(error)
    return null
  }
}
const move = (group, id, step) => change(() => saveSteps(group, (ids) => {
  const at = ids.indexOf(id)
  const to = at + step
  if (at < 0 || to < 0 || to >= ids.length) return ids
  const next = [...ids]
  ;[next[at], next[to]] = [next[to], next[at]]
  return next
}))
const leaveStudy = async (id) => {
  await api.patch(`events/${props.event.id}/`, { page_groups: inStudy.value.filter(entry => entry !== id) }, QUIET)
  await refreshEvent()
}
const remove = (group, id) => change(async () => {
  await saveSteps(group, ids => ids.filter(entry => entry !== id))
  if (mayFlow.value && !props.groups.some(entry => entry.id !== group.id && entry.page_groups.includes(id))) await leaveStudy(id)
})
const takeOut = (id) => change(() => leaveStudy(id))

const addToPool = (id) => change(async () => {
  await api.patch(`events/${props.event.id}/`, { devices: [...poolIds.value, id] }, QUIET)
  await refreshEvent()
})
const removeFromPool = (entry) => {
  requireConfirmation(() => change(async () => {
    await api.patch(`events/${props.event.id}/`, { devices: poolIds.value.filter(id => id !== entry.id) }, QUIET)
    await refreshEvent()
  }), { message: t('study.pool_question', { name: entry.name }), confirmLabel: t('study.pool_remove') })
}
const addDevice = (group, id, entry) => change(async () => {
  if (!poolIds.value.includes(entry.id)) {
    await api.patch(`events/${props.event.id}/`, { devices: [...poolIds.value, entry.id] }, QUIET)
    await refreshEvent()
  }
  await api.post('event-management/phase-device-configs/', {
    event_group_id: group.id, target_page_group_id: id, master_device_id: entry.id, expected_channels: entry.channel_names || []
  }, QUIET)
})

const editGroup = (group) => {
  groupError.value = ''
  groupForm.value = group ? { id: group.id, name: group.name, description: group.description || '' } : { id: null, name: '', description: '' }
}
const saveGroup = async () => {
  const { id, name, description } = groupForm.value
  if (!name.trim()) {
    groupError.value = t('errors.required_field')
    return
  }
  try {
    if (id) await api.patch(`event-management/groups/${id}/`, { name: name.trim(), description }, QUIET)
    else await api.post('event-management/groups/', { event: props.event.id, name: name.trim(), description, page_groups: [] }, QUIET)
    groupForm.value = null
    refresh()
  } catch (error) {
    groupError.value = apiErrorMessage(error, t('errors.save_failed'))
  }
}
const removeGroup = (group) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`event-management/groups/${group.id}/`)
      await refresh()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `event-management/groups/${group.id}/delete-preview/` })
}

onMounted(loadCounts)
watch(() => props.groups.map(group => group.id).join(), loadConfigs, { immediate: true })
</script>

<style scoped>
.step-empty { margin: var(--space-1) 0 var(--space-1) 32px; font-size: var(--fs-sm); color: var(--text-muted); }
.design-head { display: flex; align-items: flex-start; justify-content: space-between; gap: var(--space-4); flex-wrap: wrap;
  margin-bottom: var(--space-4); }
.group-columns { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: var(--space-4); align-items: start; }
.group { display: flex; flex-direction: column; gap: var(--space-3); padding: var(--space-4); border: 1px solid var(--border);
  border-radius: var(--radius-lg); background: var(--surface-2); min-width: 0; }
.group-head { display: flex; align-items: center; gap: var(--space-2); }
.group-head h3 { margin: 0; font-size: var(--fs-md); overflow-wrap: anywhere; }
.count { margin-left: auto; color: var(--text-muted); font-size: var(--fs-sm); white-space: nowrap; }
.group-text { margin: 0; color: var(--text-2); font-size: var(--fs-sm); }
.steps { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: var(--space-2); }
.step { padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); }
.step-head { display: flex; align-items: center; gap: var(--space-2); }
.step-no { flex: none; display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px; border-radius: 50%;
  background: var(--accent); color: var(--on-accent); font-size: var(--fs-sm); font-weight: var(--fw-bold); }
.step-name { flex: 1; min-width: 0; color: var(--text); font-weight: var(--fw-semibold); text-decoration: none; overflow-wrap: anywhere; }
.step-name:hover { color: var(--accent-text); text-decoration: underline; }
.step-tools { display: inline-flex; gap: 2px; flex: none; }
.devices { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2); }
.step .devices { margin: var(--space-2) 0 0 32px; }
.device { display: inline-flex; align-items: center; gap: 6px; min-height: 28px; padding: 2px 10px; border: 1px solid var(--border-strong);
  border-radius: var(--radius-full); background: var(--surface); color: var(--text); font: inherit; font-size: var(--fs-sm); cursor: pointer; }
.device:hover { border-color: var(--accent); }
.device small { color: var(--text-muted); }
.device.is-plain { cursor: default; border-color: var(--border); padding-right: 4px; }
.empty { margin: 0; color: var(--text-muted); font-size: var(--fs-sm); font-style: italic; }
.extra { margin-top: var(--space-6); }
.extra h3 { margin: 0 0 var(--space-1); font-size: var(--fs-md); }
.extra .hint-text { margin: 0 0 var(--space-3); }
</style>
