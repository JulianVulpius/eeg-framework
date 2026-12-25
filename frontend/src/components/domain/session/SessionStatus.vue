<template>
  <div class="status-line">
    <template v-if="status">
      <span class="badge" :class="stateBadge(status).cls">
        {{ $t(`views.history.state_${status.state}`) }}
        <small v-if="stateBadge(status).pages"> · {{ $t('views.history.pages', { pages: stateBadge(status).pages }) }}</small>
      </span>
      <span v-if="status.recordings" class="data-chip" :title="$t('views.history.recordings_n', { n: status.recordings }, status.recordings)">
        <AppIcon name="headphones" /> {{ status.recordings }}
      </span>
      <span v-if="status.trigger_check" class="data-chip" :class="status.trigger_check === 'ok' ? 'is-ok' : 'is-warn'"
            :title="$t(`views.history.trigger_${status.trigger_check}`)">
        LSL <AppIcon :name="status.trigger_check === 'ok' ? 'check' : 'alert'" :tone="status.trigger_check === 'ok' ? 'ok' : 'warn'" :size="14" />
      </span>
      <span v-if="status.documents_open" class="data-chip is-warn" :title="$t('views.history.documents_open', { n: status.documents_open })">
        <AppIcon name="file" /> {{ status.documents_open }}
      </span>
      <span v-if="status.channels_not_good" class="data-chip is-warn"
            :title="$t('views.history.channels_not_good', { n: status.channels_not_good }, status.channels_not_good)">
        <AppIcon name="waves" /> {{ status.channels_not_good }}
      </span>
      <span v-if="(status.forms_missing || []).length" class="data-chip is-warn"
            :title="$t('metadata_tool.missing', { names: status.forms_missing.join(', ') })">
        <AppIcon name="alert" /> {{ $t('views.history.forms_missing_chip') }}
      </span>
    </template>
    <button v-if="session.subjectEntry && invitable" type="button" class="btn-link performed-by" :title="$t('invitation.dialog_title')"
            @click="$emit('invitation')">
      <AppIcon name="qr" :size="13" /> {{ $t('views.history.subject_entry') }}
    </button>
    <small v-else-if="session.subjectEntry" class="performed-by" :title="$t('my_data.launch_label')">
      <AppIcon name="pencil" :size="13" /> {{ $t('views.history.subject_entry') }}
    </small>
    <small v-if="session.takeHome && session.takeHome.imported_at" class="performed-by"
           :title="$t('views.history.take_home_answered', { date: shortDate(session.takeHome.answered_at || session.takeHome.imported_at) })">
      <AppIcon name="mail" :size="13" /> {{ $t('views.history.take_home_chip_answered') }}
    </small>
    <small v-else-if="session.takeHome" class="performed-by take-home-open"
           :title="$t('views.history.take_home_waiting', { date: shortDate(session.takeHome.created_at) })">
      <AppIcon name="mail" :size="13" /> {{ $t('views.history.take_home_chip_waiting') }}
    </small>
    <span v-if="session.notes" class="data-chip" :title="session.notes"><AppIcon name="text" /></span>
  </div>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import { stateBadge } from '@/utils/sessionFilters'
import { useFormatters } from '@/composables/useFormatters'

defineProps({
  session: { type: Object, required: true },
  status: { type: Object, default: null },
  invitable: { type: Boolean, default: false }
})
defineEmits(['invitation'])
const { formatDate: shortDate } = useFormatters()
</script>

<style scoped>
.status-line { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.performed-by { color: var(--text-muted); font-size: var(--fs-xs); }
.take-home-open { color: var(--warning-text); }
.data-chip { font-size: var(--fs-xs); padding: 0 6px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface-2); }
.data-chip.is-ok { border-color: var(--success, #16a34a); }
.data-chip.is-warn { border-color: var(--warning, #d97706); }
</style>
