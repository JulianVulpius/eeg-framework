<template>
  <div class="panel">
    <div class="panel-header">
      <h3>{{ $t('views.events.tab_roles') }}</h3>
      <button v-if="canEdit" @click="openModal()" class="btn-primary"><AppIcon name="plus" /> {{ $t('study_roles.new_role') }}</button>
    </div>
    <p class="info">{{ $t('study_roles.hint') }}</p>
    <table class="data-table">
      <thead>
        <tr>
          <th><ColumnHeaderFilter :title="$t('common.name')" v-model="filters.name" :placeholder="$t('common.search')" /></th>
          <th><ColumnHeaderFilter :title="$t('common.description')" v-model="filters.description" :placeholder="$t('common.search')" /></th>
          <th>{{ $t('views.events.permissions') }}</th>
          <th>{{ $t('study_roles.staff_count') }}</th>
          <th class="actions-column">{{ $t('actions.actions') }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="role in filteredRoles" :key="role.id">
          <td><strong>{{ role.name }}</strong></td>
          <td class="role-desc">{{ role.description || '-' }}</td>
          <td>
            <span v-for="item in permissionItems(role)" :key="item.area" class="badge badge-accent perm-badge">
              {{ $t(`auth.areas.${areaKey(item.area)}`) }}: {{ $t(`auth.levels.${item.level}`) }}
            </span>
            <span v-if="!permissionItems(role).length" class="text-muted">{{ $t('study_roles.no_rights') }}</span>
          </td>
          <td>{{ role.staff_count ?? 0 }}</td>
          <td class="actions-cell"><TableActionButtons v-if="canEdit" area="studies.roles" :itemLabel="role.name" :scope="{ event: eventId }" @edit="openModal(role)" @delete="removeRole(role)" /></td>
        </tr>
        <tr v-if="!filteredRoles.length"><td colspan="5" class="text-center">{{ $t('common.no_data') }}</td></tr>
      </tbody>
    </table>

    <BaseModal :isOpen="isModalOpen" :title="editingId ? $t('study_roles.edit_role') : $t('study_roles.new_role')" @close="isModalOpen = false">
      <div class="form-group">
        <label for="study-role-name">{{ $t('common.name') }} *</label>
        <input id="study-role-name" v-model="form.name" type="text" class="form-control" />
        <BaseInputError :message="errors.name" />
      </div>
      <div class="form-group">
        <label for="study-role-desc">{{ $t('common.description') }}</label>
        <textarea id="study-role-desc" v-model="form.description" rows="2" class="form-control" :placeholder="$t('views.events.role_description_placeholder')"></textarea>
      </div>

      <RightsMatrix v-model="form.permissions" :groups="matrixGroups" :limit="ownLimit" id-prefix="study"
                    desc-prefix="study_roles.area_desc" />
      <p class="hint">{{ $t('study_roles.levels_hint') }}</p>
      <BaseInputError :message="errors.permissions" />

      <div class="modal-actions">
        <button @click="isModalOpen = false" class="btn-secondary">{{ $t('actions.cancel') }}</button>
        <button @click="saveRole" class="btn-primary">{{ $t('actions.save') }}</button>
      </div>
    </BaseModal>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import api, { apiErrorMessage } from '@/services/api'
import { useI18n } from 'vue-i18n'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { LEVELS, STUDY_AREAS, TAB_AREAS, areaKey, completeLevels, compactLevels } from '@/utils/permissions'
import RightsMatrix from '@/components/domain/RightsMatrix.vue'
import { useAuth } from '@/composables/useAuth'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import ColumnHeaderFilter from '@/components/table/ColumnHeaderFilter.vue'

const props = defineProps({
  eventId: { type: [String, Number], required: true },
  canEdit: { type: Boolean, default: false }
})

const { t } = useI18n()
const { requireConfirmation } = useGlobalModal()

const roles = ref([])
const filters = ref({ name: '', description: '' })
const isModalOpen = ref(false)
const editingId = ref(null)
const auth = useAuth()
const emptyPermissions = () => completeLevels({})
const matrixGroups = computed(() => [{ key: 'study', title: t('study_roles.rights_title'), areas: ['studies', 'sessions'] }])
const ownLimit = computed(() => {
  if (auth.isAdmin.value) return null
  const limit = {}
  for (const area of STUDY_AREAS) {
    limit[area] = [...LEVELS].reverse().find(level => level === 'none' || auth.can(area, level, { event: props.eventId }))
  }
  return limit
})
const form = reactive({ name: '', description: '', permissions: emptyPermissions() })
const errors = reactive({ name: '', permissions: '' })

const permissionItems = (role) => {
  const perms = role.permissions && !Array.isArray(role.permissions) ? role.permissions : {}
  return STUDY_AREAS.filter(area => perms[area] && (perms[area] !== 'none' || TAB_AREAS.includes(area)))
    .map(area => ({ area, level: perms[area] }))
}

const filteredRoles = computed(() => {
  const contains = (value, query) => !query || String(value || '').toLowerCase().includes(query.toLowerCase())
  return roles.value.filter(r => contains(r.name, filters.value.name) && contains(r.description, filters.value.description))
})

const loadRoles = async () => {
  try {
    roles.value = (await api.get(`event-management/roles/?event=${props.eventId}`)).data
  } catch (error) {
    console.error(error)
  }
}

const openModal = (role = null) => {
  editingId.value = role ? role.id : null
  form.name = role ? role.name : ''
  form.description = role ? (role.description || '') : ''
  form.permissions = role ? completeLevels(role.permissions && !Array.isArray(role.permissions) ? role.permissions : {})
    : emptyPermissions()
  errors.name = ''
  errors.permissions = ''
  isModalOpen.value = true
}

const saveRole = async () => {
  errors.name = ''
  errors.permissions = ''
  if (!form.name.trim()) { errors.name = t('errors.required_field'); return }
  const permissions = Object.fromEntries(Object.entries(compactLevels(form.permissions))
    .filter(([area]) => STUDY_AREAS.includes(area)))
  const payload = { event: props.eventId, name: form.name.trim(), description: form.description.trim(), permissions }
  try {
    if (editingId.value) await api.put(`event-management/roles/${editingId.value}/`, payload, { hideToast: true })
    else await api.post('event-management/roles/', payload, { hideToast: true })
    isModalOpen.value = false
    loadRoles()
  } catch (error) {
    const data = error.response?.data || {}
    if (data.name) errors.name = [].concat(data.name).join(' ')
    else if (data.permissions) errors.permissions = [].concat(data.permissions).join(' ')
    else errors.permissions = apiErrorMessage(error, t('errors.save_failed'))
  }
}

const removeRole = (role) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`event-management/roles/${role.id}/`)
    } catch (error) {
      console.error(error)
    } finally {
      loadRoles()
    }
  }, { previewUrl: `event-management/roles/${role.id}/delete-preview/` })
}

onMounted(loadRoles)
</script>

<style scoped>
.info { color: var(--text-muted); font-size: var(--fs-sm); margin: 0 0 15px; }
.role-desc { white-space: pre-wrap; color: var(--text-2); }
.perm-badge { margin: 0 4px 4px 0; }
.hint { font-size: var(--fs-xs); color: var(--text-muted); margin: var(--space-2) 0 var(--space-3); }
</style>
