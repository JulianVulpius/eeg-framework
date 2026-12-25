<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.eeg_channels')" @add="openNew">
      <MetadataHeaderActions :meta="records.meta" />
    </CrudHeader>
    <p class="page-lead" data-testid="masterdata-hint">{{ $t('masterdata_hints.eeg_channels') }}</p>

    <RecordTable :records="records" @edit="openItem">
      <template #columns>
        <SortHeader class="col-70" :list="records.list" column="name" :title="$t('common.name')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.name" @open="openItem(item)" /></td>
      </template>
    </RecordTable>

    <RecordDialog :crud="crud" @save="save">
      <TextField v-model="form.name" :label="$t('common.name')" required :error="crud.fieldErrors.value.name" />
    </RecordDialog>
  </div>
</template>

<script setup>
import CrudHeader from '@/components/ui/CrudHeader.vue'
import RecordDialog from '@/components/ui/RecordDialog.vue'
import TextField from '@/components/ui/TextField.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import MetadataHeaderActions from '@/components/domain/metadata/MetadataHeaderActions.vue'
import { useRecordForm } from '@/composables/useRecordForm'
import { useRecords } from '@/composables/useRecords'

const records = useRecords({
  endpoint: 'eeg-channels',
  metadata: 'eegchannel',
  columns: { name: item => item.name }
})

const { crud, form, openNew, openItem, save } = useRecordForm({
  endpoint: 'eeg-channels',
  empty: () => ({ name: '' }),
  fromItem: ({ name }) => ({ name }),
  toPayload: ({ name }) => ({ name: name.trim() }),
  onSaved: records.loadData
})
</script>
