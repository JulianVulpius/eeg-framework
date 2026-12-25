<template>
  <div class="tour-page" data-testid="tour-list">
    <section v-for="section in sections" :key="section.id" class="card tour-box" :data-way="section.id">
      <header class="tour-box-head">
        <div>
          <h2 class="tour-box-title">{{ $t(`tour.ways.${section.id}.title`) }}</h2>
          <p class="hint-text m-0">{{ $t(section.words.text) }}</p>
          <p class="hint-text m-0 tour-time">{{ $t(`tour.ways.${section.id}.time`, section.words) }}</p>
        </div>
        <span class="badge badge-neutral" :data-testid="`tour-progress-${section.id}`">{{ $t('tour.progress', section.progress) }}</span>
      </header>
      <ol class="tour-list">
        <li v-for="(item, index) in section.tours" :key="item.id">
          <button type="button" class="tour-item" :class="{ 'is-next': item.id === nextId }" :data-tour-id="item.id" :disabled="tour.state.busy"
                  @click="tour.start(item.id)">
            <span class="tour-no" aria-hidden="true">{{ index + 1 }}</span>
            <span class="tour-item-text">
              <span class="tour-item-title">
                {{ $t(`tour.${item.id}.title`) }}
                <span v-if="item.practice" class="badge badge-neutral" :title="$t('tour.practice_badge_title')">{{ $t('tour.practice_badge') }}</span>
              </span>
              <small>{{ $t(`tour.${item.id}.desc`) }}</small>
            </span>
            <span v-if="tour.done.value.includes(item.id)" class="tour-done" :title="$t('tour.done')">
              <AppIcon name="check" tone="ok" :label="$t('tour.done')" />
            </span>
            <span v-else-if="item.id === nextId" class="badge badge-accent">{{ $t('tour.next_up') }}</span>
          </button>
        </li>
      </ol>
    </section>

    <p class="hint-text tour-page-hint" data-testid="page-tour-hint"><AppIcon name="compass" /> {{ $t('tour.page_hint') }}</p>

    <section class="card tour-box" aria-labelledby="practice-title">
      <h2 id="practice-title" class="tour-box-title">{{ $t('tour.practice_title') }}</h2>
      <p v-if="!tour.practiceLoaded.value" class="hint-text" role="status">{{ $t('tour.practice_loading') }}</p>
      <template v-else-if="tour.practice.value">
        <p class="m-0"><strong>{{ tour.practice.value.event.name }}</strong></p>
        <p class="hint-text">{{ $t('tour.practice_exists', { subjects: subjectNames }) }}</p>
      </template>
      <p v-else class="hint-text">{{ $t('tour.practice_none') }}</p>
      <div class="tour-actions">
        <template v-if="tour.practiceLoaded.value">
          <button v-if="tour.practice.value" type="button" class="btn-secondary btn-sm" :disabled="tour.state.busy" @click="removePractice">
            {{ $t('tour.practice_delete') }}
          </button>
          <button v-else type="button" class="btn-secondary btn-sm" :disabled="tour.state.busy" @click="makePractice">
            {{ $t('tour.practice_create') }}
          </button>
        </template>
        <button type="button" class="btn-secondary btn-sm" data-testid="learning-cleanup" :disabled="tour.state.busy" @click="cleanupLearning">
          {{ $t('tour.learning_cleanup') }}
        </button>
        <button type="button" class="btn-link" data-testid="tour-reset" @click="tour.resetProgress()">{{ $t('tour.reset') }}</button>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useToast } from '@/composables/useToast'
import { useTour } from '@/composables/useTour'
import api from '@/services/api'
import { ADMIN_PATH, LEARNING_PATH, wayWords } from '@/utils/tours'

const tour = useTour()
const { t } = useI18n()
const { requireConfirmation } = useGlobalModal()
const { showToast } = useToast()

const inOrder = (way) => way.map(id => tour.tours.value.find(item => item.id === id)).filter(Boolean)
const sections = computed(() => [
  { id: 'path', progress: tour.progress.value, tours: inOrder(LEARNING_PATH) },
  { id: 'admin', progress: tour.adminProgress.value, tours: inOrder(ADMIN_PATH) }
].filter(section => section.tours.length).map(section => ({ ...section, words: wayWords(section.id, section.tours.length) })))
const nextId = computed(() => tour.suggested.value?.id || '')
const subjectNames = computed(() => (tour.practice.value?.subjects || []).map(subject => subject.identifier).join(', '))

const makePractice = async () => {
  try {
    const practice = await tour.createPractice()
    showToast(t('tour.practice_created', { name: practice.event.name }))
  } catch {}
}

const removePractice = () => {
  requireConfirmation(async () => {
    try {
      const kept = await tour.deletePractice()
      showToast(kept.length ? t('tour.practice_deleted_kept', { n: kept.length }, kept.length) : t('tour.practice_deleted'))
    } catch {}
  }, { title: t('tour.practice_delete'), message: t('tour.practice_delete_confirm') })
}

const cleanupLearning = async () => {
  let preview
  try {
    preview = (await api.get('tutorial/learning/', { hideToast: true })).data
  } catch { showToast(t('errors.load_failed'), 'error'); return }
  if (!preview.total) { showToast(t('tour.learning_nothing'), 'info'); return }
  requireConfirmation(async () => {
    try {
      const res = await api.delete('tutorial/learning/', { hideToast: true })
      const kept = res.data.kept || []
      showToast(
        kept.length
          ? t('tour.learning_cleaned_kept', { n: res.data.deleted, kept: kept.length })
          : t('tour.learning_cleaned', { n: res.data.deleted }, res.data.deleted),
        'deleted'
      )
    } catch { showToast(t('errors.save_failed'), 'error') }
  }, {
    title: t('tour.learning_cleanup'),
    message: t('tour.learning_confirm', {
      list: Object.entries(preview.counts).filter(([, n]) => n).map(([kind, n]) => t(`tour.learning_kinds.${kind}`, { n })).join(', ')
    })
  })
}

onMounted(() => tour.loadState())
</script>

<style scoped>
.tour-page { display: flex; flex-direction: column; gap: var(--space-4); max-width: 980px; }
.tour-box { padding: var(--space-4); }
.tour-box-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: var(--space-3);
  margin-bottom: var(--space-3); }
.tour-box-head > div { flex: 1 1 20rem; }
.tour-box-title { font-size: var(--fs-lg); margin: 0 0 var(--space-1); }
.tour-time::first-letter { text-transform: uppercase; }
.tour-list { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 20rem), 1fr));
  gap: var(--space-2); }
.tour-item {
  width: 100%; height: 100%; display: flex; align-items: flex-start; gap: var(--space-3); text-align: left; padding: var(--space-2) var(--space-3);
  border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); color: var(--text); cursor: pointer; font: inherit;
}
.tour-item:hover, .tour-item:focus-visible { border-color: var(--accent); background: var(--surface-2); }
.tour-item.is-next { border-color: var(--accent-border); background: var(--accent-subtle); }
.tour-no {
  flex: 0 0 auto; width: 26px; height: 26px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center;
  background: var(--surface-3); color: var(--text-2); font-size: var(--fs-sm); font-weight: var(--fw-semibold);
}
.tour-item.is-next .tour-no { background: var(--accent); color: var(--on-accent); }
.tour-item-text { flex: 1; display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.tour-item-title { font-weight: var(--fw-semibold); display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.tour-item-text small { color: var(--text-muted); font-size: var(--fs-sm); line-height: 1.4; }
.tour-done { color: var(--success-text); }
.tour-page-hint { display: flex; align-items: center; gap: var(--space-2); margin: 0; }
.tour-actions { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2) var(--space-3); margin-top: var(--space-2); }
.m-0 { margin: 0; }
</style>
