<template>
  <div class="areas-page">
    <div class="page-header">
      <h1>{{ $t('modules.title') }}</h1>
    </div>
    <p class="page-lead">{{ $t('modules.hint') }}</p>

    <p v-if="loading" class="loading-state">{{ $t('common.loading') }}…</p>
    <form v-else class="card" data-testid="settings-modules" data-tour="areas-card" @submit.prevent="save">
      <p class="field-label">{{ $t('modules.choose') }}</p>
      <div class="module-grid">
        <label v-for="module in MODULES" :key="module.id" class="module-option" :class="{ 'is-off': hidden.includes(module.id) }"
               :for="`area-${module.id}`">
          <input :id="`area-${module.id}`" type="checkbox" :checked="!hidden.includes(module.id)" :disabled="!canEdit"
                 :data-testid="`module-${module.id}`" @change="toggle(module.id, $event.target.checked)" />
          <span class="module-icon" aria-hidden="true"><AppIcon :name="module.icon" :size="20" /></span>
          <span class="module-text">
            <strong>{{ $t(`modules.items.${module.id}.title`) }}</strong>
            <small>{{ $t(`modules.items.${module.id}.text`) }}</small>
          </span>
          <span class="module-state" :class="hidden.includes(module.id) ? 'is-hidden' : 'is-shown'">
            {{ hidden.includes(module.id) ? $t('modules.state_hidden') : $t('modules.state_shown') }}
          </span>
        </label>
      </div>
      <p class="hint-text">{{ $t('modules.after') }}</p>
      <p class="hint-text m-0">{{ $t('modules.always') }}</p>
      <BaseInputError :message="error" />
      <div class="actions">
        <button type="button" class="btn-secondary" :disabled="!canEdit || saving || !changed" @click="reset">{{ $t('modules.undo') }}</button>
        <button type="submit" class="btn-primary" :disabled="!canEdit || saving || !changed" data-testid="areas-save">
          {{ saving ? $t('common.saving') : $t('actions.save') }}
        </button>
      </div>
      <p v-if="!canEdit" class="hint-text m-0">{{ $t('modules.no_right') }}</p>
    </form>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useToast } from '@/composables/useToast'
import { MODULES, cleanHidden } from '@/utils/modules'

const { t } = useI18n()
const auth = useAuth()
const { showToast } = useToast()
const loading = ref(true)
const saving = ref(false)
const error = ref('')
const hidden = ref([])
const saved = ref([])
const canEdit = computed(() => auth.can('areas', 'edit'))
const changed = computed(() => JSON.stringify(hidden.value) !== JSON.stringify(saved.value))

const toggle = (id, shown) => {
  const rest = hidden.value.filter(item => item !== id)
  hidden.value = cleanHidden(shown ? rest : [...rest, id])
}
const reset = () => { hidden.value = [...saved.value] }

const load = async () => {
  loading.value = true
  try {
    saved.value = cleanHidden((await api.get('admin/settings/')).data.hidden_modules)
    hidden.value = [...saved.value]
  } catch (problem) {
    reportApiError(problem)
  } finally {
    loading.value = false
  }
}

const save = async () => {
  if (saving.value || !changed.value) return
  saving.value = true
  error.value = ''
  try {
    const answer = await api.put('admin/settings/', { hidden_modules: hidden.value }, { hideToast: true })
    saved.value = cleanHidden(answer.data.hidden_modules)
    hidden.value = [...saved.value]
    await auth.refresh()
    showToast(t('toast.updated'), 'success')
  } catch (problem) {
    error.value = problem.response?.data?.hidden_modules?.[0] || ''
    if (!error.value) reportApiError(problem)
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.module-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: var(--space-3); margin: var(--space-2) 0 var(--space-3); }
.module-option { display: grid; grid-template-columns: auto auto 1fr; grid-template-areas: 'box icon text' 'box icon state'; column-gap: var(--space-2);
  align-items: start; padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius-lg); background: var(--surface); cursor: pointer; }
.module-option input { grid-area: box; margin-top: 3px; }
.module-icon { grid-area: icon; display: inline-flex; color: var(--accent-text); margin-top: 1px; }
.module-text { grid-area: text; display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.module-text small { color: var(--text-2); font-size: var(--fs-sm); line-height: 1.4; }
.module-state { grid-area: state; font-size: var(--fs-xs); font-weight: var(--fw-semibold); margin-top: var(--space-1); }
.module-state.is-shown { color: var(--success-text); }
.module-state.is-hidden { color: var(--text-muted); }
.module-option.is-off { background: var(--surface-2); }
.module-option.is-off .module-icon { color: var(--text-muted); }
.actions { display: flex; justify-content: flex-end; gap: var(--space-2); margin-top: var(--space-3); }
</style>
