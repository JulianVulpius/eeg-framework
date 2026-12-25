<template>
  <BaseModal 
    :isOpen="isOpen" 
    :title="$t('metadata_filter.title')"
    @close="closeModal"
  >
    <div class="metadata-filter-builder" v-if="!isLoading">
      
      <div class="logic-toggle">
        <label>
          <input type="radio" value="AND" v-model="matchType"> 
          {{ $t('metadata_filter.match_and') }}
        </label>
        <label>
          <input type="radio" value="OR" v-model="matchType"> 
          {{ $t('metadata_filter.match_or') }}
        </label>
      </div>

      <hr />

      <div class="rules-container">
        <div v-for="(rule, index) in rules" :key="index" class="rule-row">
          
          <div class="rule-col flex-2">
            <select v-model="rule.definition" class="form-control" :aria-label="$t('metadata_filter.field')" @change="handleDefinitionChange(rule)">
              <option :value="null">{{ $t('metadata_filter.select_def') }}</option>
              <optgroup v-for="group in formattedDefinitions" :key="group.groupId" :label="group.groupName">
                <option v-for="def in group.defs" :key="def.id" :value="def.id">
                  {{ def.name }}
                </option>
              </optgroup>
            </select>
          </div>

          <div class="rule-col flex-1">
            <select v-model="rule.operator" class="form-control" :aria-label="$t('metadata_filter.operator')"
                    :disabled="!rule.definition || getDefType(rule.definition) === 'BOOLEAN'">
              <option value="exact">
                {{ getDefType(rule.definition) === 'MULTI_CHOICE' ? $t('metadata_filter.op_includes') : `== (${$t('metadata_filter.op_exact')})` }}
              </option>
              
              <option v-if="['STRING', 'RANKING', 'CHOICE', 'MULTI_CHOICE'].includes(getDefType(rule.definition))" value="contains">
                {{ $t('metadata_filter.op_contains') }}
              </option>
              
              <template v-if="['INTEGER', 'FLOAT', 'SCALE'].includes(getDefType(rule.definition))">
                <option value="gt">&gt; ({{ $t('metadata_filter.op_gt') }})</option>
                <option value="gte">&gt;= ({{ $t('metadata_filter.op_gte') }})</option>
                <option value="lt">&lt; ({{ $t('metadata_filter.op_lt') }})</option>
                <option value="lte">&lt;= ({{ $t('metadata_filter.op_lte') }})</option>
              </template>
              <template v-if="['DATE', 'DATETIME'].includes(getDefType(rule.definition))">
                <option value="gt">{{ $t('metadata_filter.op_after') }}</option>
                <option value="gte">{{ $t('metadata_filter.op_from') }}</option>
                <option value="lt">{{ $t('metadata_filter.op_before') }}</option>
                <option value="lte">{{ $t('metadata_filter.op_until') }}</option>
              </template>
            </select>
          </div>

          <div class="rule-col flex-2">
            <template v-if="rule.definition">
              <select v-if="getDefType(rule.definition) === 'BOOLEAN'" v-model="rule.value" class="form-control"
                      :aria-label="$t('metadata_filter.value')">
                <option value="true">{{ $t('common.yes')}}</option>
                <option value="false">{{ $t('common.no')}}</option>
              </select>
              <select
                v-else-if="['CHOICE', 'MULTI_CHOICE'].includes(getDefType(rule.definition)) && rule.operator === 'exact'"
                v-model="rule.value" class="form-control" :aria-label="$t('metadata_filter.value')"
              >
                <option v-for="choice in getDefChoices(rule.definition)" :key="choice" :value="choice">{{ choice }}</option>
              </select>
              <input :aria-label="$t('metadata_filter.value')" 
                v-else
                :type="inputType(rule.definition)"
                v-model="rule.value"
                class="form-control"
                :placeholder="$t('metadata_filter.value')"
              />
            </template>
            <input v-else type="text" class="form-control" disabled :aria-label="$t('metadata_filter.value')" />
          </div>

          <button type="button" class="btn-icon text-danger" :title="$t('common.remove')" :aria-label="$t('common.remove')"
                  @click="removeRule(index)">
            <AppIcon name="trash" />
          </button>
        </div>
      </div>

      <button class="btn-secondary mt-2" @click="addRule"><AppIcon name="plus" /> {{ $t('metadata_filter.add_rule') }}</button>

      <div class="modal-actions" style="margin-top: 2rem; display: flex; gap: 10px; justify-content: flex-end;">
        <button class="btn-secondary" @click="closeModal">{{ $t('actions.cancel') }}</button>
        <button class="btn-secondary" style="background-color: var(--warning); color: var(--on-accent); border-color: var(--warning);"
                @click="clearFilter">
          {{ $t('metadata_filter.clear') }}
        </button>
        <button class="btn-primary" @click="applyFilter" :disabled="!isValid">{{ $t('metadata_filter.apply') }}</button>
      </div>

    </div>
    <div v-else class="loading-state">
      <p>{{ $t('common.loading') }}</p>
    </div>
  </BaseModal>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import api from '@/services/api'
import BaseModal from '@/components/ui/BaseModal.vue'

const props = defineProps({
  isOpen: Boolean,
  contentTypeId: Number
})

const emit = defineEmits(['close', 'apply', 'clear'])

const isLoading = ref(false)
const matchType = ref('AND')
const rules = ref([])

const allGroups = ref([])
const allDefinitions = ref([])
const usedIds = ref({ group_ids: [], definition_ids: [] })

const isValid = computed(() => {
  return rules.value.length > 0 && rules.value.every(r => r.definition && (r.value !== '' && r.value !== null))
})

const formattedDefinitions = computed(() => {
  const result = []
  allGroups.value.forEach(group => {
    if (usedIds.value.group_ids?.includes(group.id)) {
      if (group.assigned_definitions && group.assigned_definitions.length > 0) {
        const defs = group.assigned_definitions
          .map(id => allDefinitions.value.find(d => d.id === id))
          .filter(Boolean)
          .filter(def => usedIds.value.definition_ids?.includes(def.id))
        
        if (defs.length > 0) {
          result.push({ groupId: group.id, groupName: group.name, defs })
        }
      }
    }
  })
  return result
})

const getDefType = (id) => allDefinitions.value.find(d => d.id === id)?.expected_data_type || 'STRING'
const getDefChoices = (id) => allDefinitions.value.find(d => d.id === id)?.choices || []
const inputType = (id) => ({
  INTEGER: 'number', FLOAT: 'number', SCALE: 'number', DATE: 'date', DATETIME: 'datetime-local'
}[getDefType(id)] || 'text')

const handleDefinitionChange = (rule) => {
  rule.value = ''
  rule.operator = 'exact'
}

const loadData = async () => {
  if (!props.contentTypeId) return
  isLoading.value = true
  try {
    const [groupsRes, defsRes, usedIdsRes] = await Promise.all([
      api.get('metadata/groups/'),
      api.get('metadata/definitions/'),
      api.get('metadata-instances/used-ids/', { params: { content_type: props.contentTypeId } })
    ])
    allGroups.value = groupsRes.data
    allDefinitions.value = defsRes.data
    usedIds.value = usedIdsRes.data
  } catch (e) {
    console.error(e)
  } finally {
    isLoading.value = false
  }
}

watch(() => props.isOpen, (newVal) => {
  if (newVal) {
    loadData()
  }
  if (newVal && rules.value.length === 0) {
    addRule()
  }
})

const addRule = () => {
  rules.value.push({ definition: null, operator: 'exact', value: '' })
}

const removeRule = (index) => {
  rules.value.splice(index, 1)
  if (rules.value.length === 0) addRule()
}

const applyFilter = () => {
  emit('apply', { matchType: matchType.value, rules: rules.value })
  closeModal()
}

const clearFilter = () => {
  rules.value = []
  emit('clear')
  closeModal()
}

const closeModal = () => emit('close')
</script>

<style scoped>
.logic-toggle { display: flex; gap: 1.5rem; margin-bottom: 1rem; }
.rule-row { display: flex; gap: 0.5rem; margin-bottom: 0.5rem; align-items: center; }
.rule-col { display: flex; flex-direction: column; }
</style>