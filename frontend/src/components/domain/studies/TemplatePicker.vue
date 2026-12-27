<template>
  <button v-if="mayAdd" type="button" class="btn-secondary" data-testid="template-open" data-tour="template-open" @click="openPicker">
    <AppIcon name="layers" /> {{ $t('templates.open') }}
  </button>
  <BaseModal :is-open="open" :title="$t(`templates.places.${place}.title`)" :confirm-discard="false" custom-class="template-picker"
             @close="open = false">
    <p class="hint m-0">{{ $t(`templates.places.${place}.intro`) }}</p>
    <p v-if="state.loading.value" class="loading-state">{{ $t('common.loading') }}</p>
    <p v-else-if="state.loadFailed.value" class="note note-danger" role="alert">{{ $t('errors.load_failed') }}</p>

    <template v-else>
      <div v-if="shownPacks.length" class="template-grid" data-testid="template-grid">
        <label
          v-for="pack in shownPacks" :key="pack.id" class="template-card"
          :class="{ 'is-added': pack.added, 'is-chosen': chosen.includes(pack.id), 'is-locked': !pack.allowed }" :data-pack="pack.id"
        >
          <span class="template-top">
            <input v-model="chosen" type="checkbox" :value="pack.id" :disabled="pack.added || !pack.allowed || state.busy.value" />
            <span class="template-icon" aria-hidden="true"><AppIcon :name="PACK_ICONS[pack.kind] || 'layers'" /></span>
            <span class="template-title">{{ $t(`templates.packs.${pack.id}.title`) }}</span>
            <span v-if="pack.added" class="badge badge-success">{{ $t('templates.added') }}</span>
            <span v-else-if="!pack.allowed" class="badge badge-neutral">{{ $t('templates.no_right') }}</span>
          </span>
          <span class="template-text">{{ $t(`templates.packs.${pack.id}.text`) }}</span>
          <span class="template-meta">{{ $t(`templates.kinds.${pack.kind}`, { n: pack.count }) }}</span>
        </label>
      </div>

      <div v-if="TEMPLATE_PLACES[place].experiments" class="template-grid" data-testid="experiment-grid">
        <div v-for="experiment in state.experiments.value" :key="experiment.id" class="template-card"
             :class="{ 'is-added': experiment.added, 'is-locked': !experiment.allowed }" :data-experiment="experiment.id">
          <span class="template-top">
            <span class="template-icon" aria-hidden="true"><AppIcon :name="EXPERIMENT_ICONS[experiment.id] || 'flask'" /></span>
            <span class="template-title">{{ $t(`templates.experiments.${experiment.id}.title`) }}</span>
            <span v-if="experiment.added" class="badge badge-success">{{ $t('templates.added') }}</span>
            <span v-else-if="!experiment.allowed" class="badge badge-neutral">{{ $t('templates.no_right') }}</span>
          </span>
          <span class="template-text">{{ $t(`templates.experiments.${experiment.id}.text`) }}</span>
          <span class="template-meta">{{ $t('templates.experiment_meta', { pages: experiment.pages, task: experiment.taskTitles }) }}</span>
          <button v-if="!experiment.added" type="button" class="btn-secondary btn-sm experiment-add"
                  :disabled="!experiment.allowed || state.busy.value"
                  :data-testid="`experiment-add-${experiment.id}`" @click="addExperiment(experiment)">
            {{ $t('templates.experiment_add') }}
          </button>
        </div>
      </div>
      <p v-if="TEMPLATE_PLACES[place].experiments" class="hint after-grid">{{ $t('templates.experiments_after') }}</p>

      <template v-if="TEMPLATE_PLACES[place].tasks">
        <h3 class="section-title">{{ $t('templates.tasks_title') }}</h3>
        <p class="hint m-0">{{ $t('templates.tasks_intro') }}</p>
        <ul class="task-list" data-testid="task-grid">
          <li v-for="task in state.tasks.value" :key="task.key" class="task-row" :class="{ 'is-added': task.added }" :data-task="task.key">
            <span class="template-icon" aria-hidden="true"><AppIcon :name="task.icon" /></span>
            <span class="task-text">
              <strong>{{ task.title }}</strong>
              <small>{{ $t(`templates.tasks.${task.key}.text`) }}</small>
              <small class="template-meta">
                {{ $t(`templates.task_kinds.${task.kind}`) }} · {{ $t('templates.task_markers',
                  { codes: task.codes }) }}<template v-if="task.media"> · {{ $t('templates.task_media') }}</template>
              </small>
            </span>
            <span v-if="task.added" class="badge badge-success">{{ $t('templates.added') }}</span>
            <button v-else type="button" class="btn-secondary btn-sm" :disabled="state.busy.value || !state.canAddTasks.value"
                    :data-testid="`task-add-${task.key}`" @click="addTask(task)">
              {{ $t('templates.task_add') }}
            </button>
          </li>
        </ul>
        <p class="hint m-0"><IconText :text="$t(state.canAddTasks.value ? 'templates.tasks_after' : 'templates.tasks_no_right')" /></p>
      </template>
    </template>

    <template #actions>
      <button type="button" class="btn-secondary" @click="open = false">{{ $t('actions.close') }}</button>
      <button v-if="shownPacks.length" type="button" class="btn-primary" :disabled="state.busy.value || !chosen.length"
              data-testid="templates-add" @click="addPacks">
        {{ state.busy.value ? $t('templates.adding') : $t('templates.add', { n: chosen.length }) }}
      </button>
    </template>
  </BaseModal>
</template>

<script setup>
import IconText from '@/components/ui/IconText.vue'
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import AppIcon from '@/components/ui/AppIcon.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import { useAuth } from '@/composables/useAuth'
import { useTemplates } from '@/composables/useTemplates'
import { EXPERIMENT_ICONS, PACK_ICONS, TEMPLATE_PLACES, packsFor } from '@/utils/studies/templates'

const props = defineProps({
  place: { type: String, required: true, validator: value => value in TEMPLATE_PLACES }
})
const emit = defineEmits(['added'])

const auth = useAuth()
const route = useRoute()
const state = useTemplates()
const open = ref(false)
const chosen = ref([])
const shownPacks = computed(() => packsFor(state.packs.value, props.place))
const mayAdd = computed(() => auth.can(TEMPLATE_PLACES[props.place].area, 'edit'))

const openPicker = () => {
  chosen.value = []
  open.value = true
  state.loadPacks()
  if (TEMPLATE_PLACES[props.place].tasks) state.loadTasks()
  if (TEMPLATE_PLACES[props.place].experiments) state.loadExperiments()
}
onMounted(() => { if (route.query.templates && mayAdd.value) openPicker() })
const addPacks = async () => {
  const made = await state.addPacks(chosen.value)
  chosen.value = []
  if (made) {
    emit('added')
    if (!TEMPLATE_PLACES[props.place].tasks) open.value = false
  }
}
const addExperiment = async (experiment) => {
  if (await state.addExperiment(experiment)) emit('added')
}
const addTask = async (task) => {
  if (await state.addTask(task)) emit('added')
}
</script>

<style scoped>
.template-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: var(--space-3); margin-top: var(--space-3); }
.template-card {
  display: flex; flex-direction: column; gap: var(--space-2); padding: var(--space-3) var(--space-4); cursor: pointer;
  border: 1px solid var(--border); border-radius: var(--radius-lg); background: var(--surface);
  transition: border-color var(--transition), box-shadow var(--transition);
}
.template-card:hover { border-color: var(--accent-border); }
.template-card.is-chosen { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-subtle); }
.template-card.is-added, .template-card.is-locked { cursor: default; background: var(--surface-2); }
.template-top { display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap; }
.template-icon { display: inline-flex; color: var(--accent-text); }
.template-title { font-weight: var(--fw-semibold); flex: 1; min-width: 0; }
.template-text { color: var(--text-2); font-size: var(--fs-sm); line-height: 1.45; }
.template-meta { color: var(--text-muted); font-size: var(--fs-xs); }
.after-grid { margin: var(--space-3) 0 0; }
.section-title { font-size: var(--fs-md); margin: var(--space-5) 0 var(--space-1); }
.experiment-add { align-self: flex-start; }
.task-list { list-style: none; margin: var(--space-3) 0; padding: 0; display: flex; flex-direction: column; gap: var(--space-2); }
.task-row { display: flex; align-items: flex-start; gap: var(--space-3); padding: var(--space-2) var(--space-3); border: 1px solid var(--border);
  border-radius: var(--radius); }
.task-row.is-added { background: var(--surface-2); }
.task-row .template-icon { margin-top: 2px; }
.task-text { flex: 1; display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.task-text small { color: var(--text-2); font-size: var(--fs-sm); line-height: 1.4; }
.task-text small.template-meta { color: var(--text-muted); font-size: var(--fs-xs); }
</style>
<style>
.template-picker { width: min(860px, calc(100vw - 32px)); max-width: none; }
</style>
