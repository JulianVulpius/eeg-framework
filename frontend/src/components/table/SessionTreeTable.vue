<template>
  <table class="data-table tree-table">
    <thead>
      <tr>
        <th class="col-25">
          <ColumnHeaderFilter :title="$t('views.history.study_event')" :model-value="columnFilters.event" :placeholder="$t('common.search')" @update:model-value="setFilter('event', $event)" />
        </th>
        <th class="col-20">
          <ColumnHeaderFilter :title="$t('views.history.subject')" :model-value="columnFilters.subject" :placeholder="$t('common.search')" @update:model-value="setFilter('subject', $event)" />
        </th>
        <th class="col-20">
          <ColumnHeaderFilter :title="$t('views.events.target_group')" :model-value="columnFilters.eventGroup" :placeholder="$t('common.search')" @update:model-value="setFilter('eventGroup', $event)" />
        </th>
        <th class="col-20">
          <ColumnHeaderFilter :title="$t('views.history.event_creator')" :model-value="columnFilters.creator" :placeholder="$t('common.search')" @update:model-value="setFilter('creator', $event)" />
        </th>
        <th class="actions-column">{{ $t('actions.actions') }}</th>
      </tr>
    </thead>
    
    <tbody v-if="groupedData.length === 0">
      <tr>
        <td colspan="5" class="empty-state" style="text-align: center; padding: 30px; color: var(--text-muted);">
          {{ $t('common.no_data') }}
        </td>
      </tr>
    </tbody>

    <tbody v-else v-for="group in groupedData" :key="group.id" class="group-body">
      <tr class="root-row" :aria-expanded="expandedGroups.includes(group.id) ? 'true' : 'false'" tabindex="0" @keydown.enter.self.prevent="toggleGroup(group.id)" @keydown.space.self.prevent="toggleGroup(group.id)" @click="toggleGroup(group.id)">
        <td>
          <span class="expand-icon"><AppIcon :name="expandedGroups.includes(group.id) ? 'chevronDown' : 'chevronRight'" :size="14" /></span>
          <strong>{{ group.eventName }}</strong>
        </td>
        <td><strong>{{ group.subjectName }}</strong></td>
        <td>
          <span v-if="group.eventGroups && group.eventGroups.length">
            {{ group.eventGroups.join(', ') }}
          </span>
          <span v-else class="text-muted">-</span>
        </td>
        <td>{{ group.eventCreator }}</td>
        <td class="actions-cell" @click.stop>
          <button class="btn-secondary btn-sm" data-tour="history-report" @click="$emit('combined-report', group.eventId, group.subjectId)">
            {{ $t('views.history.btn_combined') }}
          </button>
        </td>
      </tr>

      <template v-if="expandedGroups.includes(group.id)">
        <tr v-for="sess in group.sessions" :key="sess.id" class="child-row">
          <td colspan="2" class="child-indent">
            <AppIcon name="cornerDownRight" class="child-connector" />
            <span style="margin-right: 12px;"><span v-if="sess.phaseOrder">{{ sess.phaseOrder }}. </span>{{ sess.pageGroupName }}<span v-if="sess.eventGroupName" style="color: var(--text-muted);"> · {{ sess.eventGroupName }}</span></span>
            <span v-if="sess.notes" class="notes-indicator" :title="sess.notes"><AppIcon name="text" /></span>
            <button class="btn-secondary btn-sm" @click="$emit('pagegroup-report', group.eventId, sess.pageGroupId)">
              {{ $t('views.history.btn_pagegroup') }}
            </button>
            <div v-if="statusMap[sess.id]" class="status-line">
              <span class="badge" :class="stateBadge(statusMap[sess.id]).cls">
                {{ $t(`views.history.state_${statusMap[sess.id].state}`) }}
                <small v-if="stateBadge(statusMap[sess.id]).pages"> · {{ $t('views.history.pages', { pages: stateBadge(statusMap[sess.id]).pages }) }}</small>
              </span>
              <span v-if="statusMap[sess.id].recordings" class="data-chip" :title="$t('views.history.recordings_n', { n: statusMap[sess.id].recordings })"><AppIcon name="headphones" /> {{ statusMap[sess.id].recordings }}</span>
              <span v-if="statusMap[sess.id].trigger_check" class="data-chip" :class="statusMap[sess.id].trigger_check === 'ok' ? 'is-ok' : 'is-warn'"
                    :title="$t(`views.history.trigger_${statusMap[sess.id].trigger_check}`)">
                LSL <AppIcon :name="statusMap[sess.id].trigger_check === 'ok' ? 'check' : 'alert'" :tone="statusMap[sess.id].trigger_check === 'ok' ? 'ok' : 'warn'" :size="14" />
              </span>
              <span v-if="statusMap[sess.id].documents_open" class="data-chip is-warn" :title="$t('views.history.documents_open', { n: statusMap[sess.id].documents_open })"><AppIcon name="file" /> {{ statusMap[sess.id].documents_open }}</span>
              <span v-if="statusMap[sess.id].channels_not_good" class="data-chip is-warn" :title="$t('views.history.channels_not_good', { n: statusMap[sess.id].channels_not_good })"><AppIcon name="waves" /> {{ statusMap[sess.id].channels_not_good }}</span>
              <span v-if="(statusMap[sess.id].forms_missing || []).length" class="data-chip is-warn" :title="$t('metadata_tool.missing', { names: statusMap[sess.id].forms_missing.join(', ') })"><AppIcon name="alert" /> {{ $t('views.history.forms_missing_chip') }}</span>
            </div>
          </td>
          <td class="timestamp-cell">
            {{ sess.displayDate }}
            <small v-if="sess.performedBy" class="performed-by" :title="$t('views.history.performed_by')"><AppIcon name="user" :size="13" /> {{ sess.performedBy }}</small>
            <button v-if="sess.subjectEntry && invitable" type="button" class="btn-link performed-by" :title="$t('invitation.dialog_title')" @click="$emit('invitation', sess, group)"><AppIcon name="qr" :size="13" /> {{ $t('views.history.subject_entry') }}</button>
            <small v-else-if="sess.subjectEntry" class="performed-by" :title="$t('my_data.launch_label')"><AppIcon name="pencil" :size="13" /> {{ $t('views.history.subject_entry') }}</small>
            <small v-if="sess.takeHome && sess.takeHome.imported_at" class="performed-by" :title="$t('views.history.take_home_answered', { date: shortDate(sess.takeHome.answered_at || sess.takeHome.imported_at) })"><AppIcon name="mail" :size="13" /> {{ $t('views.history.take_home_chip_answered') }}</small>
            <small v-else-if="sess.takeHome" class="performed-by take-home-open" :title="$t('views.history.take_home_waiting', { date: shortDate(sess.takeHome.created_at) })"><AppIcon name="mail" :size="13" /> {{ $t('views.history.take_home_chip_waiting') }}</small>
          </td>
          <td>
            <span v-if="sess.locationName" class="badge location-badge">
              <AppIcon name="pin" :size="13" /> {{ sess.locationName }}
            </span>
            <span v-else>-</span>
          </td>
          <td class="actions-cell">
            <div style="display: flex; gap: 6px; justify-content: flex-end; align-items: center;">
              <button class="btn-secondary btn-sm" @click="$emit('single-report', sess.id, group.eventId, group.subjectId)">
                {{ $t('views.history.btn_single') }}
              </button>
              <TableActionButtons
                area="sessions"
                :scope="{ event: group.eventId, group: sess.eventGroupId }"
                :item="sess"
                :table-supports-metadata="tableSupportsMetadata"
                :has-metadata="!!metadataPresence[sess.id]"
                :edit-title="$t('views.history.edit_notes')"
                @edit="$emit('edit-notes', sess)"
                @view-metadata="$emit('view-metadata', sess)"
                @edit-metadata="$emit('edit-metadata', sess)"
                @delete="$emit('delete-session', sess.id)"
              />
            </div>
          </td>
        </tr>
      </template>
    </tbody>
  </table>
</template>

<script setup>
import ColumnHeaderFilter from './ColumnHeaderFilter.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import TableActionButtons from './TableActionButtons.vue'
import { stateBadge } from '@/utils/sessionFilters'
import { useFormatters } from '@/composables/useFormatters'

const { formatDate: shortDate } = useFormatters()

const props = defineProps({
  groupedData: { type: Array, required: true },
  columnFilters: { type: Object, required: true },
  tableSupportsMetadata: { type: Boolean, default: false },
  metadataPresence: { type: Object, default: () => ({}) },
  statusMap: { type: Object, default: () => ({}) },
  invitable: { type: Boolean, default: false }
})

const emit = defineEmits(['combined-report', 'single-report', 'pagegroup-report', 'delete-session', 'edit-notes', 'view-metadata',
  'edit-metadata', 'invitation', 'update:columnFilters'])

const setFilter = (key, value) => emit('update:columnFilters', { ...props.columnFilters, [key]: value })

const expandedGroups = defineModel('expanded', { type: Array, default: () => [] })

const toggleGroup = (groupId) => {
  expandedGroups.value = expandedGroups.value.includes(groupId)
    ? expandedGroups.value.filter(id => id !== groupId)
    : [...expandedGroups.value, groupId]
}
</script>

<style scoped>
.tree-table { border-collapse: collapse; width: 100%; }
.group-body { border-bottom: 2px solid var(--border); }
.root-row { cursor: pointer; background-color: var(--surface-2); transition: background-color 0.2s; }
.root-row:hover { background-color: var(--surface-3); }
.expand-icon { display: inline-block; width: 20px; font-size: var(--fs-sm); color: var(--text-muted); }
.child-row { background-color: var(--surface); }
.child-row:hover { background-color: var(--surface-2); }
.child-indent { padding-left: 2rem !important; color: var(--text-2); }
.child-connector { color: var(--text-faint); margin-right: 8px; }
.timestamp-cell { color: var(--text-muted); font-variant-numeric: tabular-nums; }
.notes-indicator { cursor: help; margin-right: 8px; }
.location-badge { background-color: var(--surface-3); color: var(--text-2); border-radius: var(--radius-sm); padding: 2px 6px; font-size: var(--fs-sm);}
.performed-by { display: block; color: var(--text-muted); font-size: var(--fs-xs); }
.take-home-open { color: var(--warning-text); }
.status-line { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; align-items: center; }
.data-chip { font-size: var(--fs-xs); padding: 0 6px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface-2); }
.data-chip.is-ok { border-color: var(--success, #16a34a); }
.data-chip.is-warn { border-color: var(--warning, #d97706); }
</style>