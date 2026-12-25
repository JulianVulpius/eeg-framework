<template>
  <BaseModal :isOpen="isOpen" :title="$t('metadata_filter.title')" @close="$emit('close')">
    <div v-if="loading" class="loading-state">{{ $t('common.loading') }}</div>
    <template v-else>
      <div class="match">
        <label><input v-model="matchType" type="radio" value="AND" /> {{ $t('metadata_filter.match_and') }}</label>
        <label><input v-model="matchType" type="radio" value="OR" /> {{ $t('metadata_filter.match_or') }}</label>
      </div>
      <hr />

      <div v-for="(rule, index) in rules" :key="index" class="rule">
        <select v-model="rule.definition" class="form-control flex-2" :aria-label="$t('metadata_filter.field')"
                @change="Object.assign(rule, { operator: 'exact', value: '' })">
          <option :value="null">{{ $t('metadata_filter.select_def') }}</option>
          <optgroup v-for="form in usedForms" :key="form.id" :label="form.name">
            <option v-for="question in form.questions" :key="question.id" :value="question.id">{{ question.name }}</option>
          </optgroup>
        </select>
        <select v-model="rule.operator" class="form-control flex-1" :aria-label="$t('metadata_filter.operator')"
                :disabled="!rule.definition || typeOf(rule) === 'BOOLEAN'">
          <option v-for="[operator, label] in operatorsOf(rule)" :key="operator" :value="operator">{{ label }}</option>
        </select>
        <select v-if="choicesOf(rule)" v-model="rule.value" class="form-control flex-2" :aria-label="$t('metadata_filter.value')">
          <option v-for="[value, label] in choicesOf(rule)" :key="value" :value="value">{{ label }}</option>
        </select>
        <input v-else v-model="rule.value" :type="INPUTS[typeOf(rule)] || 'text'" class="form-control flex-2" :disabled="!rule.definition"
               :aria-label="$t('metadata_filter.value')" :placeholder="rule.definition ? $t('metadata_filter.value') : ''" />
        <button type="button" class="btn-icon text-danger" :title="$t('common.remove')" :aria-label="$t('common.remove')" @click="removeRule(index)">
          <AppIcon name="trash" />
        </button>
      </div>
      <button type="button" class="btn-secondary mt-2" @click="addRule"><AppIcon name="plus" /> {{ $t('metadata_filter.add_rule') }}</button>

      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="button" class="btn-warning" @click="clear">{{ $t('metadata_filter.clear') }}</button>
        <button type="button" class="btn-primary" :disabled="!isComplete" @click="apply">{{ $t('metadata_filter.apply') }}</button>
      </div>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import api from '@/services/api'
import { isGiven } from '@/utils/values'

const INPUTS = { INTEGER: 'number', FLOAT: 'number', SCALE: 'number', DATE: 'date', DATETIME: 'datetime-local' }
const NUMBER_OPERATORS = [['gt', '>', 'op_gt'], ['gte', '>=', 'op_gte'], ['lt', '<', 'op_lt'], ['lte', '<=', 'op_lte']]
const DATE_OPERATORS = [['gt', 'op_after'], ['gte', 'op_from'], ['lt', 'op_before'], ['lte', 'op_until']]
const WITH_CONTAINS = ['STRING', 'RANKING', 'CHOICE', 'MULTI_CHOICE']

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  contentTypeId: { type: Number, default: null }
})
const emit = defineEmits(['close', 'apply', 'clear'])

const { t } = useI18n()
const loading = ref(false)
const matchType = ref('AND')
const rules = ref([])
const forms = ref([])
const used = ref({ group_ids: [], definition_ids: [] })

const usedForms = computed(() => forms.value
  .filter(form => used.value.group_ids.includes(form.id))
  .map(form => ({ ...form, questions: form.full_definitions.filter(({ id }) => used.value.definition_ids.includes(id)) }))
  .filter(form => form.questions.length))
const questions = computed(() => new Map(usedForms.value.flatMap(form => form.questions).map(question => [question.id, question])))
const typeOf = (rule) => questions.value.get(rule.definition)?.expected_data_type || 'STRING'
const isComplete = computed(() => rules.value.length > 0 && rules.value.every(rule => rule.definition && isGiven(rule.value)))

const text = (key) => t(`metadata_filter.${key}`)
const operatorsOf = (rule) => {
  const type = typeOf(rule)
  const operators = [['exact', type === 'MULTI_CHOICE' ? text('op_includes') : `== (${text('op_exact')})`]]
  if (WITH_CONTAINS.includes(type)) operators.push(['contains', text('op_contains')])
  if (INPUTS[type] === 'number') operators.push(...NUMBER_OPERATORS.map(([operator, sign, key]) => [operator, `${sign} (${text(key)})`]))
  if (['DATE', 'DATETIME'].includes(type)) operators.push(...DATE_OPERATORS.map(([operator, key]) => [operator, text(key)]))
  return operators
}
const choicesOf = (rule) => {
  const type = typeOf(rule)
  if (type === 'BOOLEAN') return [['true', t('common.yes')], ['false', t('common.no')]]
  if (!['CHOICE', 'MULTI_CHOICE'].includes(type) || rule.operator !== 'exact') return null
  return (questions.value.get(rule.definition).choices || []).map(choice => [choice, choice])
}

const load = async () => {
  if (!props.contentTypeId) return
  loading.value = true
  try {
    const [allForms, usedIds] = await Promise.all([
      api.get('metadata/groups/'), api.get('metadata-instances/used-ids/', { params: { content_type: props.contentTypeId } })
    ])
    forms.value = allForms.data
    used.value = usedIds.data
  } catch (error) { console.error(error) } finally {
    loading.value = false
  }
}

const addRule = () => { rules.value.push({ definition: null, operator: 'exact', value: '' }) }
const removeRule = (index) => {
  rules.value.splice(index, 1)
  if (!rules.value.length) addRule()
}

watch(() => props.isOpen, (open) => {
  if (!open) return
  load()
  if (!rules.value.length) addRule()
})

const apply = () => {
  emit('apply', { matchType: matchType.value, rules: rules.value })
  emit('close')
}
const clear = () => {
  rules.value = []
  emit('clear')
  emit('close')
}
</script>

<style scoped>
.match { display: flex; gap: 1.5rem; margin-bottom: 1rem; }
.rule { display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem; }
</style>
