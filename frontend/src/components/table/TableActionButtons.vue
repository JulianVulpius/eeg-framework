<template>
  <div class="action-buttons">
    <button v-if="showPreview" type="button" class="btn-icon" data-testid="row-preview" :title="$t('preview.action')" :aria-label="label($t('preview.action'))" @click="$emit('preview', item)">
      <AppIcon name="eye" :size="16" />
    </button>

    <button v-if="showBuild" type="button" class="btn-icon" data-testid="row-build" :title="$t('flow.action')" :aria-label="label($t('flow.action'))" @click="$emit('build', item)">
      <AppIcon name="blocks" :size="16" />
    </button>

    <button v-if="showEdit && canEdit" type="button" @click="$emit('edit', item)" class="btn-icon" :title="editTitle || $t('actions.edit')" :aria-label="label(editTitle || $t('actions.edit'))">
      <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z" /></svg>
    </button>
    
    <button v-if="showCopy && canEdit" type="button" @click="$emit('copy', item)" class="btn-icon" :title="$t('copies.action')" :aria-label="label($t('copies.action'))">
      <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2" /><path d="M5 15V6a2 2 0 0 1 2-2h9" /></svg>
    </button>

    <button
      v-if="missingForms.length && canEdit"
      type="button"
      class="btn-icon btn-missing-form"
      :title="$t('metadata_tool.missing', { names: missingForms.join(', ') })"
      :aria-label="label($t('metadata_tool.missing', { names: missingForms.join(', ') }))"
      @click="$emit('edit-metadata', item)"
    ><AppIcon name="alert" tone="warn" /></button>

    <button 
      v-if="hasMetadata" 
      @click="$emit('view-metadata', item)" 
      type="button"
      class="btn-icon btn-view-meta" 
      :title="$t('metadata_tool.view')"
      :aria-label="label($t('metadata_tool.view'))"
    >
      <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z" /><circle cx="7.5" cy="7.5" r="1.5" /></svg>
    </button>

    <button 
      v-if="(tableSupportsMetadata || hasMetadata) && canEdit" 
      @click="$emit('edit-metadata', item)" 
      type="button"
      class="btn-icon btn-edit-meta" 
      :title="$t('metadata_tool.edit')"
      :aria-label="label($t('metadata_tool.edit'))"
    >
      <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z" /><path d="M14 3v6h6M8 13h8M8 17h5" /></svg>
    </button>

    <button v-if="showDelete && canDelete" type="button" @click="$emit('delete', item)" class="btn-icon btn-icon-danger" :title="$t('actions.delete')" :aria-label="label($t('actions.delete'))">
      <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6M10 11v6M14 11v6" /></svg>
    </button>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useRoute } from 'vue-router'
import { useAuth } from '@/composables/useAuth'
import { areaForPath } from '@/utils/permissions'

const props = defineProps({
  item: { type: Object, default: null },
  itemLabel: { type: String, default: '' },
  area: { type: String, default: null },
  scope: { type: Object, default: null },
  showEdit: { type: Boolean, default: true },
  editTitle: { type: String, default: '' },
  showDelete: { type: Boolean, default: true },
  showCopy: { type: Boolean, default: false },
  showPreview: { type: Boolean, default: false },
  showBuild: { type: Boolean, default: false },
  
  tableSupportsMetadata: {
    type: Boolean,
    default: false
  },
  hasMetadata: {
    type: Boolean,
    default: false 
  },
  missingForms: { type: Array, default: () => [] }
})

defineEmits(['edit', 'copy', 'delete', 'preview', 'build', 'view-metadata', 'edit-metadata'])

const route = useRoute()
const auth = useAuth()
const pageArea = computed(() => props.area || areaForPath(route.path))
const canEdit = computed(() => auth.can(pageArea.value, 'edit', props.scope))
const canDelete = computed(() => auth.can(pageArea.value, 'delete', props.scope))

const label = (action) => {
  const name = props.itemLabel || props.item?.name || props.item?.identifier || ''
  return name ? `${action}: ${name}` : action
}
</script>

<style scoped>
.action-buttons { display: flex; gap: 2px; justify-content: flex-end; }
.btn-missing-form { color: var(--warning-text); font-size: 15px; line-height: 1; }
.btn-view-meta { color: var(--accent-text); }
.btn-icon-danger:hover:not(:disabled) { color: var(--danger-text); background: var(--danger-subtle); }
</style>
