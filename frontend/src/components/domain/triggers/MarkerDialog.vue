<template>
  <BaseModal :isOpen="true" :title="$t(`records.${title}`)" @close="$emit('close')">
    <form data-testid="marker-dialog" @submit.prevent="save">
      <fieldset v-if="!pair" class="kinds">
        <legend>{{ $t('marker_dialog.kind') }}</legend>
        <label v-for="entry in kinds" :key="entry" class="kind">
          <input v-model="kind" type="radio" :value="entry"
                 :data-testid="`marker-${entry}`" /> <span>{{ $t(`marker_dialog.${entry}`) }}<small>{{ $t(`marker_dialog.${entry}_hint`) }}</small>
                 </span>
        </label>
      </fieldset>
      <div class="form-group">
        <label for="marker-name">{{ $t('common.name') }} *</label>
        <input id="marker-name" v-model="form.name" type="text" maxlength="90" class="form-control" :class="{ 'input-invalid': errors.name }"
               :placeholder="$t(kind === 'single' ? 'marker_dialog.single_example' : 'marker_dialog.pair_example')" />
        <BaseInputError :message="errors.name" />
      </div>
      <div v-if="kind === 'single'" class="form-group">
        <label for="marker-code">{{ $t('views.triggers.trigger_character') }} *</label>
        <input id="marker-code" v-model="form.code" type="text" maxlength="50" class="form-control code" :class="{ 'input-invalid': errors.code }" />
        <BaseInputError :message="errors.code" />
      </div>
      <div v-else-if="kind === 'pair'" class="form-row">
        <div class="form-group flex-1">
          <label for="marker-start">{{ $t('marker_dialog.start_code') }} *</label>
          <input id="marker-start" v-model="form.code" type="text" maxlength="50" class="form-control code"
                 :class="{ 'input-invalid': errors.code }" />
          <BaseInputError :message="errors.code" />
        </div>
        <div class="form-group flex-1">
          <label for="marker-end">{{ $t('marker_dialog.end_code') }} *</label>
          <input id="marker-end" v-model="form.endCode" type="text" maxlength="50" class="form-control code"
                 :class="{ 'input-invalid': errors.endCode }" />
          <BaseInputError :message="errors.endCode" />
        </div>
      </div>
      <template v-else>
        <BaseSearchSelect v-model="form.start" :options="options" :label="$t('views.triggers.start_trigger')" required :error="errors.start" />
        <BaseSearchSelect v-model="form.end" :options="options" :label="$t('views.triggers.end_trigger')" required :error="errors.end" />
      </template>
      <p v-if="kind === 'pair' && form.name.trim()" class="hint-text">{{ $t('marker_dialog.creates', { start: startName, end: endName }) }}</p>
      <BaseInputError :message="errors.general" />
      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="saving" data-testid="marker-save">{{ $t('actions.save') }}</button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import api, { apiErrorMessage } from '@/services/api'
import { forgetErrorsOnEdit } from '@/composables/useCrud'
import { freeCodes } from '@/utils/signals/markerCodes'

const props = defineProps({
  kinds: { type: Array, default: () => ['single', 'pair'] },
  definitions: { type: Array, required: true },
  pair: { type: Object, default: null }
})
const emit = defineEmits(['close', 'saved'])

const QUIET = { silentErrors: true }
const { t } = useI18n()
const kind = ref(props.pair ? 'existing' : props.kinds[0])
const [first = '', second = ''] = freeCodes(props.definitions, 2)
const form = reactive({
  name: props.pair?.name || '',
  code: first,
  endCode: second,
  start: props.pair?.start_trigger ?? null,
  end: props.pair?.end_trigger ?? null
})
const errors = reactive({ name: '', code: '', endCode: '', start: '', end: '', general: '' })
forgetErrorsOnEdit(errors, form)
const saving = ref(false)
const made = {}

const title = computed(() => {
  if (props.pair) return 'marker_pair.edit'
  return props.kinds.includes('single') ? 'marker_definition.new' : 'marker_pair.new'
})
const options = computed(() => props.definitions.map(entry => ({ id: entry.id, name: `${entry.name} (${entry.trigger_character})` })))
const startName = computed(() => t('marker_dialog.start_name', { name: form.name.trim() }))
const endName = computed(() => t('marker_dialog.end_name', { name: form.name.trim() }))

const check = () => {
  Object.keys(errors).forEach(key => { errors[key] = '' })
  const needed = { single: ['code'], pair: ['code', 'endCode'], existing: ['start', 'end'] }[kind.value]
  for (const key of ['name', ...needed]) if (!String(form[key] ?? '').trim()) errors[key] = t('errors.required_field')
  if (kind.value === 'pair' && form.code.trim() && form.code.trim() === form.endCode.trim()) errors.endCode = t('marker_dialog.same_code')
  return !Object.values(errors).some(Boolean)
}

const define = async (name, code, key) => {
  if (made[key]?.name === name && made[key]?.trigger_character === code) return made[key]
  made[key] = (await api.post('triggers/definitions/', { name, trigger_character: code }, { ...QUIET, hideToast: true })).data
  return made[key]
}

const save = async () => {
  if (!check()) return
  saving.value = true
  const name = form.name.trim()
  try {
    if (kind.value === 'single') {
      emit('saved', {
        definitions: [(await api.post('triggers/definitions/', { name, trigger_character: form.code.trim() }, QUIET)).data],
        pair: null
      })
      return
    }
    const definitions = kind.value === 'pair'
      ? [await define(startName.value, form.code.trim(), 'start'), await define(endName.value, form.endCode.trim(), 'end')]
      : []
    const payload = { name, start_trigger: definitions[0]?.id ?? form.start, end_trigger: definitions[1]?.id ?? form.end }
    const { data } = props.pair
      ? await api.put(`triggers/pairs/${props.pair.id}/`, payload, QUIET)
      : await api.post('triggers/pairs/', payload, QUIET)
    emit('saved', { definitions, pair: data })
  } catch (error) {
    errors.general = apiErrorMessage(error, t('errors.save_failed'))
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.kinds { border: none; margin: 0 0 var(--space-4); padding: 0; display: grid; gap: var(--space-2); }
.kinds legend { margin-bottom: var(--space-2); font-weight: var(--fw-semibold); }
.kind { display: flex; align-items: flex-start; gap: var(--space-2); font-weight: normal; margin: 0; cursor: pointer; }
.kind input { margin-top: 4px; }
.kind small { display: block; color: var(--text-muted); font-size: var(--fs-xs); }
.code { max-width: 160px; }
</style>
