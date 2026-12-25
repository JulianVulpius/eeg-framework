<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.trigger_definitions')" @add="adding = true" />

    <RecordTable :records="records" @edit="openItem">
      <template #columns>
        <SortHeader class="col-45" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader class="col-45" :list="list" column="trigger_character" :title="$t('views.triggers.trigger_character')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.name" @open="openItem(item)" /></td>
        <td><code>{{ item.trigger_character }}</code></td>
      </template>
    </RecordTable>

    <MarkerDialog v-if="adding" :definitions="items" @close="adding = false" @saved="adding = false; loadData()" />
    <RecordDialog :crud="crud" @save="save">
      <TextField v-model="form.name" :label="$t('common.name')" required :placeholder="$t('modal.name_placeholder')"
                 :error="crud.fieldErrors.value.name" />
      <TextField v-model="form.trigger_character" :label="$t('views.triggers.trigger_character')" required
                 :placeholder="$t('views.triggers.character_placeholder')" :error="crud.fieldErrors.value.trigger_character" />
    </RecordDialog>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import RecordDialog from '@/components/ui/RecordDialog.vue'
import TextField from '@/components/ui/TextField.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import MarkerDialog from '@/components/domain/triggers/MarkerDialog.vue'
import { useRecordForm } from '@/composables/useRecordForm'
import { useRecords } from '@/composables/useRecords'

const records = useRecords({
  endpoint: 'triggers/definitions',
  columns: {
    name: item => item.name,
    trigger_character: item => item.trigger_character
  }
})
const { items, list, loadData } = records

const adding = ref(false)
const { crud, form, openItem, save } = useRecordForm({
  endpoint: 'triggers/definitions',
  empty: () => ({ name: '', trigger_character: '' }),
  fromItem: ({ name, trigger_character }) => ({ name, trigger_character }),
  required: ['name', 'trigger_character'],
  onSaved: loadData
})
</script>
