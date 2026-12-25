<template>
  <div class="panel">
    <div class="panel-header">
      <h3>{{ $t('views.events.tab_staff') }}</h3>
      <button v-if="canEdit" type="button" class="btn-primary" :disabled="!roles.length" @click="openModal">
        <AppIcon name="plus" /> {{ $t('study_roles.add_staff') }}
      </button>
    </div>
    <p v-if="canEdit" class="info">{{ roles.length ? $t('study_roles.staff_hint') : $t('study_roles.staff_needs_role') }}</p>
    <ListBar v-if="staffAssignments.length > 8" :list="list" />
    <div class="table-scroll">
      <table class="data-table">
        <thead>
          <tr>
            <SortHeader :list="list" column="user" :title="$t('views.events.user')" />
            <SortHeader :list="list" column="role" :title="$t('views.events.role')" />
            <SortHeader :list="list" column="group" :title="$t('views.events.target_group')" />
            <th>{{ $t('study_roles.valid_until') }}</th>
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="staff in list.rows.value" :key="staff.id">
            <td>
              <strong>
                {{ staff.user_name }}
              </strong> <small v-if="staff.username && staff.username !== staff.user_name" class="text-muted">({{ staff.username }})</small>
            </td>
            <td :title="roleDescription(staff.role)">
              {{ roleName(staff.role) }}<small v-if="roleRights(staff.role)" class="text-muted d-block">{{ roleRights(staff.role) }}</small>
            </td>
            <td>{{ groupName(staff.event_group) }}</td>
            <td :class="{ 'text-muted': !staff.valid_until }">{{ staff.valid_until ? formatDay(staff.valid_until) : $t('study_roles.no_end') }}</td>
            <td class="actions-cell">
              <TableActionButtons
                v-if="canEdit" area="studies.staff" :showEdit="false" :itemLabel="staff.user_name"
                :scope="{ event: eventId, group: staff.event_group }" @delete="removeStaff(staff)"
              />
            </td>
          </tr>
          <ListEnd :list="list" />
        </tbody>
      </table>
    </div>

    <BaseModal :isOpen="isModalOpen" :title="$t('study_roles.add_staff')" @close="isModalOpen = false">
      <form @submit.prevent="saveStaff">
        <div class="form-group">
          <label for="staff-user">{{ $t('views.events.user') }} *</label>
          <select id="staff-user" v-model="form.user" class="form-control">
            <option :value="null">{{ $t('common.select') }}</option>
            <option v-for="u in directory" :key="u.id" :value="u.id">
              {{ u.display_name }}{{ u.display_name !== u.username ? ` (${u.username})` : '' }}
            </option>
          </select>
        </div>
        <div class="form-group">
          <label for="staff-role">{{ $t('views.events.role') }} *</label>
          <select id="staff-role" v-model="form.role" class="form-control">
            <option :value="null">{{ $t('common.select') }}</option>
            <option v-for="r in roles" :key="r.id" :value="r.id">{{ r.name }}</option>
          </select>
        </div>
        <div class="form-group">
          <label for="staff-group">{{ $t('views.events.target_group') }}</label>
          <select id="staff-group" v-model="form.event_group" class="form-control">
            <option :value="null">{{ $t('views.events.global_all_groups') }}</option>
            <option v-for="g in eventGroups" :key="g.id" :value="g.id">{{ g.name }}</option>
          </select>
          <small class="hint">{{ $t('study_roles.group_hint') }}</small>
        </div>
        <div class="form-group">
          <label for="staff-until">{{ $t('study_roles.valid_until') }}</label>
          <DateInput id="staff-until" v-model="form.valid_until" data-testid="staff-valid-until" />
          <small class="hint">{{ $t('study_roles.valid_until_hint') }}</small>
        </div>
        <BaseInputError :message="error" />
        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="isModalOpen = false">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary" :disabled="!form.user || !form.role || saving">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>
  </div>
</template>

<script setup>
import { standardDescription } from '@/utils/standardTexts'
import { ref, reactive, onMounted } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import DateInput from '@/components/ui/DateInput.vue'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage } from '@/services/api'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { STUDY_AREAS, areaKey } from '@/utils/permissions'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import { useList } from '@/composables/useList'
import { useFormatters } from '@/composables/useFormatters'

const props = defineProps({
  eventId: { type: [String, Number], required: true },
  eventGroups: { type: Array, default: () => [] },
  canEdit: { type: Boolean, default: false }
})

const { t } = useI18n()
const { requireConfirmation } = useGlobalModal()

const staffAssignments = ref([])
const roles = ref([])
const directory = ref([])
const isModalOpen = ref(false)
const saving = ref(false)
const error = ref('')
const form = reactive({ user: null, role: null, event_group: null, valid_until: '' })
const { formatDay } = useFormatters()

const roleOf = (id) => roles.value.find(r => r.id === id)
const roleName = (id) => roleOf(id)?.name ?? id
const roleDescription = (id) => standardDescription('roles', roleOf(id)?.key, roleOf(id)?.description, t)
const roleRights = (id) => {
  const perms = roleOf(id)?.permissions
  if (!perms || Array.isArray(perms)) return ''
  return STUDY_AREAS.filter(a => perms[a] && perms[a] !== 'none')
    .map(a => `${t(`auth.areas.${areaKey(a)}`)}: ${t(`auth.levels.${perms[a]}`)}`).join(', ')
}
const groupName = (id) => id ? (props.eventGroups.find(g => g.id === id)?.name ?? id) : t('views.events.global_all_groups')

const list = useList(staffAssignments, {
  key: `study-${props.eventId}-staff`,
  sort: 'user',
  columns: { user: staff => staff.user_name, role: staff => roleName(staff.role), group: staff => groupName(staff.event_group) }
})

const loadStaff = async () => {
  try {
    const [staffRes, rolesRes] = await Promise.all([
      api.get(`event-management/staff-assignments/?event=${props.eventId}`),
      api.get(`event-management/roles/?event=${props.eventId}`)
    ])
    staffAssignments.value = staffRes.data
    roles.value = rolesRes.data
  } catch (err) {
    console.error(err)
  }
}

const openModal = async () => {
  form.user = null
  form.role = roles.value.length === 1 ? roles.value[0].id : null
  form.event_group = null
  form.valid_until = ''
  error.value = ''
  isModalOpen.value = true
  try {
    directory.value = (await api.get('auth/directory/')).data
  } catch { directory.value = [] }
}

const saveStaff = async () => {
  error.value = ''
  saving.value = true
  try {
    await api.post('event-management/staff-assignments/', { ...form, valid_until: form.valid_until || null }, { hideToast: true })
    isModalOpen.value = false
    loadStaff()
  } catch (err) {
    error.value = apiErrorMessage(err, t('errors.save_failed'))
  } finally {
    saving.value = false
  }
}

const removeStaff = (staff) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`event-management/staff-assignments/${staff.id}/`)
    } catch (err) {
      console.error(err)
    } finally {
      loadStaff()
    }
  }, { previewUrl: `event-management/staff-assignments/${staff.id}/delete-preview/` })
}

onMounted(loadStaff)
</script>

<style scoped>
.info { color: var(--text-muted); font-size: var(--fs-sm); margin: 0 0 15px; }
.hint { display: block; font-size: var(--fs-xs); color: var(--text-muted); margin-top: 4px; }
</style>
