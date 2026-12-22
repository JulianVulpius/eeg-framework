<template>
  <div class="category-manager">
    <CrudHeader 
      :title="$t('nav.trigger_pairs')" 
      @add="target = { pair: null }" 
    />

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader class="col-30" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader class="col-35" :list="list" column="start_trigger" :title="$t('views.triggers.start_trigger')" />
            <SortHeader class="col-35" :list="list" column="end_trigger" :title="$t('views.triggers.end_trigger')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in list.rows.value" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><RowName :name="item.name" @open="target = { pair: item }" /></td>
            <td>{{ getTriggerName(item.start_trigger) }}</td>
            <td>{{ getTriggerName(item.end_trigger) }}</td>
            <td class="actions-cell">
              <TableActionButtons @edit="target = { pair: item }" @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
          <ListEnd :list="list" />
        </tbody>
      </table>
    </div>

    <MarkerDialog v-if="target" :kinds="['pair', 'existing']" :definitions="definitions" :pair="target.pair" @close="target = null" @saved="target = null; loadData()" />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import api, { reportApiError } from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import MarkerDialog from '@/components/domain/trigger/MarkerDialog.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'

import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import { useList } from '@/composables/useList'

const items = ref([])
const definitions = ref([])
const target = ref(null)
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const list = useList(items, {
  columns: {
    name: item => item.name,
    start_trigger: item => getTriggerName(item.start_trigger),
    end_trigger: item => getTriggerName(item.end_trigger)
  }
})

const loadData = async () => {
  try {
    const [resPairs, resDefs] = await Promise.all([
      api.get('triggers/pairs/'),
      api.get('triggers/definitions/')
    ])
    items.value = resPairs.data
    definitions.value = resDefs.data
  } catch (error) { reportApiError(error) }
}

const getTriggerName = (id) => {
  if (!id) return '-'
  const def = definitions.value.find(d => d.id === id)
  return def ? `${def.name} (${def.trigger_character})` : id
}

const confirmAndDelete = (id) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`triggers/pairs/${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `triggers/pairs/${id}/delete-preview/` })
}

onMounted(loadData)
</script>
