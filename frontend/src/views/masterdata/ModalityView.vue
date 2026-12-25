<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.modalities')" @add="openNew" />
    <p class="page-lead">{{ $t('views.biosignal.modalities_hint') }}</p>

    <RecordTable :records="records" @edit="openItem">
      <template #columns>
        <SortHeader class="col-25" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader class="col-15" :list="list" column="identifier" :title="$t('views.biosignal.identifier')" />
        <SortHeader v-if="list.has('unit')" class="col-10" :list="list" column="unit" :title="$t('views.biosignal.unit')" />
        <SortHeader v-if="list.has('description')" class="col-30" :list="list" column="description" :title="$t('common.description')" />
        <SortHeader class="col-10" :list="list" column="recordings" :title="$t('views.biosignal.recordings')" />
      </template>
      <template #cells="{ item }">
        <td>
          <RowName :name="item.name" @open="openItem(item)" />
          <small v-if="shownAs(item)" class="shown-as" :title="$t('views.models.shown_as_hint')">
            {{ $t('views.models.shown_as', { name: shownAs(item) }) }}
          </small>
        </td>
        <td><code>{{ item.identifier }}</code></td>
        <td v-if="list.has('unit')">{{ item.unit || '-' }}</td>
        <td v-if="list.has('description')">{{ descriptionOf(item) || '-' }}</td>
        <td>{{ item.stream_count || 0 }}</td>
      </template>
    </RecordTable>

    <RecordDialog :crud="crud" @save="save">
      <div class="form-row">
        <TextField id="modality-name" v-model="form.name" class="flex-1" :label="$t('common.name')" required :error="crud.fieldErrors.value.name" />
        <TextField id="modality-identifier" v-model="form.identifier" class="flex-1" :label="$t('views.biosignal.identifier')" required
                   maxlength="30" :placeholder="$t('views.biosignal.identifier_placeholder')" :error="crud.fieldErrors.value.identifier" />
        <TextField id="modality-unit" v-model="form.unit" class="flex-1" :label="$t('views.biosignal.unit')" maxlength="30"
                   :placeholder="$t('views.biosignal.unit_placeholder')" :error="crud.fieldErrors.value.unit" />
      </div>
      <p v-if="editedRecordings > 0" class="form-hint">{{ $t('views.biosignal.unit_change_hint') }}</p>
      <TextField id="modality-description" v-model="form.description" rows="3" :label="$t('common.description')" />
    </RecordDialog>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import RecordDialog from '@/components/ui/RecordDialog.vue'
import TextField from '@/components/ui/TextField.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import { useRecordForm } from '@/composables/useRecordForm'
import { useRecords } from '@/composables/useRecords'
import { modalityName } from '@/utils/signals/modalities'
import { standardDescription } from '@/utils/ui/standardTexts'

const { t } = useI18n()

const shownAs = (item) => {
  const shown = modalityName(item.name, t)
  return shown === item.name ? '' : shown
}
const descriptionOf = (item) => standardDescription('modalities', item.identifier, item.description, t)

const records = useRecords({
  endpoint: 'modalities',
  columns: {
    name: item => [item.name, shownAs(item)].filter(Boolean),
    identifier: item => item.identifier,
    unit: item => item.unit,
    description: descriptionOf,
    recordings: item => item.stream_count || 0
  }
})
const { items, list, loadData } = records

const { crud, form, openNew, openItem, save } = useRecordForm({
  endpoint: 'modalities',
  empty: () => ({ name: '', identifier: '', unit: '', description: '' }),
  fromItem: ({ name, identifier, unit, description }) => ({ name, identifier, unit: unit || '', description: description || '' }),
  required: ['name', 'identifier'],
  onSaved: loadData
})
const editedRecordings = computed(() => items.value.find(item => item.id === crud.editingId.value)?.stream_count || 0)
</script>

<style scoped>
.shown-as { display: block; color: var(--text-muted); font-size: var(--fs-sm); font-weight: normal; }
.form-hint { color: var(--text-muted); font-size: var(--fs-sm); margin: 0 0 var(--space-3); }
</style>
