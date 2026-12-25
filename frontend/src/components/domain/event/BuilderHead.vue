<template>
  <div class="builder-head">
    <div class="head-line">
      <router-link :to="back" class="back" data-testid="builder-back"><AppIcon name="arrowLeft" :size="14" /> {{ backLabel }}</router-link>
      <span class="state" role="status" data-testid="builder-state">
        <template v-if="state">
          <AppIcon :name="state === 'saved' ? 'check' : 'refresh'" :tone="state === 'saved' ? 'ok' : 'muted'" :size="14" />
          {{ $t(`flow.state_${state}`) }}
        </template>
      </span>
      <div class="header-actions"><slot></slot></div>
    </div>
    <h1 v-if="!canEdit" class="page-title">{{ record.name }}</h1>
    <template v-else>
      <input v-model="form.name" type="text" maxlength="120" class="title-input" :aria-label="$t('common.name')" data-testid="builder-name"
             @change="save" @keydown.enter="$event.target.blur()" />
      <BaseInputError :message="errors.name" />
      <div class="head-fields">
        <textarea v-model="form.description" rows="1" class="form-control" :aria-label="$t('common.description')"
                  :placeholder="$t('flow.description_placeholder')" data-testid="builder-description" @change="save"></textarea>
        <select v-if="'scope' in form" v-model="form.scope" class="form-control" :aria-label="$t('views.pages.scope')" data-testid="builder-scope"
                @change="save">
          <option v-for="scope in PAGE_SCOPES" :key="scope" :value="scope">{{ $t(`views.pages.scope_${scope.toLowerCase()}`) }}</option>
        </select>
        <BaseSearchSelect :modelValue="form.category" :category="category" :options="categories" :placeholder="$t('master_data.category')"
                          :nullLabel="$t('master_data.no_category')" :error="errors.category" class="category"
                          @update:modelValue="form.category = $event; save()" />
      </div>
    </template>
    <p v-if="!canEdit && record.description" class="page-lead">{{ record.description }}</p>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import api, { reportApiError } from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { useUnsaved } from '@/composables/useUnsaved'
import { PAGE_SCOPES } from '@/utils/pages'
import { safeRedirect } from '@/utils/permissions'

const props = defineProps({
  record: { type: Object, required: true },
  endpoint: { type: String, required: true },
  category: { type: String, required: true },
  list: { type: String, required: true },
  listLabel: { type: String, required: true },
  canEdit: { type: Boolean, default: true },
  working: { type: Boolean, default: false },
  failed: { type: Boolean, default: false }
})
const emit = defineEmits(['saved'])

const { t } = useI18n()
const route = useRoute()
const crud = useCrud()
const errors = crud.fieldErrors
const categories = ref([])
const saving = ref(false)
const touched = ref(false)
const pick = (record) => ({
  name: record.name,
  description: record.description || '',
  category: record.category ?? null,
  ...('scope' in record ? { scope: record.scope || 'ALL' } : {})
})
const form = reactive(pick(props.record))
const dirty = computed(() => JSON.stringify(form) !== JSON.stringify(pick(props.record)))
const state = computed(() => {
  if (saving.value || props.working) return 'saving'
  return touched.value && !dirty.value && !props.failed ? 'saved' : ''
})
watch(() => props.working, () => { touched.value = true })

const from = computed(() => (route.query.from ? safeRedirect(String(route.query.from)) : ''))
const back = computed(() => from.value || props.list)
const backLabel = computed(() => (from.value ? t('actions.back') : props.listLabel))

const save = async () => {
  if (!dirty.value) return
  crud.clearErrors()
  if (!form.name.trim()) {
    errors.value.name = t('errors.required_field')
    return
  }
  saving.value = true
  try {
    const { data } = await api.patch(`${props.endpoint}/${props.record.id}/`, { ...form }, { hideToast: true })
    touched.value = true
    emit('saved', data)
  } catch (error) {
    crud.handleFormError(error, t)
  } finally {
    saving.value = false
  }
}
useUnsaved(() => props.canEdit && dirty.value, { save })

onMounted(async () => {
  if (!props.canEdit) return
  try {
    categories.value = (await api.get(`category/${props.category}/`)).data
  } catch (error) { reportApiError(error) }
})
</script>

<style scoped>
.builder-head { margin-bottom: var(--space-4); }
.head-line { display: flex; align-items: center; gap: var(--space-3); flex-wrap: wrap; min-height: 40px; }
.back { display: inline-flex; align-items: center; gap: 6px; color: var(--accent-text); text-decoration: none; font-size: var(--fs-sm); }
.back:hover { text-decoration: underline; }
.state { display: inline-flex; align-items: center; gap: 6px; color: var(--text-muted); font-size: var(--fs-sm); }
.head-line .header-actions { margin-left: auto; }
.title-input {
  width: 100%; padding: 4px 8px; margin: 0 -8px; border: 1px solid transparent; border-radius: var(--radius); background: transparent;
  font: inherit; font-size: var(--fs-2xl, 1.6rem); font-weight: var(--fw-semibold); color: var(--text);
}
.title-input:hover { border-color: var(--border); background: var(--surface); }
.title-input:focus { border-color: var(--accent); background: var(--surface); outline: none; box-shadow: 0 0 0 3px var(--accent-subtle); }
.head-fields { display: grid; grid-template-columns: minmax(0, 1fr) repeat(auto-fit, minmax(180px, 220px)); gap: var(--space-3);
  margin-top: var(--space-2); }
.head-fields textarea { min-height: 38px; resize: vertical; }
@media (max-width: 760px) { .head-fields { grid-template-columns: minmax(0, 1fr); } }
</style>
