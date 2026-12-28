<template>
  <div class="table-container session-table">
    <table class="data-table session-list">
      <thead>
        <tr>
          <th>{{ $t('views.history.subject') }}</th>
          <th v-if="showStudy">{{ $t('views.history.study_event') }}</th>
          <th>{{ $t('views.history.page_group') }}</th>
          <th class="col-extra">{{ $t('common.date') }}</th>
          <th>{{ $t('views.history.state') }}</th>
          <th class="actions-column">{{ $t('actions.actions') }}</th>
        </tr>
      </thead>
      <tbody v-for="block in blocks" :key="block.key" :data-testid="`sessions-${block.key}`">
        <tr class="section-row">
          <th :colspan="columnCount" scope="rowgroup">
            {{ $t(`views.sessions.section_${block.key}`) }} <span class="count">{{ block.rows.length }}</span>
          </th>
        </tr>
        <tr v-for="row in block.shown" :key="row.key">
          <td>
            <button v-if="reports && hasSessions(row)" type="button" class="link-cell strong" data-tour="history-report"
                    :title="$t('views.sessions.person_report')" @click="$emit('combined-report', row)">
              {{ row.subjectName }}
            </button>
            <strong v-else>{{ row.subjectName }}</strong>
          </td>
          <td v-if="showStudy">{{ row.eventName }}</td>
          <td>
            <button v-if="reports && row.id" type="button" class="link-cell" :title="$t('views.sessions.appointment_report')"
                    @click="$emit('pagegroup-report', row)">
              {{ row.phaseOrder }}. {{ row.pageGroupName }}
            </button>
            <span v-else>{{ row.phaseOrder }}. {{ row.pageGroupName }}</span>
            <small v-if="row.eventGroupName" class="muted"> · {{ row.eventGroupName }}</small>
            <small v-if="row.id" class="date-below muted">{{ [row.displayDate, ...placeOf(row)].join(' · ') }}</small>
          </td>
          <td class="date-cell col-extra">
            {{ row.displayDate || '-' }}
            <small v-if="placeOf(row).length" class="muted">{{ placeOf(row).join(' · ') }}</small>
          </td>
          <td>
            <span v-if="!row.id" class="badge badge-neutral">{{ $t('views.sessions.not_started') }}</span>
            <SessionStatus v-else :session="row" :status="statuses?.[row.id]" :invitable="invitable" @invitation="$emit('invitation', row)" />
          </td>
          <td class="actions-cell">
            <div class="row-actions">
              <button v-if="!row.id && canEdit(row)" type="button" class="btn-secondary btn-sm" data-testid="session-start"
                      @click="$emit('start', row)">
                <AppIcon name="play" :size="14" /> {{ $t('views.sessions.start_row') }}
              </button>
              <button v-if="block.key === 'open' && canEdit(row)" type="button" class="btn-primary btn-sm" data-testid="session-continue"
                      @click="$emit('continue', row)">
                {{ $t('views.sessions.continue') }}
              </button>
              <button v-if="row.id && reports" type="button" class="btn-secondary btn-sm" data-testid="session-report"
                      @click="$emit('single-report', row)">
                {{ $t('views.sessions.report') }}
              </button>
              <TableActionButtons
                v-if="row.id" area="sessions" :scope="{ event: row.eventId, group: row.eventGroupId }" :item="row" :item-label="row.label"
                :table-supports-metadata="tableSupportsMetadata" :has-metadata="!!metadataPresence[row.id]"
                :edit-title="$t('views.history.edit_notes')" edit-icon="text" :delete-level="isUntouched(row) ? 'edit' : 'delete'"
                :delete-title="isUntouched(row) ? $t('views.sessions.discard') : ''"
                :extra="canEdit(row) ? extraActions(row, block.key) : []"
                @edit="$emit('edit-notes', row)" @view-metadata="$emit('view-metadata', row)" @edit-metadata="$emit('edit-metadata', row)"
                @delete="$emit(isUntouched(row) ? 'discard-session' : 'delete-session', row)"
              />
            </div>
          </td>
        </tr>
        <tr v-if="block.shown.length < block.rows.length" class="more-row">
          <td :colspan="columnCount">
            <button type="button" class="btn-link" data-testid="sessions-more" @click="more(block)">
              {{ $t('views.sessions.show_more', { n: block.rows.length - block.shown.length }) }}
            </button>
          </td>
        </tr>
      </tbody>
      <tbody v-if="!blocks.length">
        <tr>
          <td :colspan="columnCount" class="empty-cell">
            {{ loading ? $t('common.loading') : $t(filtered ? 'views.sessions.nothing_found' : 'views.sessions.none_yet') }}
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { computed, reactive, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import SessionStatus from '@/components/domain/sessions/SessionStatus.vue'
import { useAuth } from '@/composables/useAuth'

const FIRST_ROWS = { open: 50, planned: 5, complete: 25 }
const MORE_ROWS = 50

const props = defineProps({
  groups: { type: Object, required: true },
  view: { type: String, default: 'all' },
  statuses: { type: Object, default: null },
  showStudy: { type: Boolean, default: false },
  reports: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
  filtered: { type: Boolean, default: false },
  invitable: { type: Boolean, default: false },
  tableSupportsMetadata: { type: Boolean, default: false },
  metadataPresence: { type: Object, default: () => ({}) },
  peopleWithSessions: { type: Set, default: () => new Set() }
})
const emit = defineEmits([
  'start', 'continue', 'reassign', 'single-report', 'combined-report', 'pagegroup-report', 'invitation', 'edit-notes', 'view-metadata',
  'edit-metadata', 'delete-session', 'discard-session'
])

const { t } = useI18n()
const auth = useAuth()
const columnCount = computed(() => (props.showStudy ? 6 : 5))
const limits = reactive({ ...FIRST_ROWS })
watch(() => props.view, () => Object.assign(limits, FIRST_ROWS))
const blocks = computed(() => ['open', 'planned', 'complete']
  .filter(key => (props.view === 'all' || props.view === key) && props.groups[key]?.length)
  .map(key => {
    const rows = props.groups[key]
    return { key, rows, shown: rows.slice(0, props.view === key ? Math.max(limits[key], MORE_ROWS) : limits[key]) }
  }))
const more = (block) => { limits[block.key] = block.shown.length + MORE_ROWS }
const placeOf = (row) => [row.locationName, row.performedBy].filter(Boolean)
const canEdit = (row) => auth.can('sessions', 'edit', { event: row.eventId, group: row.eventGroupId })
const isUntouched = (row) => {
  const status = props.statuses?.[row.id]
  return status?.state === 'empty' && !status.has_notes && !status.device_setups && !status.earlier_runs && !props.metadataPresence[row.id]
    && !row.subjectEntry && !row.takeHome
}
const extraActions = (row, part) => [
  part === 'complete' && { key: 'reopen', icon: 'pencil', label: t('views.sessions.reopen'), run: () => emit('continue', row) },
  { key: 'reassign', icon: 'arrowLeftRight', label: t('views.sessions.reassign.action'), run: () => emit('reassign', row) }
]
const hasSessions = (row) => props.peopleWithSessions.has(`${row.eventId}_${row.subjectId}`)
</script>

<style scoped>
.section-row th { background: var(--surface-2); text-transform: none; letter-spacing: 0; font-size: var(--fs-sm); font-weight: var(--fw-semibold);
  color: var(--text); padding-block: var(--space-2); }
.section-row .count { font-weight: normal; color: var(--text-muted); margin-left: 4px; }
.link-cell { background: none; border: 0; padding: 0; font: inherit; color: var(--accent-text); cursor: pointer; text-align: left; }
.link-cell:hover { text-decoration: underline; }
.link-cell.strong { font-weight: var(--fw-semibold); }
.muted { color: var(--text-muted); }
.date-cell { white-space: nowrap; font-variant-numeric: tabular-nums; }
.date-cell small { display: block; white-space: normal; }
.date-below { display: none; font-variant-numeric: tabular-nums; }
.row-actions { display: flex; gap: 6px; justify-content: flex-end; align-items: center; }
.more-row td, .empty-cell { text-align: center; color: var(--text-muted); }
.empty-cell { padding: var(--space-6); }
@media (max-width: 1140px) {
  .row-actions { flex-wrap: wrap; min-width: 190px; }
  .actions-cell { white-space: normal; }
}
@media (max-width: 1100px) { .date-below { display: block; } }
@media (max-width: 760px) {
  .session-list, .session-list tbody { display: block; }
  .session-list thead { display: none; }
  .session-list tr { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-1) var(--space-3); padding: var(--space-3);
    border-bottom: 1px solid var(--border); }
  .session-list tbody:last-child tr:last-child { border-bottom: 0; }
  .session-list td, .session-list th { display: block; padding: 0 !important; border: 0; }
  .session-list .col-extra { display: none; }
  .session-list .section-row { padding: var(--space-2) var(--space-3); background: var(--surface-2); }
  .session-list td.actions-cell { flex-basis: 100%; position: static !important; }
  .row-actions { justify-content: flex-start; min-width: 0; margin-top: var(--space-1); }
}
</style>
