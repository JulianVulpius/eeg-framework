<template>
  <div class="test-centre-page">
    <div class="page-header">
      <h1>{{ $t('test_centre.title') }}</h1>
      <button v-if="mayTest" type="button" class="btn-secondary" :disabled="loading" data-testid="tests-refresh" @click="load">
        <AppIcon name="refresh" /> {{ $t('test_centre.refresh') }}
      </button>
    </div>
    <p class="page-lead">{{ $t('test_centre.intro') }}</p>

    <section v-if="mayTest" class="card" data-testid="system-check" data-tour="tests-check">
      <div class="check-head">
        <h2>{{ $t('test_centre.check.title') }}</h2>
        <button type="button" class="btn-secondary btn-sm" :disabled="checking" data-testid="system-check-run" @click="runCheck">
          <AppIcon name="refresh" /> {{ checking ? $t('test_centre.check.running') : $t('test_centre.check.run') }}
        </button>
      </div>
      <p class="hint-text">{{ $t('test_centre.check.intro') }}</p>
      <p v-if="check" class="check-verdict" :class="`verdict-${check.result}`" role="status" data-testid="system-check-result">
        <AppIcon v-bind="STATE_ICONS[check.result]" />
        {{ $t(`test_centre.check.result.${check.result}`) }}
      </p>
      <ul v-if="check" class="check-list">
        <li v-for="item in check.checks" :key="item.key" :data-check="item.key" :data-state="item.state">
          <AppIcon v-bind="STATE_ICONS[item.state] || STATE_ICONS.note" :size="18" :label="$t(`test_centre.check.states.${item.state}`)" />
          <span>
            <strong>{{ $t(`test_centre.check.items.${item.key}.title`) }}</strong>
            <small class="check-text"><IconText :text="checkText(item)" /></small>
          </span>
        </li>
      </ul>
    </section>

    <p v-if="loading && !state" class="loading-state">{{ $t('common.loading') }}</p>
    <div v-else-if="state && !state.available" class="card info-card" role="note" data-testid="tests-unavailable">
      <h2>{{ $t('test_centre.unavailable_title') }}</h2>
      <p class="m-0">{{ $t(`test_centre.unavailable.${state.reason || 'missing'}`) }}</p>
    </div>
    <template v-else-if="state">
      <section class="card" data-tour="tests-start">
        <h2>{{ $t('test_centre.start_title') }}</h2>
        <p>{{ $t('test_centre.start_text') }}</p>
        <ul class="suite-list">
          <li v-for="key in ['quick', 'all', 'self-test']" :key="key">
            <strong>{{ $t(`test_centre.suites.${key}`) }}</strong>: {{ $t(`test_centre.suite_help.${key}`) }}
          </li>
        </ul>
        <button v-if="mayOpen" type="button" class="btn-primary" :disabled="opening || !state.local" data-testid="tests-open" @click="open">
          <AppIcon name="flask" /> {{ state.page ? $t('test_centre.show_page') : $t('test_centre.open_page') }}
        </button>
        <p v-if="!state.local" class="hint-text warning-text" data-testid="tests-remote">{{ $t('test_centre.remote') }}</p>
        <p v-else-if="pageUrl && ownWindow" class="hint-text" role="status" data-testid="tests-opened">
          {{ $t('test_centre.opened_window') }}
        </p>
        <p v-else-if="pageUrl" class="hint-text" role="status" data-testid="tests-opened">
          {{ $t('test_centre.opened') }} <a :href="pageUrl" target="_blank" rel="noopener">{{ pageUrl }}</a>
        </p>
        <p class="hint-text m-0">{{ $t('test_centre.closed_app') }}</p>
      </section>

      <section class="card" data-tour="tests-runs">
        <h2>{{ $t('test_centre.runs_title') }}</h2>
        <p v-if="!state.runs.length" class="hint-text m-0" data-testid="tests-no-runs">{{ $t('test_centre.no_runs') }}</p>
        <div v-else class="table-wrap">
          <table class="report-table" data-testid="tests-runs">
            <thead>
              <tr>
                <th scope="col">{{ $t('test_centre.when') }}</th>
                <th scope="col">{{ $t('test_centre.what') }}</th>
                <th scope="col">{{ $t('test_centre.result') }}</th>
                <th scope="col">{{ $t('test_centre.details') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="run in state.runs" :key="run.name" :data-state="run.state">
                <td>{{ formatWhen(run.started) }}</td>
                <td>{{ suiteName(run.suite) }}</td>
                <td><span class="state-badge" :class="`state-${run.state}`">{{ $t(`test_centre.states.${run.state}`) }}</span></td>
                <td>
                  <span v-if="run.probes">{{ $t('test_centre.probes', run.probes) }}</span>
                  <details v-else-if="run.steps.length">
                    <summary>{{ $t('test_centre.steps', { ok: run.steps.filter(s => s.state === 'ok').length, n: run.steps.length }) }}</summary>
                    <ul class="step-list">
                      <li v-for="step in run.steps" :key="step.title">
                        <AppIcon v-bind="STATE_ICONS[step.state] || STATE_ICONS.skipped" :size="14" />
                        {{ stepName(step.title) }} ({{ step.seconds }} s)
                      </li>
                    </ul>
                  </details>
                  <span v-else class="hint-text">-</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="hint-text m-0">{{ $t('test_centre.runs_note') }}</p>
      </section>
    </template>

    <template v-if="auth.can('settings', 'view')">
      <InstallationCard />
      <SupportCard />
    </template>
  </div>
</template>

<script setup>
import IconText from '@/components/ui/IconText.vue'
import { computed, onMounted, ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import InstallationCard from '@/components/domain/admin/InstallationCard.vue'
import SupportCard from '@/components/domain/admin/SupportCard.vue'
import { useI18n } from 'vue-i18n'
import api, { reportApiError } from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { useFormatters } from '@/composables/useFormatters'
import { shownNumber } from '@/utils/numberText'

const { t, te, locale } = useI18n()
const auth = useAuth()
const mayTest = computed(() => auth.can('test_centre', 'view'))
const mayOpen = computed(() => auth.can('test_centre', 'edit'))
const state = ref(null)
const loading = ref(true)
const opening = ref(false)
const ownWindow = ref(false)
const pageUrl = ref('')
const check = ref(null)
const checking = ref(false)
const STATE_ICONS = {
  ok: { name: 'check', tone: 'ok' }, warn: { name: 'alert', tone: 'warn' },
  error: { name: 'x', tone: 'error' }, failed: { name: 'x', tone: 'error' },
  note: { name: 'info', tone: 'muted' }, skipped: { name: 'minus', tone: 'muted' }
}
const runCheck = async () => {
  if (checking.value) return
  checking.value = true
  try {
    check.value = (await api.get('admin/test-centre/check/', { timeout: 0 })).data
  } catch (error) {
    reportApiError(error)
  } finally {
    checking.value = false
  }
}
const checkText = (item) => {
  const { gb, size_mb: mb } = item.params
  const params = { ...item.params, gb: shownNumber(gb, locale.value), size_mb: shownNumber(mb, locale.value) }
  if (item.key === 'program') params.kind = t(params.installed ? 'test_centre.check.installed' : 'test_centre.check.development')
  const key = `test_centre.check.items.${item.key}.${item.state}`
  return te(key) ? t(key, params) : ''
}

const load = async () => {
  loading.value = true
  try {
    state.value = (await api.get('admin/test-centre/')).data
  } catch (error) {
    reportApiError(error)
  } finally {
    loading.value = false
  }
}

const OPEN_TIMEOUT_MS = 30000

const open = async () => {
  if (opening.value) return
  opening.value = true
  const tab = state.value?.own_window ? null : window.open('', '_blank')
  try {
    const answer = (await api.post('admin/test-centre/open/', {}, { hideToast: true, timeout: OPEN_TIMEOUT_MS })).data
    pageUrl.value = answer.url
    ownWindow.value = !!answer.window
    if (tab) tab.location = answer.url
    await load()
  } catch (error) {
    if (tab) tab.close()
    reportApiError(error)
  } finally {
    opening.value = false
  }
}

const suiteName = (key) => (te(`test_centre.suites.${key}`) ? t(`test_centre.suites.${key}`) : key)
const stepName = (title) => {
  const key = `test_centre.step_names.${title.toLowerCase().replace(/[^a-z0-9]+/g, '_')}`
  return te(key) ? t(key) : title
}
const { formatDate: formatWhen } = useFormatters()

onMounted(() => {
  if (!mayTest.value) {
    loading.value = false
    return
  }
  load()
  runCheck()
})
</script>

<style scoped>
.card + .card, .card + .info-card, .card + .loading-state { margin-top: var(--space-4); }
.check-head { display: flex; justify-content: space-between; align-items: center; gap: var(--space-3); flex-wrap: wrap; }
.check-verdict { display: flex; align-items: center; gap: var(--space-2); font-weight: var(--fw-semibold); margin: 0 0 var(--space-2); }
.check-list { list-style: none; margin: 0; padding: 0; display: grid; gap: var(--space-2); }
.check-list li { display: flex; gap: var(--space-2); align-items: flex-start; padding: var(--space-2) var(--space-3); border: 1px solid var(--border);
  border-radius: var(--radius); background: var(--surface); }
.check-list li .app-icon { margin-top: 2px; }
.check-list li > span { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.check-text { color: var(--text-2); font-size: var(--fs-sm); overflow-wrap: anywhere; }
.card h2 { margin: 0 0 var(--space-2); font-size: var(--fs-lg); }
.suite-list { margin: 0 0 var(--space-3); padding-left: var(--space-5); display: grid; gap: var(--space-1); }
.state-badge { display: inline-block; padding: 0.1rem 0.6rem; border-radius: var(--radius-full); font-size: var(--fs-sm);
  font-weight: var(--fw-medium);
  background: var(--surface-3); color: var(--text-2); }
.state-badge.state-ok { background: var(--success-subtle, var(--surface-3)); color: var(--success-text); }
.state-badge.state-failed { background: var(--danger-subtle, var(--surface-3)); color: var(--danger-text); }
.state-badge.state-skipped { color: var(--warning-text); }
.step-list { list-style: none; margin: var(--space-2) 0 0; padding: 0; display: grid; gap: var(--space-1); font-size: var(--fs-sm); }
.step-list .state-ok { color: var(--success-text); }
.step-list .state-failed { color: var(--danger-text); }
.warning-text { color: var(--warning-text); }
details summary { cursor: pointer; }
</style>
