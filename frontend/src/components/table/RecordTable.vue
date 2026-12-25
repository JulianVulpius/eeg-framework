<template>
  <ListBar :list="list" />
  <div class="table-container">
    <table class="data-table">
      <thead>
        <tr>
          <th v-if="showIds" class="id-column">{{ $t('common.id') }}</th>
          <slot name="columns"></slot>
          <th class="actions-column">{{ $t('actions.actions') }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="item in list.rows.value" :key="item.id" :class="rowClass(item)">
          <td v-if="showIds" class="id-column">{{ item.id }}</td>
          <slot name="cells" :item="item"></slot>
          <td class="actions-cell">
            <TableActionButtons
              :item="item" v-bind="{ ...metadataState(item), ...actionsOf(item) }"
              @edit="$emit('edit', item)" @delete="records.confirmAndDelete(item.id)"
              @copy="$emit('copy', item)" @preview="$emit('preview', item)" @build="$emit('build', item)"
              @view-metadata="meta.openView(item, nameOf(item))" @edit-metadata="meta.openEdit(item, nameOf(item))"
            />
          </td>
        </tr>
        <ListEnd :list="list" />
      </tbody>
    </table>
  </div>
  <MetadataModals v-if="meta" :meta="meta" />
</template>

<script setup>
import { computed } from 'vue'
import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import MetadataModals from '@/components/domain/metadata/MetadataModals.vue'
import { useAuth } from '@/composables/useAuth'

const props = defineProps({
  records: { type: Object, required: true },
  actions: { type: [Object, Function], default: () => ({}) },
  rowClass: { type: Function, default: () => '' }
})
defineEmits(['edit', 'copy', 'preview', 'build'])

const list = props.records.list
const meta = props.records.meta
const showIds = computed(() => useAuth().preferences.value.id_column === 'shown')

const actionsOf = (item) => (typeof props.actions === 'function' ? props.actions(item) : props.actions)
const nameOf = (item) => item.name || item.identifier
const metadataState = ({ id }) => (meta && {
  tableSupportsMetadata: meta.tableSupportsMetadata.value,
  hasMetadata: Boolean(meta.presence.value[id]),
  missingForms: meta.missing.value[id] || []
})
</script>
