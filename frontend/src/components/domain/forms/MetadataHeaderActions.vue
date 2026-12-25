<template>
  <div v-if="meta.hasAnyInDb.value || meta.requiredCategories.value.length" class="header-metadata-actions" data-tour="metadata-actions">
    <label
      v-if="meta.requiredCategories.value.length"
      class="incomplete-toggle"
      :class="{ 'has-missing': meta.missingCount.value > 0 }"
      :title="$t('metadata_tool.required_hint', { names: requiredNames })"
    >
      <input :checked="meta.onlyIncomplete.value" type="checkbox" @change="meta.setOnlyIncomplete($event.target.checked)" />
      <AppIcon name="alert" tone="warn" /> {{ $t('metadata_tool.only_incomplete', { n: meta.missingCount.value }) }}
    </label>
    <div v-if="meta.filterState.value.isActive" class="active-filter-badge" role="status">
      <span>
        <AppIcon name="filter" />
        {{ $t('metadata_filter.active') }} <strong>{{ $t('metadata_filter.rules', meta.filterState.value.ruleCount) }}</strong>
      </span>
      <button
        type="button" class="btn-clear" :title="$t('metadata_filter.clear')" :aria-label="$t('metadata_filter.clear')"
        @click="meta.clearMetaFilter"
      ><AppIcon name="x" /></button>
    </div>
    <button v-if="meta.hasAnyInDb.value" type="button" class="btn-secondary" @click="meta.openFilter">
      <AppIcon name="filter" /> {{ $t('metadata_filter.button') }}
    </button>
    <button
      v-if="meta.hasAnyInDb.value && meta.model !== 'session'" type="button" class="btn-secondary"
      :title="$t('metadata_tool.export_hint')" @click="meta.exportCsv"
    >
      <AppIcon name="download" /> {{ $t('metadata_tool.export_csv') }}
    </button>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'

const props = defineProps({
  meta: { type: Object, required: true }
})

const requiredNames = computed(() => props.meta.requiredCategories.value.map(category => category.name).join(', '))
</script>

<style scoped>
.incomplete-toggle {
  display: inline-flex; align-items: center; gap: 6px; font-weight: normal; font-size: var(--fs-sm);
  padding: 4px 10px; border: 1px solid var(--border); border-radius: 999px; cursor: pointer;
}
.incomplete-toggle.has-missing { border-color: var(--warning); }
</style>
