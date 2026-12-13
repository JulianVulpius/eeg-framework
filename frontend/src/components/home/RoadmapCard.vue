<template>
  <section class="card roadmap" aria-labelledby="roadmap-title" data-testid="roadmap">
    <header class="roadmap-head">
      <div class="roadmap-heading">
        <h2 id="roadmap-title">{{ $t('roadmap.title') }}</h2>
        <p v-if="open" class="roadmap-intro">{{ $t('roadmap.intro') }}</p>
      </div>
      <div class="roadmap-tools">
        <label v-if="open && studies.length > 1" class="roadmap-study">
          <span>{{ $t('roadmap.study') }}</span>
          <select v-model="eventId" class="form-control" data-testid="roadmap-study">
            <option v-for="study in studies" :key="study.id" :value="study.id">
              {{ study.name }}{{ study.is_practice ? ` (${$t('tour.practice_badge')})` : '' }}
            </option>
          </select>
        </label>
        <button
          type="button" class="btn-secondary btn-sm" :aria-expanded="open ? 'true' : 'false'" aria-controls="roadmap-body"
          data-testid="roadmap-toggle" @click="toggle"
        >
          {{ $t(open ? 'roadmap.hide' : 'roadmap.show') }}
        </button>
      </div>
    </header>

    <div v-show="open" id="roadmap-body">
      <p v-if="loading" class="roadmap-note" role="status">{{ $t('roadmap.loading') }}</p>
      <div v-else-if="failed" class="note note-warning roadmap-note" role="alert">
        {{ $t('roadmap.failed') }}
        <button type="button" class="btn-link" @click="load">{{ $t('views.runner.retry') }}</button>
      </div>
      <div v-else-if="!studies.length" class="roadmap-empty" data-testid="roadmap-empty">
        <h3>{{ $t('roadmap.no_study.title') }}</h3>
        <p>{{ $t('roadmap.no_study.text') }}</p>
        <p class="step-links">
          <router-link to="/events" class="btn-primary btn-sm no-underline" data-testid="roadmap-create">{{ $t('roadmap.no_study.create') }}</router-link>
          <router-link v-if="auth.can('studies', 'edit')" to="/events/page-groups" class="btn-secondary btn-sm no-underline" data-testid="roadmap-experiments">{{ $t('roadmap.no_study.experiments') }}</router-link>
          <router-link :to="{ path: '/help', hash: `#${START_HELP}` }" class="btn-link" data-testid="roadmap-start-help">{{ $t('roadmap.help') }}</router-link>
        </p>
      </div>
      <template v-else>
        <p v-if="studies.length === 1 && data" class="roadmap-note">
          {{ $t('roadmap.study') }}: <strong>{{ data.event.name }}</strong>
          <span v-if="data.event.is_practice" class="badge badge-neutral">{{ $t('tour.practice_badge') }}</span>
        </p>
        <ol class="roadmap-steps">
          <li
            v-for="(step, index) in steps" :key="step.key" :class="['roadmap-step', `is-${step.state}`]"
            :data-step="step.key" :data-state="step.state" :aria-current="step.state === 'next' ? 'step' : undefined"
          >
            <span class="step-mark" aria-hidden="true"><AppIcon v-if="step.state === 'done'" name="check" :size="14" /><template v-else>{{ index + 1 }}</template></span>
            <div class="step-body">
              <h3>
                {{ $t(step.titleKey) }}
                <span :class="['badge', badgeOf(step.state)]">{{ $t(`roadmap.state.${step.state}`) }}</span>
              </h3>
              <p class="step-text">{{ $t(step.textKey) }}</p>
              <p class="step-detail">
                <span v-for="line in step.details" :key="line.key">{{ $t(line.key, line.params) }}</span>
              </p>
              <p class="step-links">
                <router-link
                  v-for="(link, position) in step.links" :key="link.to" :to="link.to"
                  :class="step.state === 'next' && position === 0 ? 'btn-primary btn-sm no-underline' : 'btn-link'"
                >{{ $t(link.labelKey) }}</router-link>
                <router-link :to="{ path: '/help', hash: `#${step.help}` }" class="btn-link step-help">{{ $t('roadmap.help') }}</router-link>
              </p>
            </div>
          </li>
        </ol>
      </template>
    </div>
  </section>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import { computed, onMounted, ref, watch } from 'vue'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { BADGE, START_HELP, chooseStudy, roadmapSteps } from '@/utils/roadmap'

const QUIET = { hideToast: true, silentErrors: true }
const KEY_OPEN = 'eeg-roadmap-open'
const KEY_STUDY = 'eeg-roadmap-study'
const recall = (key) => { try { return localStorage.getItem(key) } catch { return null } }
const remember = (key, value) => { try { localStorage.setItem(key, String(value)) } catch {} }

const auth = useAuth()
const open = ref(recall(KEY_OPEN) !== '0')
const studies = ref([])
const eventId = ref(null)
const data = ref(null)
const loading = ref(true)
const failed = ref(false)

const skippedSteps = computed(() => (auth.isHidden('/sessions/lsl') && auth.isHidden('/sessions/heartrate') ? ['devices'] : []))
const steps = computed(() => (data.value ? roadmapSteps(data.value, { canOpen: auth.offers, skip: skippedSteps.value }) : []))
const badgeOf = (state) => BADGE[state] || 'badge-neutral'

const toggle = () => {
  open.value = !open.value
  remember(KEY_OPEN, open.value ? '1' : '0')
}

const loadRoadmap = async () => {
  if (!eventId.value) return
  try {
    data.value = (await api.get(`events/${eventId.value}/roadmap/`, QUIET)).data
    failed.value = false
  } catch {
    data.value = null
    failed.value = true
  }
}

const load = async () => {
  loading.value = true
  failed.value = false
  try {
    const answer = (await api.get('events/', QUIET)).data
    studies.value = Array.isArray(answer) ? answer : (answer?.results || [])
    eventId.value = chooseStudy(studies.value, recall(KEY_STUDY))
    await loadRoadmap()
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}

watch(eventId, (id, before) => {
  if (before === null || id === null) return
  remember(KEY_STUDY, id)
  loadRoadmap()
})
onMounted(load)
</script>

<style scoped>
.roadmap { margin-bottom: var(--space-6); padding: var(--space-5); }
.roadmap-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: var(--space-3); }
.roadmap-heading h2 { margin: 0; font-size: var(--fs-lg); }
.roadmap-intro { margin: var(--space-1) 0 0; color: var(--text-muted); font-size: var(--fs-sm); max-width: 70ch; }
.roadmap-tools { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2); }
.roadmap-study { display: flex; align-items: center; gap: var(--space-2); font-size: var(--fs-sm); color: var(--text-muted); }
.roadmap-study select { min-width: 200px; max-width: 320px; }
.roadmap-note { margin: var(--space-3) 0 0; font-size: var(--fs-sm); }
.roadmap-empty { margin-top: var(--space-3); }
.roadmap-empty h3 { margin: 0 0 var(--space-1); font-size: var(--fs-md); }
.roadmap-empty > p:not(.step-links) { margin: 0 0 var(--space-3); color: var(--text-muted); max-width: 70ch; }

.roadmap-steps { list-style: none; margin: var(--space-4) 0 0; padding: 0; display: grid; gap: var(--space-2); }
.roadmap-step {
  display: grid; grid-template-columns: 34px minmax(0, 1fr); gap: var(--space-3);
  padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius-lg); background: var(--surface);
}
.roadmap-step.is-next { border-color: var(--accent); background: var(--accent-subtle); }
.step-mark {
  display: inline-flex; align-items: center; justify-content: center; width: 30px; height: 30px; border-radius: var(--radius-full);
  border: 2px solid var(--border-strong); color: var(--text-muted); font-weight: var(--fw-semibold); font-size: var(--fs-sm);
}
.is-done .step-mark { background: var(--success); border-color: var(--success); color: var(--on-accent); }
.is-next .step-mark { background: var(--accent); border-color: var(--accent); color: var(--on-accent); }
.step-body h3 { margin: 0; font-size: var(--fs-md); display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2); }
.step-text { margin: var(--space-1) 0 0; color: var(--text-2); font-size: var(--fs-sm); line-height: 1.5; max-width: 80ch; }
.step-detail { margin: var(--space-1) 0 0; font-size: var(--fs-sm); font-weight: var(--fw-medium); display: flex; flex-wrap: wrap; gap: 2px var(--space-4); }
.step-links { margin: var(--space-2) 0 0; display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2) var(--space-4); font-size: var(--fs-sm); }
.is-done:not(.is-next) .step-text, .is-open .step-text, .is-optional .step-text { color: var(--text-muted); }
.step-help { margin-left: auto; }
.no-underline { text-decoration: none; }
@media (max-width: 600px) {
  .roadmap-step { grid-template-columns: 1fr; }
  .step-help { margin-left: 0; }
}
</style>
