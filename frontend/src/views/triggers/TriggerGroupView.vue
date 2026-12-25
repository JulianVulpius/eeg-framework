<template>
  <div class="category-manager">
    <CrudHeader 
      :title="$t('nav.trigger_groups')" 
      @add="crud.openAddDialog(resetForm)"
    >
      <TemplatePicker place="markers" @added="loadData" />
      <MetadataHeaderActions :meta="meta" />
    </CrudHeader>

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader class="col-20" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader v-if="list.has('category')" class="col-15" :list="list" column="category" :title="$t('master_data.category')" />
            <SortHeader v-if="list.has('description')" class="col-25" :list="list" column="description" :title="$t('common.description')" />
            <SortHeader class="col-15" :list="list" column="triggers" :title="$t('views.triggers.markers_and_keys')" />
            <SortHeader v-if="showCreator" class="col-15" :list="list" column="creator" :title="$t('common.creator')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in list.rows.value" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><RowName :name="item.name" @open="crud.openEditDialog(item.id, () => populateForm(item))" /></td>
            <td v-if="list.has('category')"><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span>
            <span v-else class="text-faint">-</span></td>
            <td v-if="list.has('description')">{{ item.description }}</td>
            <td>{{ $t('views.triggers.count', { n: (item.triggers || []).length }, (item.triggers || []).length) }}</td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons
                :table-supports-metadata="meta.tableSupportsMetadata.value"
                :has-metadata="!!meta.presence.value[item.id]"
                :missing-forms="meta.missing.value[item.id] || []"
                @view-metadata="meta.openView(item)"
                @edit-metadata="meta.openEdit(item)" @edit="crud.openEditDialog(item.id, () => populateForm(item))"
                @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
          <ListEnd :list="list" />
        </tbody>
      </table>
    </div>

    <BaseModal 
      :isOpen="crud.isDialogOpen.value" 
      :title="crud.dialogTitle.value"
      customClass="large-modal"
      @close="crud.closeDialog"
    >
      <form @submit.prevent="saveRecord(false)">
        <div class="form-group">
          <label>{{ $t('common.name') }} *</label>
          <input type="text" v-model="formData.name" class="form-control" :class="{ 'input-invalid': crud.fieldErrors.value.name }" />
          <BaseInputError :message="crud.fieldErrors.value.name" />
        </div>
        
        <BaseSearchSelect 
          v-model="formData.category" category="trigger-group"
          :options="categories"
          :label="$t('master_data.category')"
          :nullLabel="$t('master_data.none')"
          :error="crud.fieldErrors.value.category"
        />

        <div class="form-group mb-15">
          <label>{{ $t('common.description') }}</label>
          <textarea v-model="formData.description" class="form-control" rows="2"></textarea>
        </div>
        
        <div class="form-group">
          <label>{{ $t('views.triggers.triggers_and_hotkeys') }}</label>
          <div class="info-banner" style="margin-bottom: 15px; font-size: var(--fs-base);">
            <AppIcon name="info" /> {{ $t('views.triggers.hotkey_info') }}
          </div>
          <button type="button" class="btn-secondary btn-sm new-marker" data-testid="group-new-marker" @click="newMarker = true">
            <AppIcon name="plus" /> {{ $t('records.marker_definition.new') }}
          </button>
          <TriggerShuffle 
            :allOptions="allTriggerDefs"
            :triggerPairs="allTriggerPairs"
            v-model:selectedIds="formData.triggers"
            :hotkeyMap="formData.hotkeys"
            @update:hotkeyMap="sanitizeHotkeys"
          />
          <BaseInputError :message="crud.fieldErrors.value.triggers" />
        </div>

        <div v-if="formData.triggers.length" class="form-group default-roles">
          <label>{{ $t('views.triggers.default_roles') }}</label>
          <p class="hint-text">{{ $t('views.triggers.default_roles_hint') }}</p>
          <div class="roles-grid">
            <BaseSearchSelect
              v-for="role in roleKeys"
              :key="role.key"
              v-model="formData.default_roles[role.key]"
              :options="groupTriggerOptions"
              :label="$t(role.label)"
              :nullLabel="$t('master_data.none')"
            />
          </div>
          <BaseInputError :message="crud.fieldErrors.value.default_roles" />
        </div>

        <div class="modal-actions">
          <button type="button" class="btn-secondary" @click="crud.closeDialog">{{ $t('actions.cancel') }}</button>
          <button type="submit" class="btn-primary">{{ $t('actions.save') }}</button>
        </div>
      </form>
    </BaseModal>

    <MarkerDialog v-if="newMarker" :definitions="allTriggerDefs" @close="newMarker = false" @saved="takeMarker" />

    <WarningModal 
      :isOpen="isWarningOpen" 
      :title="$t('common.warning')"
      :message="$t('errors.empty_hotkey_warning')"
      :hideCancel="false"
      @cancel="isWarningOpen = false"
      @confirm="confirmSaveWithWarning"
    />

    <MetadataModals :meta="meta" />
  </div>
</template>

<script setup>
import { hasSeveralCreators } from '@/utils/creators'
import { ref, computed, onMounted } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import api, { reportApiError } from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useDelete } from '@/composables/useDelete'
import { useI18n } from 'vue-i18n'

import BaseModal from '@/components/ui/BaseModal.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import WarningModal from '@/components/ui/WarningModal.vue'
import TemplatePicker from '@/components/domain/TemplatePicker.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'

import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import { useList } from '@/composables/useList'
import MetadataHeaderActions from '@/components/domain/metadata/MetadataHeaderActions.vue'
import MetadataModals from '@/components/domain/metadata/MetadataModals.vue'
import { useManualMetadata } from '@/composables/useManualMetadata'

import MarkerDialog from '@/components/domain/trigger/MarkerDialog.vue'
import TriggerShuffle from '@/components/domain/TriggerShuffle.vue'
import { nameById } from '@/utils/recordNames'

const { t } = useI18n()
const items = ref([])
const showCreator = computed(() => hasSeveralCreators(items.value))
const categories = ref([])
const allTriggerDefs = ref([])
const allTriggerPairs = ref([])
const allHotkeys = ref([])
const crud = useCrud()
const { showWarning } = useGlobalModal()

const getCategoryName = (id) => nameById(categories.value, id)

const meta = useManualMetadata('triggergroup', items)
const list = useList(computed(() => meta.applyFilter(items.value)), {
  columns: {
    name: item => item.name,
    category: item => item.category ? getCategoryName(item.category) : null,
    description: item => item.description,
    triggers: item => (item.triggers || []).length,
    creator: item => item.creator
  },
  facets: { category: 'master_data.category' },
  narrowed: () => meta.filterState.value.isActive || meta.onlyIncomplete.value
})

const formData = ref({ name: '', category: null, description: '', triggers: [], hotkeys: {}, default_roles: {} })

const roleKeys = [
  { key: 'start', label: 'views.session_control.role_start' },
  { key: 'end', label: 'views.session_control.role_end' },
  { key: 'transition_start', label: 'views.session_control.role_trans_start' },
  { key: 'transition_end', label: 'views.session_control.role_trans_end' },
  { key: 'pause_start', label: 'views.session_control.role_pause_start' },
  { key: 'pause_end', label: 'views.session_control.role_pause_end' }
]
const groupTriggerOptions = computed(() => allTriggerDefs.value
  .filter(d => formData.value.triggers.includes(d.id))
  .map(d => ({ id: d.id, name: `${d.name} (${d.trigger_character})` })))
const isWarningOpen = ref(false)
const newMarker = ref(false)
const takeMarker = ({ definitions, pair }) => {
  newMarker.value = false
  allTriggerDefs.value = [...allTriggerDefs.value, ...definitions]
  if (pair) allTriggerPairs.value = [...allTriggerPairs.value, pair]
  formData.value.triggers = [...formData.value.triggers, ...definitions.map(entry => entry.id)]
}

const sanitizeHotkeys = (newMap) => {
  for (const triggerId in newMap) {
    if (newMap[triggerId]) {
      newMap[triggerId] = newMap[triggerId]
        .toLowerCase()
        .replace(/[^a-z0-9]/g, '')
        .substring(0, 1)
    }
  }
  formData.value.hotkeys = newMap
}

const resetForm = () => { formData.value = { name: '', category: null, description: '', triggers: [], hotkeys: {}, default_roles: {} } }

const populateForm = (item) => {
  const hotkeysDict = {}
  const existingHotkeys = allHotkeys.value.filter(hk => hk.group === item.id)
  existingHotkeys.forEach(hk => { hotkeysDict[hk.definition] = hk.key_code })

  formData.value = { 
    name: item.name, 
    category: item.category || null,
    description: item.description,
    triggers: item.triggers ? [...item.triggers] : [],
    hotkeys: hotkeysDict,
    default_roles: { ...(item.default_roles || {}) }
  }
}

const loadData = async () => {
  try {
    const [resGroups, resCats, resDefs, resHotkeys, resPairs] = await Promise.all([
      api.get('triggers/groups/'),
      api.get('category/trigger-group/'),
      api.get('triggers/definitions/'),
      api.get('triggers/hotkeys/'),
      api.get('triggers/pairs/') 
    ])
    items.value = resGroups.data
    categories.value = resCats.data
    allTriggerDefs.value = resDefs.data
    allHotkeys.value = resHotkeys.data
    allTriggerPairs.value = resPairs.data 
  } catch (error) { reportApiError(error) }
}

const saveHotkeys = async (group) => {
  const wanted = new Map(formData.value.triggers.map(id => [id, formData.value.hotkeys[id]?.trim() || '']).filter(([, key]) => key))
  const existing = allHotkeys.value.filter(entry => entry.group === group)
  for (const entry of existing) {
    const key = wanted.get(entry.definition)
    wanted.delete(entry.definition)
    if (!key) await api.delete(`triggers/hotkeys/${entry.id}/`, { hideToast: true })
    else if (key !== entry.key_code) await api.patch(`triggers/hotkeys/${entry.id}/`, { key_code: key }, { hideToast: true })
  }
  for (const [definition, key] of wanted) {
    await api.post('triggers/hotkeys/', { group, definition, key_code: key }, { hideToast: true })
  }
}

const saveRecord = async (skipWarning = false) => {
  crud.clearErrors()

  if (!formData.value.name || formData.value.name.trim() === '') {
    crud.fieldErrors.value.name = t('errors.required_field')
    return
  }

  const hotkeyValues = []
  for (const triggerId of formData.value.triggers) {
    const key = formData.value.hotkeys[triggerId]?.trim()
    if (key) {
      if (hotkeyValues.includes(key.toLowerCase())) {
        showWarning(t('errors.duplicate_hotkey', { key: key }), t('common.error'))
        return 
      }
      hotkeyValues.push(key.toLowerCase())
    }
  }

  if (!skipWarning) {
    const hasEmptyHotkeys = formData.value.triggers.some(tId => {
      const key = formData.value.hotkeys[tId]
      return !key || key.trim() === ""
    })

    if (hasEmptyHotkeys) {
      isWarningOpen.value = true
      return
    }
  }

  try {
    let groupId = crud.editingId.value
    const groupPayload = { 
      name: formData.value.name, 
      category: formData.value.category,
      description: formData.value.description, 
      triggers: formData.value.triggers,
      default_roles: Object.fromEntries(Object.entries(formData.value.default_roles)
        .filter(([, id]) => id && formData.value.triggers.includes(id)))
    }
    
    if (crud.isEditing.value) {
      await api.put(`triggers/groups/${groupId}/`, groupPayload)
    } else {
      const res = await api.post('triggers/groups/', groupPayload)
      groupId = res.data.id
    }

    await saveHotkeys(groupId)

    isWarningOpen.value = false
    crud.closeDialog()
    loadData()
  } catch (error) { 
    crud.handleFormError(error, t)
  }
}

const confirmSaveWithWarning = () => { saveRecord(true) }

const { confirmAndDelete } = useDelete('triggers/groups', loadData)

onMounted(() => {
  loadData()
  meta.init()
})
</script>

<style scoped>
.new-marker { margin-bottom: var(--space-3); }
.default-roles { margin-top: var(--space-4); }
.roles-grid { display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-3); }
.roles-grid :deep(.form-group) { margin-bottom: 0; }
</style>
