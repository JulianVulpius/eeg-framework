<template>
  <section class="card my-studies" aria-labelledby="my-studies-title" data-testid="my-studies">
    <header class="head">
      <h2 id="my-studies-title">{{ $t(own ? 'my_studies.title' : 'my_studies.title_all') }}</h2>
      <router-link to="/events" class="btn-link">{{ $t('my_studies.all') }}</router-link>
    </header>
    <ul class="rows">
      <li v-for="study in shown" :key="study.id">
        <button
          type="button" class="row" :class="{ 'is-chosen': study.id === modelValue }" :aria-pressed="study.id === modelValue ? 'true' : 'false'"
          :data-study="study.id" @click="$emit('update:modelValue', study.id)"
        >
          <span class="name">
            {{ study.name }}
            <span v-if="study.is_practice" class="badge badge-neutral">{{ $t('tour.practice_badge') }}</span>
            <span v-if="study.waiting" class="badge badge-info"
                  data-testid="study-waiting">{{ $t('enrolment.waiting_badge', { n: study.waiting }, study.waiting) }}</span>
          </span>
          <span class="progress-text">
            <template v-if="progress[study.id]">{{ progressText(progress[study.id]) }}</template>
          </span>
          <span class="next">
            <template v-if="progress[study.id]">{{ $t('roadmap.state.next') }}: {{ $t(`roadmap.${progress[study.id].next}.title`) }}</template>
          </span>
          <small class="when">{{ formatDate(study.last_activity) }}</small>
        </button>
      </li>
    </ul>
    <button v-if="studies.length > LIMIT" type="button" class="btn-link" data-testid="my-studies-more" @click="all = !all">
      {{ all ? $t('my_studies.less') : $t('my_studies.more', { n: studies.length - LIMIT }) }}
    </button>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useFormatters } from '@/composables/useFormatters'
import { STUDY_LIMIT as LIMIT, sessionProgress } from '@/utils/roadmap'

const props = defineProps({
  studies: { type: Array, required: true },
  own: { type: Boolean, default: true },
  progress: { type: Object, default: () => ({}) },
  modelValue: { type: Number, default: null }
})
defineEmits(['update:modelValue'])

const { t } = useI18n()
const { formatDate } = useFormatters()
const all = ref(false)
const shown = computed(() => (all.value ? props.studies : props.studies.slice(0, LIMIT)))
const progressText = (roadmap) => {
  const { complete, expected } = sessionProgress(roadmap)
  return expected ? t('my_studies.sessions', { complete, expected }) : t('my_studies.no_sessions')
}
</script>

<style scoped>
.my-studies { margin-bottom: var(--space-5); padding: var(--space-5); }
.head { display: flex; justify-content: space-between; align-items: baseline; gap: var(--space-3); flex-wrap: wrap; margin-bottom: var(--space-3); }
.head h2 { margin: 0; font-size: var(--fs-lg); }
.rows { list-style: none; margin: 0; padding: 0; display: grid; gap: var(--space-1); }
.row {
  width: 100%; display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1.3fr) minmax(0, 1.6fr) auto; gap: var(--space-3); align-items: center;
  padding: var(--space-2) var(--space-3); border: 1px solid transparent; border-radius: var(--radius); background: none; color: var(--text);
  font: inherit; text-align: left; cursor: pointer;
}
.row:hover { background: var(--surface-2); }
.row.is-chosen { background: var(--accent-subtle); border-color: var(--accent); }
.name { font-weight: var(--fw-semibold); overflow-wrap: anywhere; }
.progress-text, .next { font-size: var(--fs-sm); color: var(--text-2); }
.when { color: var(--text-muted); white-space: nowrap; }
@media (max-width: 800px) {
  .row { grid-template-columns: minmax(0, 1fr) auto; }
  .next { grid-column: 1; }
  .when { grid-row: 1; grid-column: 2; }
}
</style>
