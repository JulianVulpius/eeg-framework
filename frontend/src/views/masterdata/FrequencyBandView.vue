<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.frequency_bands')" @add="openNew">
      <MetadataHeaderActions :meta="records.meta" />
    </CrudHeader>

    <p class="page-lead" data-testid="masterdata-hint">{{ $t('masterdata_hints.frequency_bands') }}</p>
    <p class="page-lead bands-state" :class="{ on: lab.custom.value }" role="status" data-testid="bands-state">
      <strong>{{ $t(`masterdata_hints.${labState}`) }}</strong>
      <template v-if="lab.custom.value"> {{ lab.bands.value.map(lab.labelWithRange).join(' · ') }}.</template>
      <template v-if="lab.wanted.value && lab.leftOut.value.length">
        {{ $t('masterdata_hints.bands_left_out', { names: lab.leftOut.value.join(', ') }) }}
      </template>
    </p>
    <SettingSwitch field="bands_from_masterdata" @changed="loadBandsInUse" />

    <RecordTable :records="records" @edit="openItem">
      <template #columns>
        <SortHeader class="col-25" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader class="col-20" :list="list" column="low_hz" :title="$t('master_data.low_hz')" />
        <SortHeader class="col-20" :list="list" column="high_hz" :title="$t('master_data.high_hz')" />
        <SortHeader v-if="list.has('description')" class="col-25" :list="list" column="description" :title="$t('common.description')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.name" @open="openItem(item)" /></td>
        <td><span class="badge badge-neutral">{{ shownNumber(item.low_hz) }}</span></td>
        <td><span class="badge badge-neutral">{{ shownNumber(item.high_hz) }}</span></td>
        <td v-if="list.has('description')">{{ item.description || '-' }}</td>
      </template>
    </RecordTable>

    <RecordDialog :crud="crud" @save="save">
      <TextField v-model="form.name" :label="$t('common.name')" required :error="crud.fieldErrors.value.name" />
      <div class="form-group flex-gap-10">
        <div v-for="limit in ['low_hz', 'high_hz']" :key="limit" class="flex-1">
          <label :for="`band-${limit}`">{{ $t(`master_data.${limit}`) }} *</label>
          <NumberInput :id="`band-${limit}`" v-model="form[limit]" :min="0" :class="{ 'input-invalid': crud.fieldErrors.value[limit] }" />
          <BaseInputError :message="crud.fieldErrors.value[limit]" />
        </div>
      </div>
      <TextField v-model="form.description" rows="4" :label="$t('common.description')" :error="crud.fieldErrors.value.description" />
    </RecordDialog>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import RecordDialog from '@/components/ui/RecordDialog.vue'
import TextField from '@/components/ui/TextField.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import MetadataHeaderActions from '@/components/domain/forms/MetadataHeaderActions.vue'
import SettingSwitch from '@/components/domain/admin/SettingSwitch.vue'
import { useBands } from '@/composables/signals/useBands'
import { useRecordForm } from '@/composables/useRecordForm'
import { useRecords } from '@/composables/useRecords'
import { shownNumber } from '@/utils/numberText'

const lab = useBands()
const loadBandsInUse = () => lab.loadBands('frequency-bands/in-use/')
const labState = computed(() => {
  if (lab.custom.value) return 'bands_on'
  return lab.wanted.value ? 'bands_none' : 'bands_off'
})

const records = useRecords({
  endpoint: 'frequency-bands',
  metadata: 'frequencyband',
  columns: {
    name: item => item.name,
    low_hz: item => Number(item.low_hz),
    high_hz: item => Number(item.high_hz),
    description: item => item.description
  },
  sort: 'low_hz',
  onLoaded: loadBandsInUse
})
const { list, loadData } = records

const { crud, form, openNew, openItem, save } = useRecordForm({
  endpoint: 'frequency-bands',
  empty: () => ({ name: '', description: '', low_hz: 0, high_hz: 0 }),
  fromItem: item => ({ ...item }),
  required: ['name', 'low_hz', 'high_hz'],
  onSaved: loadData
})
</script>

<style scoped>
.bands-state { border-left: 3px solid var(--border); padding-left: var(--space-3); }
.bands-state.on { border-left-color: var(--accent); }
</style>
