<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.trigger_groups')" @add="openNew">
      <TemplatePicker place="markers" @added="loadData" />
      <MetadataHeaderActions :meta="records.meta" />
    </CrudHeader>

    <RecordTable :records="records" @edit="openItem">
      <template #columns>
        <SortHeader class="col-20" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader v-if="list.has('category')" class="col-15" :list="list" column="category" :title="$t('master_data.category')" />
        <SortHeader v-if="list.has('description')" class="col-25" :list="list" column="description" :title="$t('common.description')" />
        <SortHeader class="col-15" :list="list" column="triggers" :title="$t('views.triggers.markers_and_keys')" />
        <SortHeader v-if="showCreator" class="col-15" :list="list" column="creator" :title="$t('common.creator')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.name" @open="openItem(item)" /></td>
        <td v-if="list.has('category')"><CategoryBadge :name="categoryName(item)" /></td>
        <td v-if="list.has('description')">{{ item.description }}</td>
        <td>{{ $t('views.triggers.count', markerCount(item)) }}</td>
        <td v-if="showCreator">{{ item.creator || '-' }}</td>
      </template>
    </RecordTable>

    <RecordDialog :crud="crud" wide @save="save">
      <TextField v-model="form.name" :label="$t('common.name')" required :error="crud.fieldErrors.value.name" />
      <BaseSearchSelect v-model="form.category" category="trigger-group" :options="categories" :label="$t('master_data.category')"
                        :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />
      <TextField v-model="form.description" rows="2" class="mb-15" :label="$t('common.description')" />

      <div class="form-group">
        <label>{{ $t('views.triggers.triggers_and_hotkeys') }}</label>
        <div class="info-banner hotkey-info"><AppIcon name="info" /> {{ $t('views.triggers.hotkey_info') }}</div>
        <button type="button" class="btn-secondary btn-sm new-marker" data-testid="group-new-marker" @click="newMarker = true">
          <AppIcon name="plus" /> {{ $t('records.marker_definition.new') }}
        </button>
        <TriggerShuffle v-model:selectedIds="form.triggers" :allOptions="definitions" :triggerPairs="pairs" :hotkeyMap="form.hotkeys"
                        @update:hotkeyMap="takeHotkeys" />
        <BaseInputError :message="crud.fieldErrors.value.triggers" />
      </div>

      <div v-if="form.triggers.length" class="form-group default-roles">
        <label>{{ $t('views.triggers.default_roles') }}</label>
        <p class="hint-text">{{ $t('views.triggers.default_roles_hint') }}</p>
        <div class="roles-grid">
          <BaseSearchSelect v-for="(label, role) in ROLE_LABELS" :key="role" v-model="form.default_roles[role]" :options="chosenMarkers"
                            :label="$t(label)" :nullLabel="$t('master_data.none')" />
        </div>
        <BaseInputError :message="crud.fieldErrors.value.default_roles" />
      </div>
    </RecordDialog>

    <MarkerDialog v-if="newMarker" :definitions="definitions" @close="newMarker = false" @saved="takeMarker" />
    <WarningModal :isOpen="asksForKeys" :title="$t('common.warning')" :message="$t('errors.empty_hotkey_warning')" :hideCancel="false"
                  @cancel="asksForKeys = false" @confirm="send" />
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import RecordDialog from '@/components/ui/RecordDialog.vue'
import TextField from '@/components/ui/TextField.vue'
import WarningModal from '@/components/ui/WarningModal.vue'
import CategoryBadge from '@/components/table/CategoryBadge.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TemplatePicker from '@/components/domain/studies/TemplatePicker.vue'
import TriggerShuffle from '@/components/domain/triggers/TriggerShuffle.vue'
import MetadataHeaderActions from '@/components/domain/forms/MetadataHeaderActions.vue'
import MarkerDialog from '@/components/domain/triggers/MarkerDialog.vue'
import api from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useRecords } from '@/composables/useRecords'
import { nameById } from '@/utils/ui/recordNames'

const ROLE_LABELS = {
  start: 'views.session_control.role_start',
  end: 'views.session_control.role_end',
  transition_start: 'views.session_control.role_trans_start',
  transition_end: 'views.session_control.role_trans_end',
  pause_start: 'views.session_control.role_pause_start',
  pause_end: 'views.session_control.role_pause_end'
}

const { t } = useI18n()
const { showWarning } = useGlobalModal()

const records = useRecords({
  endpoint: 'triggers/groups',
  related: {
    categories: 'category/trigger-group',
    definitions: 'triggers/definitions',
    hotkeys: 'triggers/hotkeys',
    pairs: 'triggers/pairs'
  },
  metadata: 'triggergroup',
  columns: {
    name: item => item.name,
    category: item => categoryName(item),
    description: item => item.description,
    triggers: item => markerCount(item),
    creator: item => item.creator
  },
  facets: { category: 'master_data.category' }
})
const { categories, definitions, hotkeys, pairs, list, showCreator, loadData } = records

const categoryName = (item) => item.category && nameById(categories.value, item.category)
const markerCount = (item) => (item.triggers || []).length

const crud = useCrud()
const empty = () => ({ name: '', category: null, description: '', triggers: [], hotkeys: {}, default_roles: {} })
const form = ref(empty())
crud.clearErrorsOnEdit(form)
const openNew = () => crud.openAddDialog(() => { form.value = empty() })
const hotkeysOf = (group) => hotkeys.value.filter(hotkey => hotkey.group === group)
const openItem = (item) => crud.openEditDialog(item.id, () => {
  form.value = {
    name: item.name,
    category: item.category || null,
    description: item.description,
    triggers: [...(item.triggers || [])],
    hotkeys: Object.fromEntries(hotkeysOf(item.id).map(hotkey => [hotkey.definition, hotkey.key_code])),
    default_roles: { ...item.default_roles }
  }
})

const chosenMarkers = computed(() => definitions.value
  .filter(marker => form.value.triggers.includes(marker.id))
  .map(marker => ({ id: marker.id, name: `${marker.name} (${marker.trigger_character})` })))

const newMarker = ref(false)
const takeMarker = ({ definitions: added, pair }) => {
  newMarker.value = false
  definitions.value = [...definitions.value, ...added]
  if (pair) pairs.value = [...pairs.value, pair]
  form.value.triggers = [...form.value.triggers, ...added.map(marker => marker.id)]
}

const oneKey = (text) => text && text.toLowerCase().replace(/[^a-z0-9]/g, '').slice(0, 1)
const takeHotkeys = (typed) => {
  form.value.hotkeys = Object.fromEntries(Object.entries(typed).map(([marker, text]) => [marker, oneKey(text)]))
}

const keyOf = (marker) => form.value.hotkeys[marker]?.trim() || ''
const doubleKey = () => {
  const keys = form.value.triggers.map(marker => keyOf(marker).toLowerCase()).filter(Boolean)
  return keys.find((key, index) => keys.indexOf(key) !== index)
}

const asksForKeys = ref(false)
const save = () => {
  crud.clearErrors()
  if (!form.value.name?.trim()) {
    crud.fieldErrors.value.name = t('errors.required_field')
    return
  }
  const key = doubleKey()
  if (key) {
    showWarning(t('errors.duplicate_hotkey', { key }), t('common.error'))
    return
  }
  if (form.value.triggers.some(marker => !keyOf(marker))) asksForKeys.value = true
  else send()
}

const saveGroup = async () => {
  const { name, category, description, triggers, default_roles: roles } = form.value
  const chosenRoles = Object.entries(roles).filter(([, marker]) => marker && triggers.includes(marker))
  const payload = { name, category, description, triggers, default_roles: Object.fromEntries(chosenRoles) }
  if (!crud.isEditing.value) return (await api.post('triggers/groups/', payload)).data.id
  await api.put(`triggers/groups/${crud.editingId.value}/`, payload)
  return crud.editingId.value
}

const saveHotkeys = async (group) => {
  const quiet = { hideToast: true }
  const wanted = new Map(form.value.triggers.map(marker => [marker, keyOf(marker)]).filter(([, key]) => key))
  for (const { id, definition, key_code: stored } of hotkeysOf(group)) {
    const key = wanted.get(definition)
    wanted.delete(definition)
    if (!key) await api.delete(`triggers/hotkeys/${id}/`, quiet)
    else if (key !== stored) await api.patch(`triggers/hotkeys/${id}/`, { key_code: key }, quiet)
  }
  for (const [definition, key] of wanted) {
    await api.post('triggers/hotkeys/', { group, definition, key_code: key }, quiet)
  }
}

const send = async () => {
  crud.clearErrors()
  try {
    await saveHotkeys(await saveGroup())
    asksForKeys.value = false
    crud.closeDialog()
    loadData()
  } catch (error) { crud.handleFormError(error) }
}
</script>

<style scoped>
.hotkey-info { margin-bottom: 15px; font-size: var(--fs-base); }
.new-marker { margin-bottom: var(--space-3); }
.default-roles { margin-top: var(--space-4); }
.roles-grid { display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-3); }
.roles-grid :deep(.form-group) { margin-bottom: 0; }
</style>
