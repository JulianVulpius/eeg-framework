<template>
  <BaseModal :isOpen="true" :title="title" customClass="large-modal" @close="$emit('close')">
    <form data-testid="component-dialog" @submit.prevent="save">
      <div v-if="!component && !kind" class="form-group">
        <span class="config-title">{{ $t('views.components.type') }} *</span>
        <div class="kinds" role="group" :aria-label="$t('views.components.type')">
          <button v-for="entry in kinds" :key="entry.id" type="button" class="kind" :class="{ active: chosen === entry.id }"
                  :aria-pressed="chosen === entry.id ? 'true' : 'false'" :data-testid="`kind-${entry.id}`" @click="choose(entry.id)">
            <AppIcon :name="entry.icon" :size="18" /> {{ entry.name }}
          </button>
        </div>
      </div>

      <ComponentSettings v-if="chosen" :key="chosen" v-model="parameter" :kind="chosen" :name="form.name" :error="errors.parameter" class="settings"
                         @suggest="suggested = $event" />

      <template v-if="chosen">
        <div class="form-group">
          <label for="component-name">{{ $t('common.name') }}</label>
          <input id="component-name" v-model="form.name" type="text" maxlength="150" class="form-control" :class="{ 'input-invalid': errors.name }"
                 :placeholder="suggested" />
          <small class="hint-text">{{ $t('views.components.name_hint') }}</small>
          <BaseInputError :message="errors.name" />
        </div>
        <details class="more" :open="moreOpen">
          <summary>{{ $t('common.more_details') }}</summary>
          <div class="form-group">
            <label>{{ $t('master_data.category') }}</label>
            <BaseSearchSelect v-model="form.category" category="component" :options="categories" :nullLabel="$t('master_data.none')"
                              :error="errors.category" />
          </div>
          <div class="form-group">
            <label for="component-description">{{ $t('common.description') }}</label>
            <textarea id="component-description" v-model="form.description" rows="2" class="form-control"></textarea>
          </div>
        </details>
      </template>
      <p v-if="component && uses > 1" class="note note-warning">{{ $t('views.components.used_elsewhere', { n: uses - 1 }, uses - 1) }}</p>
      <BaseInputError :message="errors.non_field_errors" />
      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="saving || !chosen" data-testid="component-save">
          {{ $t(component || !adding ? 'actions.save' : 'views.components.add') }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import ComponentSettings from '@/components/domain/event/ComponentSettings.vue'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useCrud } from '@/composables/useCrud'
import { COMPONENT_KINDS, parameterOf, parameterReady } from '@/utils/componentKinds'
import { componentTypeName } from '@/utils/componentTypes'

const props = defineProps({
  component: { type: Object, default: null },
  kind: { type: String, default: '' },
  types: { type: Array, required: true },
  uses: { type: Number, default: 0 },
  adding: { type: Boolean, default: false }
})
const emit = defineEmits(['close', 'saved'])

const { t } = useI18n()
const auth = useAuth()
const crud = useCrud()
const errors = crud.fieldErrors

const typeOf = (identifier) => props.types.find(type => type.identifier === identifier)
const kinds = computed(() => [
  ...COMPONENT_KINDS.filter((entry) => typeOf(entry.id)).map((entry) => ({ ...entry, name: componentTypeName(typeOf(entry.id), t) })),
  ...props.types
    .filter((type) => !COMPONENT_KINDS.some((entry) => entry.id === type.identifier))
    .map((type) => ({ id: type.identifier, icon: 'blocks', name: componentTypeName(type, t) }))
])
const chosen = ref(props.component ? props.types.find(type => type.id === props.component.component_type)?.identifier || '' : props.kind)
const parameter = ref(parameterOf(chosen.value, props.component?.parameter))
const form = reactive({
  name: props.component?.name || '',
  category: props.component?.category ?? null,
  description: props.component?.description || ''
})
const suggested = ref('')
const saving = ref(false)
const categories = ref([])
const moreOpen = computed(
  () => !!auth.appSettings.value.categories_required || !!form.category || !!props.component?.description || !!errors.value.category
)

const title = computed(() => {
  const name = chosen.value ? componentTypeName(typeOf(chosen.value) || { name: chosen.value }, t) : ''
  if (props.component) return `${t('records.component.edit')} · ${name}`
  return name ? `${t('records.component.new')} · ${name}` : t('records.component.new')
})

const choose = (id) => {
  chosen.value = id
  suggested.value = ''
  parameter.value = parameterOf(id, {})
}

watch(parameter, () => { errors.value.parameter = '' })

const save = async () => {
  crud.clearErrors()
  if (!parameterReady(chosen.value, parameter.value)) {
    errors.value.parameter = t('errors.required_field')
    return
  }
  const name = form.name.trim() || suggested.value
  if (!name) {
    errors.value.name = t('errors.required_field')
    return
  }
  const payload = {
    name: name.slice(0, 150), category: form.category, description: form.description,
    component_type: props.component?.component_type || typeOf(chosen.value).id, parameter: parameter.value
  }
  saving.value = true
  try {
    const { data } = props.component
      ? await api.put(`components/${props.component.id}/`, payload, { hideToast: props.adding })
      : await api.post('components/', payload, { hideToast: props.adding })
    emit('saved', data)
  } catch (error) {
    crud.handleFormError(error, t)
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  try {
    categories.value = (await api.get('category/component/')).data
  } catch (error) { reportApiError(error) }
})
</script>

<style scoped>
.config-title { display: block; margin-bottom: var(--space-2); font-weight: var(--fw-semibold); }
.kinds { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: var(--space-2); }
.kind {
  display: flex; align-items: center; gap: var(--space-2); min-height: 44px; padding: var(--space-2) var(--space-3); text-align: left;
  cursor: pointer;
  border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); color: var(--text); font: inherit;
}
.kind:hover { border-color: var(--border-strong); }
.kind.active { border-color: var(--accent); background: var(--accent-subtle); color: var(--accent-text); font-weight: var(--fw-semibold); }
.settings { margin-bottom: var(--space-4); }
.more { margin-bottom: var(--space-3); }
.more summary { cursor: pointer; font-size: var(--fs-sm); color: var(--accent-text); margin-bottom: var(--space-3); }
</style>
