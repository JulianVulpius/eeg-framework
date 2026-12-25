<template>
  <div class="category-manager">
    <CrudHeader :title="$t(titleKey)" @add="openNew">
      <MetadataHeaderActions :meta="records.meta" />
    </CrudHeader>
    <p class="page-lead" data-testid="masterdata-hint">{{ $t(hintKey) }}</p>

    <RecordTable :records="records" @edit="openItem">
      <template #columns>
        <SortHeader class="col-30" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader v-if="list.has('category')" class="col-20" :list="list" column="category" :title="$t('master_data.category')" />
        <SortHeader v-if="list.has('description')" class="col-35" :list="list" column="description" :title="$t('common.description')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.name" @open="openItem(item)" /></td>
        <td v-if="list.has('category')"><CategoryBadge :name="categoryName(item)" /></td>
        <td v-if="list.has('description')">{{ item.description || '-' }}</td>
      </template>
    </RecordTable>

    <RecordDialog :crud="crud" @save="save">
      <div class="form-row">
        <TextField v-model="form.name" class="flex-1" :label="$t('common.name')" required :error="crud.fieldErrors.value.name" />
        <div class="form-group flex-1">
          <label>{{ $t('master_data.category') }}</label>
          <BaseSearchSelect v-model="form.category" :category="entity" :options="categories" :nullLabel="$t('master_data.none')"
                            :error="crud.fieldErrors.value.category" />
        </div>
      </div>
      <TextField v-model="form.description" rows="3" :label="$t('common.description')" :error="crud.fieldErrors.value.description" />
    </RecordDialog>
  </div>
</template>

<script setup>
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import RecordDialog from '@/components/ui/RecordDialog.vue'
import TextField from '@/components/ui/TextField.vue'
import CategoryBadge from '@/components/table/CategoryBadge.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import MetadataHeaderActions from '@/components/domain/metadata/MetadataHeaderActions.vue'
import { useRecordForm } from '@/composables/useRecordForm'
import { useRecords } from '@/composables/useRecords'
import { nameById } from '@/utils/recordNames'

const props = defineProps({
  entity: { type: String, required: true },
  endpoint: { type: String, required: true },
  titleKey: { type: String, required: true },
  hintKey: { type: String, required: true }
})

const records = useRecords({
  endpoint: props.endpoint,
  related: { categories: `category/${props.entity}` },
  metadata: props.entity,
  columns: {
    name: item => item.name,
    category: item => categoryName(item),
    description: item => item.description
  },
  facets: { category: 'master_data.category' }
})
const { categories, list, loadData } = records
const categoryName = (item) => item.category && nameById(categories.value, item.category)

const { crud, form, openNew, openItem, save } = useRecordForm({
  endpoint: props.endpoint,
  empty: () => ({ name: '', category: null, description: '' }),
  fromItem: ({ name, category, description }) => ({ name, category: category || null, description: description || '' }),
  onSaved: loadData
})
</script>
