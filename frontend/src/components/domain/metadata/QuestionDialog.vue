<template>
  <BaseModal :isOpen="true" :title="$t(question ? 'records.question.edit' : 'records.question.new')" @close="$emit('close')">
    <form data-testid="question-dialog" @submit.prevent="save">
      <div class="form-group">
        <label for="question-name">{{ $t('views.metadata.question') }} *</label>
        <textarea id="question-name" v-model="form.name" rows="2" maxlength="500" class="form-control" :class="{ 'input-invalid': errors.name }"
                  :placeholder="$t('views.metadata.question_placeholder')" @keydown.enter.prevent="save"></textarea>
        <BaseInputError :message="errors.name" />
      </div>
      <div class="form-group">
        <label for="question-type">{{ $t('views.metadata.answer_type') }} *</label>
        <select id="question-type" v-model="form.expected_data_type" class="form-control" :class="{ 'input-invalid': errors.expected_data_type }">
          <option v-for="type in types" :key="type.id" :value="type.id">{{ $t(type.labelKey) }}</option>
        </select>
        <BaseInputError :message="errors.expected_data_type" />
      </div>

      <div v-if="isNumericType" class="form-row form-columns">
        <div class="form-group flex-1">
          <label>{{ $t('views.metadata.min_value') }}</label>
          <input type="number" step="any" v-model="form.min_value" class="form-control" :class="{ 'input-invalid': errors.min_value }" />
          <BaseInputError :message="errors.min_value" />
        </div>
        <div class="form-group flex-1">
          <label>{{ $t('views.metadata.max_value') }}</label>
          <input type="number" step="any" v-model="form.max_value" class="form-control" :class="{ 'input-invalid': errors.max_value }" />
          <BaseInputError :message="errors.max_value" />
        </div>
      </div>
      <div v-else-if="form.expected_data_type === 'STRING'" class="form-group">
        <label>{{ $t('views.metadata.max_length') }}</label>
        <input type="number" step="1" min="1" v-model="form.max_length" class="form-control" :class="{ 'input-invalid': errors.max_length }" />
        <BaseInputError :message="errors.max_length" />
      </div>
      <p v-if="isNumericType || form.expected_data_type === 'STRING'" class="hint-text">{{ $t('views.metadata.limits_hint') }}</p>

      <template v-if="form.expected_data_type === 'SCALE'">
        <div class="form-row form-columns">
          <div class="form-group flex-1">
            <label>{{ $t('views.metadata.scale_from') }}</label>
            <input type="number" step="1" v-model="form.min_value" class="form-control" placeholder="1"
                   :class="{ 'input-invalid': errors.min_value }" />
            <BaseInputError :message="errors.min_value" />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('views.metadata.scale_to') }}</label>
            <input type="number" step="1" v-model="form.max_value" class="form-control" placeholder="5"
                   :class="{ 'input-invalid': errors.max_value }" />
            <BaseInputError :message="errors.max_value" />
          </div>
        </div>
        <p class="hint-text">{{ $t('views.metadata.scale_slider_hint') }}</p>
        <div class="form-row form-columns">
          <div class="form-group flex-1">
            <label>{{ $t('views.metadata.scale_min_label') }}</label>
            <input type="text" v-model="form.scale_min_label" class="form-control" :placeholder="$t('views.metadata.scale_min_placeholder')" />
          </div>
          <div class="form-group flex-1">
            <label>{{ $t('views.metadata.scale_max_label') }}</label>
            <input type="text" v-model="form.scale_max_label" class="form-control" :placeholder="$t('views.metadata.scale_max_placeholder')" />
          </div>
        </div>
        <div class="preview-box">
          <small class="hint-text">{{ $t('views.metadata.preview') }}</small>
          <MetadataValueInput :def="previewDef" v-model="previewValue" />
        </div>
      </template>

      <template v-if="['CHOICE', 'MULTI_CHOICE', 'RANKING'].includes(form.expected_data_type)">
        <div class="form-group">
          <label>{{ $t('views.metadata.choices') }} *</label>
          <textarea v-model="form.choicesText" rows="4" class="form-control" :placeholder="$t('views.metadata.choices_placeholder')"
                    :class="{ 'input-invalid': errors.choices }"></textarea>
          <BaseInputError :message="errors.choices" />
          <p class="hint-text">{{ choicesHint }}</p>
        </div>
        <div v-if="form.expected_data_type === 'MULTI_CHOICE'" class="form-row form-columns">
          <div class="form-group flex-1">
            <label for="def-multi-min">{{ $t('views.metadata.multi_min') }}</label>
            <input id="def-multi-min" type="number" step="1" min="0" v-model="form.min_value" class="form-control"
                   :class="{ 'input-invalid': errors.min_value }" />
            <BaseInputError :message="errors.min_value" />
          </div>
          <div class="form-group flex-1">
            <label for="def-multi-max">{{ $t('views.metadata.multi_max') }}</label>
            <input id="def-multi-max" type="number" step="1" min="1" v-model="form.max_value" class="form-control"
                   :class="{ 'input-invalid': errors.max_value }" />
            <BaseInputError :message="errors.max_value" />
          </div>
        </div>
        <fieldset v-if="form.expected_data_type === 'MULTI_CHOICE' && choiceList.length >= 2" class="form-group exclusive-box"
                  data-testid="exclusive-choices">
          <legend>{{ $t('views.metadata.exclusive') }}</legend>
          <label v-for="choice in choiceList" :key="choice" class="choice-option">
            <input type="checkbox" :value="choice" v-model="form.exclusive" /> {{ choice }}
          </label>
          <BaseInputError :message="errors.exclusive_choices" />
          <p class="hint-text">{{ $t('views.metadata.exclusive_hint') }}</p>
        </fieldset>
        <div v-if="choiceList.length >= 2" class="preview-box">
          <small class="hint-text">{{ $t('views.metadata.preview') }}</small>
          <MetadataValueInput :key="form.expected_data_type + choiceList.join('|')" :def="previewDef" v-model="previewValue" />
        </div>
      </template>

      <div class="form-group">
        <label for="question-description">{{ $t('views.metadata.explanation') }}</label>
        <textarea id="question-description" v-model="form.description" rows="2" class="form-control"
                  :class="{ 'input-invalid': errors.description }"></textarea>
        <BaseInputError :message="errors.description" />
      </div>
      <BaseSearchSelect v-model="form.category" category="metadata" :options="categories" :label="$t('views.metadata.category')"
                        :nullLabel="$t('master_data.none')" :error="errors.category" />

      <p v-if="question && uses > 1" class="note note-warning spaced">{{ $t('form_builder.used_elsewhere', { n: uses - 1 }, uses - 1) }}</p>
      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="saving" data-testid="question-save">
          {{ $t(adding && !question ? 'views.components.add' : 'actions.save') }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import MetadataValueInput from '@/components/ui/MetadataValueInput.vue'
import api, { reportApiError } from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { NEW_QUESTION_TYPES, QUESTION_TYPES } from '@/utils/questionTypes'

const props = defineProps({
  question: { type: Object, default: null },
  template: { type: Object, default: null },
  kind: { type: String, default: 'STRING' },
  uses: { type: Number, default: 0 },
  adding: { type: Boolean, default: false }
})
const emit = defineEmits(['close', 'saved'])

const { t } = useI18n()
const crud = useCrud()
const errors = crud.fieldErrors
const categories = ref([])
const saving = ref(false)

const start = props.question || props.template || {}
const types = start.expected_data_type === 'JSON' ? QUESTION_TYPES : NEW_QUESTION_TYPES
const form = ref({
  name: start.name || '',
  category: start.category ?? null,
  expected_data_type: start.expected_data_type || props.kind,
  description: start.description || '',
  min_value: start.min_value ?? '',
  max_value: start.max_value ?? '',
  max_length: start.max_length ?? '',
  choicesText: (start.choices || []).join('\n'),
  exclusive: [...(start.exclusive_choices || [])],
  scale_min_label: start.scale_min_label || '',
  scale_max_label: start.scale_max_label || ''
})

const isNumericType = computed(() => ['INTEGER', 'FLOAT'].includes(form.value.expected_data_type))
const choicesHint = computed(() => ({
  RANKING: t('views.metadata.ranking_hint'),
  MULTI_CHOICE: t('views.metadata.multi_choice_hint')
}[form.value.expected_data_type] || t('views.metadata.choices_hint')))
const choiceList = computed(() => (form.value.choicesText || '').split('\n').map(choice => choice.trim()).filter(Boolean))
const exclusive = computed(() => (form.value.exclusive || []).filter(choice => choiceList.value.includes(choice)))
const toNumber = (value) => (value === '' || value === null || value === undefined ? null : Number(value))

const previewValue = ref('')
const previewDef = computed(() => ({
  id: 'preview', expected_data_type: form.value.expected_data_type,
  min_value: toNumber(form.value.min_value), max_value: toNumber(form.value.max_value),
  choices: choiceList.value, exclusive_choices: exclusive.value,
  scale_min_label: form.value.scale_min_label, scale_max_label: form.value.scale_max_label
}))

const save = async () => {
  crud.clearErrors()
  if (!form.value.name.trim()) {
    errors.value.name = t('errors.required_field')
    return
  }
  const rest = { ...form.value }
  delete rest.choicesText
  delete rest.exclusive
  const payload = {
    ...rest, name: rest.name.replace(/\s*\n\s*/g, ' ').trim(), choices: choiceList.value, exclusive_choices: exclusive.value,
    min_value: toNumber(rest.min_value), max_value: toNumber(rest.max_value), max_length: toNumber(rest.max_length)
  }
  saving.value = true
  try {
    const { data } = props.question
      ? await api.put(`metadata/definitions/${props.question.id}/`, payload, { hideToast: props.adding })
      : await api.post('metadata/definitions/', payload, { hideToast: props.adding })
    emit('saved', data)
  } catch (error) {
    crud.handleFormError(error, t)
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  try {
    categories.value = (await api.get('category/metadata/')).data
  } catch (error) { reportApiError(error) }
})
</script>

<style scoped>
.preview-box { margin: 0 0 var(--space-4); padding: var(--space-3); border: 1px dashed var(--border); border-radius: var(--radius); }
.exclusive-box { border: none; padding: 0; margin: 0 0 var(--space-4); display: flex; flex-wrap: wrap; gap: var(--space-2) var(--space-4); }
.exclusive-box legend { font-weight: 600; font-size: var(--fs-sm); margin-bottom: var(--space-2); padding: 0; }
.exclusive-box .choice-option { display: inline-flex; align-items: center; gap: var(--space-2); }
.exclusive-box .hint-text { flex-basis: 100%; margin: 0; }
.spaced { margin-top: var(--space-3); }
</style>
