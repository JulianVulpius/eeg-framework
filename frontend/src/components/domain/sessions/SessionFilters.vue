<template>
  <section class="list-tools history-filters" :aria-label="$t('views.history.filters')">
    <div class="views" role="group" :aria-label="$t('views.history.state')">
      <button v-for="key in views" :key="key" type="button" class="view-chip" :class="{ 'is-selected': view === key }"
              :aria-pressed="view === key ? 'true' : 'false'" :data-testid="`sessions-view-${key}`" @click="view = key">
        {{ $t(`views.sessions.view_${key}`) }} <span v-if="counts" class="count">{{ counts[key] }}</span>
      </button>
    </div>
    <input id="sessions-search" v-model="text" type="search" class="form-control search" :placeholder="$t('views.sessions.search')"
           :aria-label="$t('views.sessions.search')" />
    <slot></slot>
    <button type="button" class="btn-secondary" :aria-expanded="isOpen ? 'true' : 'false'" data-testid="history-more" @click="isOpen = !isOpen">
      <AppIcon name="filter" /> {{ active ? $t('views.history.more_filters_active', { n: active }) : $t('views.sessions.filter') }}
    </button>
    <button v-if="active" type="button" class="btn-link" data-testid="sessions-reset" @click="$emit('reset')">
      {{ $t('views.history.reset_filters') }}
    </button>
    <div v-if="isOpen" class="filter-grid">
      <div class="form-group">
        <label for="hist-from">{{ $t('views.history.date_from') }}</label>
        <DateInput id="hist-from" v-model="filters.dateFrom" />
      </div>
      <div class="form-group">
        <label for="hist-to">{{ $t('views.history.date_to') }}</label>
        <DateInput id="hist-to" v-model="filters.dateTo" />
      </div>
      <div class="form-group">
        <label for="hist-phase">{{ $t('views.history.phase') }}</label>
        <select id="hist-phase" v-model="filters.pageGroup" class="form-control">
          <option value="">{{ $t('views.history.all') }}</option>
          <option v-for="entry in pageGroups" :key="entry.id" :value="String(entry.id)">{{ entry.name }}</option>
        </select>
      </div>
      <div class="form-group">
        <label for="hist-location">{{ $t('views.history.location') }}</label>
        <select id="hist-location" v-model="filters.location" class="form-control">
          <option value="">{{ $t('views.history.all') }}</option>
          <option value="none">{{ $t('views.history.no_location') }}</option>
          <option v-for="entry in locations" :key="entry.id" :value="String(entry.id)">{{ entry.name }}</option>
        </select>
      </div>
      <div class="form-group">
        <label for="hist-data">{{ $t('views.history.data') }}</label>
        <select id="hist-data" v-model="filters.data" class="form-control">
          <option value="">{{ $t('views.history.all') }}</option>
          <option v-for="option in DATA_OPTIONS" :key="option" :value="option">{{ $t(`views.history.data_${option}`) }}</option>
        </select>
      </div>
      <div v-if="meta.hasAnyInDb.value" class="form-group meta-filter">
        <button type="button" class="btn-secondary" @click="meta.openFilter"><AppIcon name="filter" /> {{ $t('metadata_filter.button') }}</button>
        <div v-if="meta.isFiltering.value" class="active-filter-badge">
          <span>{{ $t('metadata_filter.active') }} <strong>{{ $t('metadata_filter.rules', meta.filterState.value.ruleCount) }}</strong></span>
          <button type="button" class="btn-clear" :title="$t('metadata_filter.clear')" @click="meta.clearMetaFilter"><AppIcon name="x" /></button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import DateInput from '@/components/ui/DateInput.vue'
import { DATA_OPTIONS } from '@/utils/sessions/sessionFilters'

defineProps({
  views: { type: Array, required: true },
  counts: { type: Object, default: null },
  active: { type: Number, required: true },
  pageGroups: { type: Array, required: true },
  locations: { type: Array, required: true },
  meta: { type: Object, required: true }
})
defineEmits(['reset'])
const view = defineModel('view', { type: String, required: true })
const text = defineModel('text', { type: String, required: true })
const filters = defineModel('filters', { type: Object, required: true })

const isOpen = ref(false)
</script>

<style scoped>
.list-tools { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2) var(--space-3); margin-bottom: var(--space-3); }
.views { display: flex; flex-wrap: wrap; gap: 6px; }
.view-chip { min-height: 32px; padding: 0 var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface);
  color: var(--text-2); font-size: var(--fs-sm); cursor: pointer; }
.view-chip:hover { background: var(--surface-2); }
.view-chip.is-selected { border-color: var(--accent); background: var(--accent-subtle); color: var(--accent-text); font-weight: var(--fw-semibold); }
.view-chip .count { font-weight: normal; margin-left: 2px; font-variant-numeric: tabular-nums; }
.search { flex: 1 1 220px; max-width: 320px; margin-left: auto; }
.filter-grid { flex-basis: 100%; display: flex; flex-wrap: wrap; align-items: flex-end; gap: var(--space-2) var(--space-3); padding: var(--space-3);
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); }
.filter-grid .form-group { flex: 1 1 150px; margin-bottom: 0; }
.filter-grid .meta-filter { flex: 0 0 auto; display: flex; flex-wrap: wrap; gap: var(--space-2); }
</style>
