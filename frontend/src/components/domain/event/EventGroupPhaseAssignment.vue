<template>
  <div class="phase-assignment-container">
    
    <div class="group-selector">
      <span id="group-board-label" class="section-label">1. {{ $t('views.events.select_event_group') }}</span>
      <p v-if="eventGroups.length === 0" class="no-data" data-testid="no-groups">
        <AppIcon name="alert" tone="warn" /> {{ $t('views.events.no_groups_for_flow') }}
      </p>
      <div v-else class="group-board" role="radiogroup" aria-labelledby="group-board-label" data-testid="group-board">
        <button v-for="grp in eventGroups" :key="grp.id" type="button" role="radio" class="group-card"
                :class="{ active: grp.id === selectedGroupId }" :aria-checked="grp.id === selectedGroupId"
                :data-group="grp.name" @click="chooseGroup(grp.id)">
          <strong class="group-card-name">{{ grp.name }}</strong>
          <ol v-if="(grp.page_groups || []).length" class="group-card-flow">
            <li v-for="pgId in grp.page_groups" :key="pgId">{{ getPageGroupName(pgId) }}</li>
          </ol>
          <span v-else class="group-card-empty">{{ $t('views.events.group_no_appointments') }}</span>
        </button>
      </div>
    </div>

    <fieldset v-if="selectedGroup" class="phase-fieldset" :disabled="!canEdit">
    <div class="page-group-radios fade-in">
      <label class="section-label">2. {{ $t('views.events.assign_phases_for', { name: selectedGroup.name }) }}</label>
      <div v-if="pageGroups.length === 0" class="no-data">
        <AppIcon name="alert" tone="warn" /> {{ $t('views.events.no_phases_available') }}
      </div>
      <div class="radio-list">
        <label v-for="pg in pageGroups" :key="pg.id" class="radio-item">
          <input type="checkbox" :value="pg.id" v-model="selectedGroup.page_groups" @change="onSelectionChange" />
          <span class="checkbox-custom"></span>
          <span class="radio-label">{{ pg.name }}</span>
        </label>
      </div>
    </div>

    <div v-if="selectedGroup && selectedGroup.page_groups.length > 0" class="device-config-section fade-in">
      <label class="section-label" style="border-top: 1px dashed var(--border-strong); padding-top: 20px; margin-top: 10px;">
        3. {{ $t('views.events.configure_phase_devices')}}
      </label>

      <p class="phase-order-hint">{{ $t('views.events.phase_order_hint') }}</p>

      <div v-for="(pgId, index) in selectedGroup.page_groups" :key="pgId" class="phase-card">
        <div class="phase-header">
          <div class="phase-title">
            <span class="phase-order">{{ index + 1 }}</span>
            <h4>{{ getPageGroupName(pgId) }}</h4>
            <div class="phase-move">
              <button class="btn-icon" :disabled="index === 0" :title="$t('views.events.move_phase_up')" @click="movePhase(index, -1)"><AppIcon name="chevronUp" /></button>
              <button class="btn-icon" :disabled="index === selectedGroup.page_groups.length - 1" :title="$t('views.events.move_phase_down')" @click="movePhase(index, 1)"><AppIcon name="chevronDown" /></button>
            </div>
          </div>
          <div class="phase-actions">
          <button type="button" class="btn-icon" data-testid="phase-preview" :title="$t('preview.action')" :aria-label="`${$t('preview.action')}: ${getPageGroupName(pgId)}`"
                  @click="previewTarget = { kind: 'page_group', id: pgId, name: getPageGroupName(pgId) }">
            <AppIcon name="eye" :size="16" />
          </button>
          <button class="btn-secondary btn-sm" @click="openDeviceAssignModal(pgId)">
            <AppIcon name="plus" /> {{ $t('views.events.assign_device')}}
          </button>
          </div>
        </div>

        <div v-if="getConfigsForPhase(pgId).length === 0" class="text-muted" style="margin-top: 10px; font-size: var(--fs-base);">
          {{ $t('views.events.no_devices_assigned_yet') }}
        </div>

        <div class="config-accordion" v-for="config in getConfigsForPhase(pgId)" :key="config.id">
          
          <div class="accordion-header" role="button" tabindex="0" @keydown.enter.self.prevent="toggleAccordion(config.id)" @keydown.space.self.prevent="toggleAccordion(config.id)" @click="toggleAccordion(config.id)">
            <div class="header-title">
              <strong>{{ config.device_name }}</strong>
              <span v-if="config.in_use" class="badge" :title="$t('views.events.in_use_hint')">{{ $t('master_data.in_use', { count: config.in_use }) }}</span>
            </div>
            <div style="display: flex; align-items: center; gap: 15px;">
              <button class="btn-danger btn-sm" @click.stop="deleteConfig(config)">
                <AppIcon name="trash" /> {{ $t('common.remove')}}
              </button>
              <AppIcon :name="expandedConfigs.includes(config.id) ? 'chevronUp' : 'chevronDown'" />
            </div>
          </div>

          <div v-if="expandedConfigs.includes(config.id)" class="accordion-body fade-in">
            <div v-if="config.in_use" class="lock-warning">
              <AppIcon name="info" /> {{ $t('views.events.in_use_warning') }}
            </div>

            <div class="form-group">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
              <label class="m-0">{{ $t('views.events.expected_channels')}}</label>
              
              <button 
                class="btn-secondary btn-sm" 
                style="padding: 2px 8px; font-size: var(--fs-sm);"
                @click="resetChannels(config)"
              >
                <AppIcon name="undo" /> {{ $t('common.reset') }}
              </button>
            </div>
              
              <div v-if="getAvailableChannelsForConfig(config).length === 0" class="text-muted">
                {{ $t('views.events.no_channels_defined')}}
              </div>
              
             <div v-else class="channel-grid">
                <span 
                  v-for="ch in config.expected_channels" 
                  :key="ch" 
                  class="channel-tag" 
                >
                  {{ ch }}
                  <button 
                    class="btn-icon text-danger remove-channel-btn" 
                    @click="removeChannel(config, ch)"
                    :title="$t('common.remove')"
                  ><AppIcon name="x" /></button>
                </span>
              </div>
            </div>

            <div class="mt-15">
              <button class="btn-primary btn-sm" @click="$emit('edit-metadata', config)">
                <AppIcon name="sliders" /> {{ $t('views.events.edit_settings')}}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
    </fieldset>

    <BaseModal :isOpen="isAssignModalOpen" :title="$t('views.events.assign_device')" @close="isAssignModalOpen = false">
      <div v-if="eventDevicePool.length === 0" class="no-data">
        {{ $t('views.events.device_pool_empty') }}
      </div>
      <div v-else>
        
        <div class="filter-bar">
          <input :aria-label="$t('common.search')" 
            type="text" 
            v-model="modalSearchName" 
            class="form-control flex-1" 
            :placeholder="$t('common.search')"
          />
          <div class="flex-1">
            <BaseSearchSelect 
              v-model="modalSearchCategory" 
              :options="uniqueCategoriesAsOptions" 
              :placeholder="$t('common.all_categories')"
              :nullLabel="$t('common.all_categories')"
            />
          </div>
        </div>

        <div class="device-list">
          <div v-for="poolDev in filteredModalDevices" :key="poolDev.id" class="device-list-item">
            <div>
              <strong>{{ poolDev.device_name }}</strong>
              <div class="text-muted" style="font-size: var(--fs-sm);" v-if="poolDev.category">
                {{ getCategoryName(poolDev.category) }}
              </div>
            </div>
            
            <div>
              <button class="btn-primary btn-sm" :disabled="isSaving" @click="confirmDeviceAssignment(poolDev)">
                {{ $t('views.events.assign')}}
              </button>
            </div>
          </div>
          
          <div v-if="filteredModalDevices.length === 0" class="text-center text-muted" style="padding: 20px;">
            {{ $t('views.events.all_devices_assigned_or_filtered') }}
          </div>
        </div>

      </div>
    </BaseModal>

    <RunnerPreview v-if="previewTarget" :target="previewTarget" @close="previewTarget = null" />
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import RunnerPreview from '@/components/domain/runner/RunnerPreview.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import api, { reportApiError } from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import { useGlobalModal } from '@/composables/useGlobalModal'

const props = defineProps({
  eventGroups: { type: Array, required: true },
  pageGroups: { type: Array, required: true },
  eventDevicePool: { type: Array, required: false, default: () => [] },
  deviceCategories: { type: Array, required: false, default: () => [] },
  canEdit: { type: Boolean, default: true }
})

const emit = defineEmits(['update-assignment', 'edit-metadata'])
const { requireConfirmation } = useGlobalModal()

const selectedGroupId = ref(null)
const previewTarget = ref(null)
const phaseConfigs = ref([]) 
const expandedConfigs = ref([])

const isAssignModalOpen = ref(false)
const targetPageGroupId = ref(null)
const isSaving = ref(false)
const modalSearchName = ref('')
const modalSearchCategory = ref(null)

const selectedGroup = computed(() => props.eventGroups.find(g => g.id === selectedGroupId.value))

const chooseGroup = (id) => {
  if (selectedGroupId.value === id) return
  selectedGroupId.value = id
  loadPhaseConfigs()
}

const removeChannel = async (config, channelToRemove) => {
  config.expected_channels = config.expected_channels.filter(ch => ch !== channelToRemove);
  await updateConfig(config);
}

const resetChannels = async (config) => {
  const poolDevice = props.eventDevicePool.find(d => d.device_model_id === config.device_model_id)
  
  if (poolDevice && poolDevice.channels) {
    let originalChannels = poolDevice.channels
    if (typeof originalChannels === 'string') {
      originalChannels = originalChannels.split(',').map(s => s.trim())
    }

    config.expected_channels = [...originalChannels]
    
    await updateConfig(config)
  }
}

const getPageGroupName = (id) => {
  const pg = props.pageGroups.find(p => p.id === id)
  return pg ? pg.name : `Phase ${id}`
}

const getConfigsForPhase = (pgId) => phaseConfigs.value.filter(c => c.page_group_id === pgId)

const toggleAccordion = (id) => {
  if (expandedConfigs.value.includes(id)) {
    expandedConfigs.value = expandedConfigs.value.filter(e => e !== id)
  } else {
    expandedConfigs.value.push(id)
  }
}

const getCategoryName = (catId) => {
  if (!catId) return '';
  const cat = props.deviceCategories.find(c => c.id === catId);
  return cat ? String(cat.name) : String(catId);
}

const getAvailableChannelsForConfig = (config) => {
  const poolDevice = props.eventDevicePool.find(d => d.device_name === config.device_name);
  return poolDevice ? poolDevice.channels : (config.expected_channels || []);
}

const isDeviceAlreadyAssigned = (poolDev) => {
  const configsInCurrentPhase = getConfigsForPhase(targetPageGroupId.value);
  
  return configsInCurrentPhase.some(c => 
    c.device_model_id === poolDev.device_model_id
  );
}
const uniqueCategoriesAsOptions = computed(() => {
  const catIds = [...new Set(props.eventDevicePool.map(d => d.category).filter(Boolean))];
  
  return catIds.map(id => ({
    id: id,
    name: getCategoryName(id)
  }));
});

const filteredModalDevices = computed(() => {
  return props.eventDevicePool.filter(d => {
    if (isDeviceAlreadyAssigned(d)) return false;
    
    if (modalSearchName.value && !d.device_name.toLowerCase().includes(modalSearchName.value.toLowerCase())) {
      return false;
    }
    
    if (modalSearchCategory.value && d.category !== modalSearchCategory.value) {
      return false;
    }
    
    return true;
  });
});

const loadPhaseConfigs = async () => {
  if (!selectedGroupId.value) {
    phaseConfigs.value = []
    return
  }
  try {
    const res = await api.get(`event-management/phase-device-configs/?phase__event_group=${selectedGroupId.value}`)
    phaseConfigs.value = res.data
  } catch (error) {
    console.error(error.response?.data || error)
  }
}

const onSelectionChange = () => {
  if (selectedGroup.value) emit('update-assignment', selectedGroup.value)
}

const movePhase = (index, direction) => {
  const list = [...selectedGroup.value.page_groups]
  const target = index + direction
  if (target < 0 || target >= list.length) return
  ;[list[index], list[target]] = [list[target], list[index]]
  selectedGroup.value.page_groups = list
  onSelectionChange()
}

const openDeviceAssignModal = (pgId) => {
  targetPageGroupId.value = pgId
  modalSearchName.value = ''
  modalSearchCategory.value = null
  isAssignModalOpen.value = true
}

const confirmDeviceAssignment = async (poolDevice) => {
  if (!poolDevice || !targetPageGroupId.value) return
  isSaving.value = true

  try {
    const payload = {
      event_group_id: selectedGroupId.value,
      target_page_group_id: targetPageGroupId.value,
      master_device_id: poolDevice.device_model_id,
      expected_channels: poolDevice.channels || [] 
    }

    await api.post('event-management/phase-device-configs/', payload)
    
    isAssignModalOpen.value = false
    await loadPhaseConfigs() 
  } catch (error) { reportApiError(error) } finally {
    isSaving.value = false
  }
}

const updateConfig = async (config) => {
  try {
    await api.patch(`event-management/phase-device-configs/${config.id}/`, {
      expected_channels: config.expected_channels
    })
  } catch (error) { reportApiError(error) }
}

const deleteConfig = (config) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`event-management/phase-device-configs/${config.id}/`)
      await loadPhaseConfigs()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `event-management/phase-device-configs/${config.id}/delete-preview/` })
}
watch(() => props.eventGroups.map(group => group.id).join(','), () => {
  const ids = props.eventGroups.map(group => group.id)
  if (!ids.includes(selectedGroupId.value)) {
    selectedGroupId.value = ids.length ? ids[0] : null
    loadPhaseConfigs()
  }
}, { immediate: true, flush: 'post' })
</script>

<style scoped>
.phase-assignment-container { background: var(--surface-2); padding: var(--space-5); border: 1px solid var(--border); border-radius: var(--radius-lg); }
.group-board { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: var(--space-3); }
.group-card {
  display: flex; flex-direction: column; align-items: flex-start; gap: var(--space-2); text-align: left;
  padding: var(--space-3) var(--space-4); border: 1px solid var(--border-strong); border-radius: var(--radius);
  background: var(--surface); color: var(--text); cursor: pointer; font: inherit;
}
.group-card:hover { border-color: var(--accent-border); background: var(--accent-subtle); }
.group-card.active { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-subtle); background: var(--accent-subtle); }
.group-card-flow { margin: 0; padding-left: 1.2em; font-size: var(--fs-sm); color: var(--text-2); }
.group-card-empty { font-size: var(--fs-sm); color: var(--text-muted); font-style: italic; }
.phase-fieldset { border: none; margin: 0; padding: 0; min-width: 0; }
.page-group-radios { margin-top: 30px; padding-top: 20px; border-top: 1px dashed var(--border-strong); }

.device-config-section { margin-top: 40px; }
.phase-card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 15px; margin-bottom: 15px; }
.phase-header { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border); padding-bottom: 10px; margin-bottom: 15px; }
.phase-header h4 { margin: 0; color: var(--accent-text); }
.phase-actions { display: flex; align-items: center; gap: var(--space-2); }
.phase-title { display: flex; align-items: center; gap: var(--space-2); }
.phase-order { display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px; border-radius: 50%; background: var(--accent); color: var(--on-accent); font-size: var(--fs-sm); font-weight: var(--fw-bold); }
.phase-move { display: inline-flex; gap: 2px; margin-left: var(--space-2); }
.phase-order-hint { margin: 0 0 var(--space-3); color: var(--text-muted); font-size: var(--fs-sm); }

.config-accordion { border: 1px solid var(--border); border-radius: var(--radius); margin-bottom: 10px; overflow: hidden; }
.accordion-header { background: var(--surface-2); padding: 12px 15px; display: flex; justify-content: space-between; align-items: center; cursor: pointer; transition: background 0.2s; }
.accordion-header:hover { background: var(--surface-3); color: var(--text); }
.header-title { display: flex; align-items: center; gap: 10px; }
.accordion-body { padding: 15px; background: var(--surface); border-top: 1px solid var(--border); }
.lock-warning { background: var(--warning-subtle); color: var(--warning-text); padding: 10px; border-radius: var(--radius-sm); margin-bottom: 15px; font-size: var(--fs-base); }
.channel-grid { display: flex; flex-wrap: wrap; gap: 8px; }
.channel-tag { background: var(--surface-3); padding: 5px 10px; border-radius: var(--radius-full); font-size: var(--fs-sm); display: flex; align-items: center; gap: 5px; cursor: pointer; border: 1px solid transparent; }
.channel-tag:hover:not(.disabled) { border-color: var(--accent); }
.channel-tag.disabled { cursor: not-allowed; opacity: 0.7; }

.filter-bar { display: flex; gap: 15px; margin-bottom: 20px; align-items: center; }
.device-list { display: flex; flex-direction: column; gap: 10px; max-height: 400px; overflow-y: auto; }
.device-list-item { display: flex; justify-content: space-between; align-items: center; padding: 15px; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); }

.remove-channel-btn {
  background: none;
  border: none;
  color: var(--danger-text);
  font-size: var(--fs-sm);
  margin-left: 5px;
  cursor: pointer;
  padding: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.remove-channel-btn:hover {
  opacity: 0.7;
}
</style>