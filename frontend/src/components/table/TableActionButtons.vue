<template>
  <div class="action-buttons">
    <button
      v-if="missingForms.length && canEdit" type="button" class="btn-icon btn-missing-form"
      :title="$t('metadata_tool.missing', { names: missingForms.join(', ') })"
      :aria-label="label($t('metadata_tool.missing', { names: missingForms.join(', ') }))"
      @click="$emit('edit-metadata', item)"
    ><AppIcon name="alert" tone="warn" /></button>
    <button
      v-for="action in icons" :key="action.key" type="button" class="btn-icon" :class="{ 'btn-icon-danger': action.danger }"
      :title="action.label" :aria-label="action.aria" :data-testid="`row-${action.key}`" @click="action.run()"
    ><AppIcon :name="action.icon" :size="16" /></button>
    <RowMenu v-if="menu.length" :actions="menu" :label="label($t('list.more_actions'))" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import RowMenu from '@/components/table/RowMenu.vue'
import { useRoute } from 'vue-router'
import { useAuth } from '@/composables/useAuth'
import { areaForPath } from '@/utils/accounts/permissions'

const props = defineProps({
  item: { type: Object, default: null },
  itemLabel: { type: String, default: '' },
  area: { type: String, default: null },
  scope: { type: Object, default: null },
  showEdit: { type: Boolean, default: true },
  editTitle: { type: String, default: '' },
  editIcon: { type: String, default: 'pencil' },
  showDelete: { type: Boolean, default: true },
  deleteLevel: { type: String, default: 'delete' },
  deleteTitle: { type: String, default: '' },
  showCopy: { type: Boolean, default: false },
  showPreview: { type: Boolean, default: false },
  showBuild: { type: Boolean, default: false },
  tableSupportsMetadata: { type: Boolean, default: false },
  hasMetadata: { type: Boolean, default: false },
  missingForms: { type: Array, default: () => [] },
  extra: { type: Array, default: () => [] }
})

const emit = defineEmits(['edit', 'copy', 'delete', 'preview', 'build', 'view-metadata', 'edit-metadata'])

const { t } = useI18n()
const route = useRoute()
const auth = useAuth()
const pageArea = computed(() => props.area || areaForPath(route.path))
const canEdit = computed(() => auth.can(pageArea.value, 'edit', props.scope))
const canDelete = computed(() => auth.can(pageArea.value, props.deleteLevel, props.scope))

const label = (action) => {
  const name = props.itemLabel || props.item?.name || props.item?.identifier || ''
  return name ? `${action}: ${name}` : action
}

const actions = computed(() => {
  const own = (key, icon, text, event = key) => ({ key, icon, label: text, aria: label(text), run: () => emit(event, props.item) })
  return [
    props.showBuild && own('build', 'blocks', t('flow.action')),
    props.showEdit && canEdit.value && own('edit', props.editIcon, props.editTitle || t('actions.edit')),
    props.showPreview && own('preview', 'eye', t('preview.action')),
    props.showCopy && canEdit.value && own('copy', 'copy', t('copies.action')),
    ...props.extra.filter(Boolean).map(action => ({ ...action, aria: label(action.label) })),
    canEdit.value
      ? (props.tableSupportsMetadata || props.hasMetadata) && own('edit-metadata', 'tag', t('metadata_tool.action'))
      : props.hasMetadata && own('view-metadata', 'tag', t('metadata_tool.action')),
    props.showDelete && canDelete.value && { ...own('delete', 'trash', props.deleteTitle || t('actions.delete')), danger: true }
  ].filter(Boolean)
})
const icons = computed(() => (actions.value.length <= 2 ? actions.value : actions.value.slice(0, 1)))
const menu = computed(() => (actions.value.length <= 2 ? [] : actions.value.slice(1)))
</script>

<style scoped>
.action-buttons { display: flex; gap: 2px; justify-content: flex-end; }
.btn-missing-form { color: var(--warning-text); font-size: 15px; line-height: 1; }
.btn-icon-danger:hover:not(:disabled) { color: var(--danger-text); background: var(--danger-subtle); }
</style>
