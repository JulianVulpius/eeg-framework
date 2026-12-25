<template>
  <section class="card roadmap" aria-labelledby="roadmap-title" data-testid="roadmap">
    <header class="roadmap-head">
      <div class="roadmap-heading">
        <h2 id="roadmap-title">{{ $t(within ? 'roadmap.title_study' : 'roadmap.title') }}</h2>
        <p v-if="open && !within" class="roadmap-intro">{{ $t('roadmap.intro') }}</p>
      </div>
      <div v-if="!within" class="roadmap-tools">
        <button
          type="button" class="btn-secondary btn-sm" :aria-expanded="open ? 'true' : 'false'" aria-controls="roadmap-body"
          data-testid="roadmap-toggle" @click="toggle"
        >
          {{ $t(open ? 'roadmap.hide' : 'roadmap.show') }}
        </button>
      </div>
    </header>

    <div v-show="open || within" id="roadmap-body">
      <p v-if="loading" class="roadmap-note" role="status">{{ $t('roadmap.loading') }}</p>
      <div v-else-if="failed" class="note note-warning roadmap-note" role="alert">
        {{ $t('roadmap.failed') }}
        <button type="button" class="btn-link" @click="$emit('retry')">{{ $t('views.runner.retry') }}</button>
      </div>
      <div v-else-if="!studies.length" class="roadmap-empty" data-testid="roadmap-empty">
        <h3>{{ $t('roadmap.no_study.title') }}</h3>
        <p>{{ $t('roadmap.no_study.text') }}</p>
        <p class="step-links">
          <router-link to="/events" class="btn-primary btn-sm no-underline" data-testid="roadmap-create">
            {{ $t('roadmap.no_study.create') }}
          </router-link>
          <router-link v-if="auth.can('studies', 'edit')" to="/events/page-groups" class="btn-secondary btn-sm no-underline"
                       data-testid="roadmap-experiments">
            {{ $t('roadmap.no_study.experiments') }}
          </router-link>
          <router-link :to="{ path: '/help', hash: `#${START_HELP}` }" class="btn-link" data-testid="roadmap-start-help">
            {{ $t('roadmap.help') }}
          </router-link>
        </p>
      </div>
      <template v-else>
        <p v-if="roadmap && !within" class="roadmap-note" data-testid="roadmap-name">
          {{ $t('roadmap.study') }}: <strong>{{ roadmap.event.name }}</strong>
          <span v-if="roadmap.event.is_practice" class="badge badge-neutral">{{ $t('tour.practice_badge') }}</span>
        </p>
        <div v-if="nextStep" class="next-step" data-testid="roadmap-next">
          <h3>
            <span :class="['badge', badgeOf(nextStep.state)]">{{ $t(`roadmap.state.${nextStep.state}`) }}</span>
            {{ $t(nextStep.titleKey) }}
          </h3>
          <p class="step-text">{{ $t(nextStep.textKey) }}</p>
          <p class="step-detail"><span v-for="line in nextStep.details" :key="line.key">{{ $t(line.key, line.params) }}</span></p>
          <p class="step-links">
            <router-link
              v-for="(link, position) in nextStep.links" :key="link.to" :to="link.to"
              :class="position === 0 ? 'btn-primary btn-sm no-underline' : 'btn-link'"
            >{{ $t(link.labelKey) }}</router-link>
            <router-link :to="{ path: '/help', hash: `#${nextStep.help}` }" class="btn-link step-help">{{ $t('roadmap.help') }}</router-link>
          </p>
        </div>
        <ol class="roadmap-steps" :aria-label="$t('roadmap.all_steps')">
          <li
            v-for="(step, index) in steps" :key="step.key" :class="['roadmap-step', `is-${step.state}`]"
            :data-step="step.key" :data-state="step.state" :aria-current="step === nextStep ? 'step' : undefined"
          >
            <component :is="step === nextStep ? 'div' : 'details'">
              <component :is="step === nextStep ? 'div' : 'summary'" class="step-line">
                <span class="step-mark" aria-hidden="true"><AppIcon v-if="step.state === 'done'" name="check" :size="13" />
                <template v-else>{{ index + 1 }}</template></span>
                <strong>{{ $t(step.titleKey) }}</strong>
                <span v-if="step !== nextStep && step.details.length"
                      class="step-detail"><span v-for="line in step.details" :key="line.key">{{ $t(line.key, line.params) }}</span></span>
                <span :class="['badge', badgeOf(step.state)]">{{ $t(`roadmap.state.${step.state}`) }}</span>
              </component>
              <div v-if="step !== nextStep" class="step-more">
                <p class="step-text">{{ $t(step.textKey) }}</p>
                <p class="step-links">
                  <router-link v-for="link in step.links" :key="link.to" :to="link.to" class="btn-link">{{ $t(link.labelKey) }}</router-link>
                  <router-link :to="{ path: '/help', hash: `#${step.help}` }" class="btn-link step-help">{{ $t('roadmap.help') }}</router-link>
                </p>
              </div>
            </component>
          </li>
        </ol>
      </template>
    </div>
  </section>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import { computed, ref } from 'vue'
import { useAuth } from '@/composables/useAuth'
import { BADGE, START_HELP, roadmapSteps } from '@/utils/studies/roadmap'

const props = defineProps({
  studies: { type: Array, required: true },
  roadmap: { type: Object, default: null },
  loading: { type: Boolean, default: false },
  failed: { type: Boolean, default: false },
  within: { type: Boolean, default: false }
})
defineEmits(['retry'])

const KEY_OPEN = 'eeg-roadmap-open'
const recall = (key) => { try { return localStorage.getItem(key) } catch { return null } }
const remember = (key, value) => { try { localStorage.setItem(key, String(value)) } catch {} }

const auth = useAuth()
const open = ref(recall(KEY_OPEN) !== '0')

const skippedSteps = computed(() => (auth.isHidden('/sessions/devices') ? ['devices'] : []))
const steps = computed(() => (props.roadmap ? roadmapSteps(props.roadmap, { canOpen: auth.offers, skip: skippedSteps.value }) : []))
const firstIn = (state) => steps.value.find(step => step.state === state)
const nextStep = computed(() => firstIn('next') || firstIn('ready') || null)
const badgeOf = (state) => BADGE[state] || 'badge-neutral'

const toggle = () => {
  open.value = !open.value
  remember(KEY_OPEN, open.value ? '1' : '0')
}
</script>

<style scoped>
.roadmap { margin-bottom: var(--space-6); padding: var(--space-5); }
.roadmap-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: var(--space-3); }
.roadmap-heading h2 { margin: 0; font-size: var(--fs-lg); }
.roadmap-intro { margin: var(--space-1) 0 0; color: var(--text-muted); font-size: var(--fs-sm); max-width: 70ch; }
.roadmap-tools { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2); }
.roadmap-note { margin: var(--space-3) 0 0; font-size: var(--fs-sm); }
.roadmap-empty { margin-top: var(--space-3); }
.roadmap-empty h3 { margin: 0 0 var(--space-1); font-size: var(--fs-md); }
.roadmap-empty > p:not(.step-links) { margin: 0 0 var(--space-3); color: var(--text-muted); max-width: 70ch; }

.next-step { margin-top: var(--space-4); padding: var(--space-4); border: 1px solid var(--accent); border-radius: var(--radius-lg);
  background: var(--accent-subtle); }
.next-step h3 { margin: 0; font-size: var(--fs-lg); display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2); }
.next-step .step-links { margin-top: var(--space-3); }

.roadmap-steps { list-style: none; margin: var(--space-3) 0 0; padding: 0; }
.roadmap-step { border-bottom: 1px solid var(--border); }
.roadmap-step:last-child { border-bottom: 0; }
.step-line { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-1) var(--space-3); min-height: 40px; padding: 6px var(--space-2);
  border-radius: var(--radius); font-size: var(--fs-base); }
.step-line .badge { margin-left: auto; }
.step-line .step-detail { margin: 0; font-weight: normal; color: var(--text-muted); }
div.step-line { padding-left: calc(var(--space-2) + 1.3em + var(--space-3)); }
summary.step-line:hover { background: var(--surface-2); }
.step-more { padding: 0 var(--space-2) var(--space-3) calc(24px + var(--space-2) + var(--space-3)); }
.step-mark {
  display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px; flex-shrink: 0; border-radius: var(--radius-full);
  border: 2px solid var(--border-strong); color: var(--text-muted); font-weight: var(--fw-semibold); font-size: var(--fs-xs);
}
.is-done .step-mark { background: var(--success); border-color: var(--success); color: var(--on-accent); }
.is-next .step-mark, .is-ready .step-mark { background: var(--accent); border-color: var(--accent); color: var(--on-accent); }
.step-text { margin: var(--space-1) 0 0; color: var(--text-2); font-size: var(--fs-sm); line-height: 1.5; max-width: 80ch; }
.step-detail { margin: var(--space-1) 0 0; font-size: var(--fs-sm); font-weight: var(--fw-medium); display: flex; flex-wrap: wrap;
  gap: 2px var(--space-4); }
.step-links { margin: var(--space-2) 0 0; display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2) var(--space-4);
  font-size: var(--fs-sm); }
.step-help { margin-left: auto; }
.no-underline { text-decoration: none; }
@media (max-width: 600px) { .step-help { margin-left: 0; } }
</style>
