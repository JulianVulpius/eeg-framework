<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.trigger_pairs')" @add="dialog = { pair: null }" />

    <RecordTable :records="records" @edit="edit">
      <template #columns>
        <SortHeader class="col-30" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader class="col-35" :list="list" column="start_trigger" :title="$t('views.triggers.start_trigger')" />
        <SortHeader class="col-35" :list="list" column="end_trigger" :title="$t('views.triggers.end_trigger')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.name" @open="edit(item)" /></td>
        <td>{{ markerName(item.start_trigger) }}</td>
        <td>{{ markerName(item.end_trigger) }}</td>
      </template>
    </RecordTable>

    <MarkerDialog v-if="dialog" :kinds="['pair', 'existing']" :definitions="definitions" :pair="dialog.pair" @close="dialog = null"
                  @saved="dialog = null; loadData()" />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import MarkerDialog from '@/components/domain/triggers/MarkerDialog.vue'
import { useRecords } from '@/composables/useRecords'

const records = useRecords({
  endpoint: 'triggers/pairs',
  related: { definitions: 'triggers/definitions' },
  columns: {
    name: item => item.name,
    start_trigger: item => markerName(item.start_trigger),
    end_trigger: item => markerName(item.end_trigger)
  }
})
const { definitions, list, loadData } = records

const markerName = (id) => {
  if (!id) return '-'
  const marker = definitions.value.find(definition => definition.id === id)
  return marker ? `${marker.name} (${marker.trigger_character})` : id
}

const dialog = ref(null)
const edit = (pair) => { dialog.value = { pair } }
</script>
