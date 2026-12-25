<template>
  <li class="answer" :class="`is-${outcome}`">
    <component :is="compact ? 'details' : 'div'" :class="{ short: compact }">
      <summary v-if="compact">
        <AppIcon :name="SIGNS[outcome]" :tone="TONES[outcome]"
                 :size="14" /> <strong>{{ $t('take_home.answer_of', { id: row.identifier, n: row.appointment, study: row.study }) }}</strong>
        <span class="outcome">
          {{ row.summary.save ? $t(checked ? 'take_home.answer_would_save' : 'take_home.answer_saved', row.summary.save)
            : $t('take_home.answer_there') }}
        </span>
      </summary>
      <div class="answer-head">
        <span v-if="!compact" class="answer-sign" aria-hidden="true"><AppIcon :name="SIGNS[outcome]" :tone="TONES[outcome]" :size="14" /></span>
        <div class="answer-text">
          <template v-if="!compact">
            <strong v-if="row.identifier">{{ $t('take_home.answer_of', { id: row.identifier, n: row.appointment, study: row.study }) }}</strong>
            <strong v-else>{{ fileLabel }}</strong>
          </template>
          <small v-if="row.identifier">
            {{ fileLabel }}<template v-if="row.filled_at"> · {{ $t('take_home.filled_at', { date: formatDate(row.filled_at) }) }}</template>
          </small>
          <span v-if="row.status === 'error'" class="answer-problem">{{ problem }}</span>
          <span v-else-if="row.status === 'skipped'">{{ problem }}</span>
          <span v-else-if="!row.summary.save && !row.summary.kept && !compact">{{ $t('take_home.answer_nothing') }}</span>
          <span v-else-if="row.summary.save && !compact">
            {{ $t(checked ? 'take_home.answer_would_save' : 'take_home.answer_saved', row.summary.save) }}
          </span>
          <span v-if="row.status === 'ok' && row.summary.kept" class="answer-kept">{{ $t('take_home.answer_kept', row.summary.kept) }}</span>
        </div>
        <router-link
          v-if="!checked && row.status === 'ok'" class="btn-secondary btn-sm no-underline"
          :to="{ path: '/sessions/reports/single', query: { sessionId: row.session } }"
        >{{ $t('take_home.to_report') }}</router-link>
      </div>
      <details v-if="row.forms && row.forms.length" class="answer-details">
        <summary>{{ $t('take_home.show_answers') }}</summary>
        <table v-for="form in row.forms" :key="form.component" class="report-table answer-table">
          <caption>{{ form.name }}</caption>
          <thead>
            <tr><th>{{ $t('take_home.question') }}</th><th>{{ $t('take_home.answer') }}</th><th>{{ $t('take_home.what_happens') }}</th></tr>
          </thead>
          <tbody>
            <tr v-for="question in form.questions" :key="question.id" :class="`q-${question.state}`">
              <td>{{ question.name }}</td>
              <td>{{ shown(question, question.value) }}</td>
              <td>
                {{ $t(`take_home.q_${question.state}`) }}
                <small v-if="['kept', 'overwrite'].includes(question.state)" class="state-date">
                  {{ $t('take_home.q_stored', { value: shown(question, question.old) }) }}
                </small>
                <small v-if="question.state === 'invalid' && question.message" class="state-date">{{ question.message }}</small>
              </td>
            </tr>
          </tbody>
        </table>
      </details>
    </component>
  </li>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useFormatters } from '@/composables/useFormatters'
import { formatAnswer } from '@/utils/forms/metadataValues'
import { answerOutcome, problemText } from '@/utils/participants/takeHome'

const SIGNS = { ok: 'check', nothing: 'minus', error: 'x' }
const TONES = { ok: 'ok', nothing: 'muted', error: 'error' }

const props = defineProps({
  row: { type: Object, required: true },
  checked: { type: Boolean, default: true },
  short: { type: Boolean, default: false }
})

const { t, te, locale } = useI18n()
const { formatDate } = useFormatters()
const outcome = computed(() => answerOutcome(props.row))
const compact = computed(() => props.short && props.row.status === 'ok' && !props.row.summary.kept)
const fileLabel = computed(() => {
  const match = /^code (\d+)$/.exec(props.row.file)
  return match ? t('take_home.code_n', { n: match[1] }) : props.row.file
})
const problem = computed(() => problemText({ code: props.row.code, params: props.row.params, detail: props.row.message }, t, te))
const shown = (question, value) => formatAnswer(question.type, value, t, null, locale.value)
</script>

<style scoped>
.answer { border: 1px solid var(--border); border-left-width: 4px; border-radius: var(--radius); padding: var(--space-3); background: var(--surface);
  }
.answer:has(> .short:not([open])) { padding-block: var(--space-2); }
.answer.is-ok { border-left-color: var(--success); }
.answer.is-error { border-left-color: var(--danger); }
.short > summary { cursor: pointer; }
.outcome { margin-left: var(--space-2); color: var(--text-2); }
.short > .answer-head { margin-top: var(--space-2); }
.short .answer-details { margin-left: 0; }
.answer-head { display: flex; align-items: flex-start; gap: var(--space-3); }
.answer-sign { flex: none; width: 24px; text-align: center; }
.answer-text { flex: 1; min-width: 0; display: grid; gap: 2px; overflow-wrap: anywhere; }
.answer-text small { color: var(--text-muted); font-size: var(--fs-xs); }
.answer-problem { color: var(--danger-text); }
.answer-kept { color: var(--warning-text); }
.answer-details { margin: var(--space-2) 0 0 36px; }
.answer-details summary { cursor: pointer; font-size: var(--fs-sm); color: var(--accent-text); }
.answer-table { margin-top: var(--space-2); width: 100%; }
.answer-table caption { text-align: left; font-weight: var(--fw-semibold); font-size: var(--fs-sm); padding: var(--space-2) 0; }
.answer-table td { overflow-wrap: anywhere; }
.state-date { color: var(--text-muted); font-size: var(--fs-xs); margin-left: var(--space-2); }
tr.q-same td, tr.q-empty td { color: var(--text-muted); }
tr.q-invalid td, tr.q-missing td { background: color-mix(in srgb, var(--danger) 8%, transparent); }
tr.q-kept td { background: color-mix(in srgb, var(--warning, #d97706) 8%, transparent); }
</style>
