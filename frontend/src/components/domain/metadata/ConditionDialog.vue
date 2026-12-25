<template>
  <BaseModal :isOpen="true" :title="$t('conditions.title')" @close="$emit('close')">
    <form data-testid="condition-dialog" @submit.prevent="save">
      <p class="hint-text">{{ $t('conditions.intro', { name: question.name }) }}</p>
      <div v-if="sources.length" class="form-group">
        <label for="condition-source">{{ $t('conditions.source') }}</label>
        <select id="condition-source" v-model="sourceId" class="form-control" @change="start(null)">
          <option v-for="entry in sources" :key="entry.id" :value="entry.id">{{ entry.name }}</option>
        </select>
      </div>
      <p v-if="!source" class="note note-warning">{{ $t('conditions.no_source') }}</p>
      <div v-else-if="numeric" class="form-row form-columns">
        <div class="form-group flex-1">
          <label for="condition-min">{{ $t('conditions.min') }}</label>
          <input id="condition-min" v-model="min" type="number" step="any" class="form-control" />
        </div>
        <div class="form-group flex-1">
          <label for="condition-max">{{ $t('conditions.max') }}</label>
          <input id="condition-max" v-model="max" type="number" step="any" class="form-control" />
        </div>
      </div>
      <fieldset v-else class="answers">
        <legend>{{ $t('conditions.answers') }}</legend>
        <label v-for="option in options" :key="option" class="answer">
          <input v-model="values" type="checkbox" :value="option" /> {{ nameOf(option) }}
        </label>
      </fieldset>
      <BaseInputError :message="problem" />
      <p class="hint-text">{{ $t('conditions.hint') }}</p>
      <div class="modal-actions">
        <button v-if="question.condition" type="button" class="btn-secondary always" data-testid="condition-remove" @click="$emit('save', null)">
          {{ $t('conditions.always') }}
        </button>
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button v-if="source" type="submit" class="btn-primary" data-testid="condition-save">{{ $t('actions.save') }}</button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import { isNumeric, isUsable, optionsOf } from '@/utils/conditions'

const props = defineProps({
  question: { type: Object, required: true },
  sources: { type: Array, required: true }
})
const emit = defineEmits(['close', 'save'])

const { t } = useI18n()
const sourceId = ref(props.sources.find(entry => entry.id === props.question.condition?.question)?.id ?? props.sources[props.sources.length - 1]?.id)
const values = ref([])
const min = ref('')
const max = ref('')
const problem = ref('')

const source = computed(() => props.sources.find(entry => entry.id === sourceId.value))
const numeric = computed(() => isNumeric(source.value))
const options = computed(() => optionsOf(source.value))
const nameOf = (option) => (source.value.expected_data_type === 'BOOLEAN' ? t(option === 'true' ? 'common.yes' : 'common.no') : option)

const start = (condition) => {
  if (!source.value) return
  values.value = (condition?.values || (source.value.expected_data_type === 'BOOLEAN' ? ['true'] : []))
    .map(String)
    .filter((value) => options.value.includes(value))
  min.value = condition?.min ?? ''
  max.value = condition?.max ?? ''
  problem.value = ''
}
start(sourceId.value === props.question.condition?.question ? props.question.condition : null)

const save = () => {
  const condition = { question: sourceId.value }
  if (numeric.value) {
    if (min.value !== '') condition.min = Number(min.value)
    if (max.value !== '') condition.max = Number(max.value)
    if (condition.min > condition.max) {
      problem.value = t('conditions.wrong_order')
      return
    }
  } else condition.values = options.value.filter(option => values.value.includes(option))
  if (!isUsable(condition, source.value)) {
    problem.value = t(numeric.value ? 'conditions.need_limit' : 'conditions.need_answer')
    return
  }
  emit('save', condition)
}
</script>

<style scoped>
.answers { border: none; margin: 0 0 var(--space-3); padding: 0; display: grid; gap: var(--space-2); }
.answers legend { padding: 0; margin-bottom: var(--space-2); font-weight: var(--fw-semibold); font-size: var(--fs-sm); }
.answer { display: flex; align-items: center; gap: var(--space-2); font-weight: normal; cursor: pointer; }
.always { margin-right: auto; }
</style>
