<template>
  <div class="category-manager">
    <CrudHeader :title="$t('nav.playlists')" @add="openNew">
      <MetadataHeaderActions :meta="records.meta" />
    </CrudHeader>

    <RecordTable :records="records" @edit="openItem">
      <template #columns>
        <SortHeader class="col-20" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader v-if="list.has('category')" class="col-15" :list="list" column="category" :title="$t('master_data.category')" />
        <SortHeader v-if="list.has('description')" class="col-20" :list="list" column="description" :title="$t('common.description')" />
        <SortHeader class="col-15" :list="list" column="items" :title="$t('views.playlist.items_column')" />
        <SortHeader v-if="showCreator" class="col-15" :list="list" column="creator" :title="$t('common.creator')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.name" @open="openItem(item)" /></td>
        <td v-if="list.has('category')"><CategoryBadge :name="categoryName(item)" /></td>
        <td v-if="list.has('description')">{{ item.description || '-' }}</td>
        <td>
          {{ $t('views.playlist.items_count', { count: (item.stimuli || []).length }) }}
          <small class="text-muted d-block">{{ durationOf(item) }}</small>
        </td>
        <td v-if="showCreator">{{ item.creator || '-' }}</td>
      </template>
    </RecordTable>

    <RecordDialog :crud="crud" wide @save="save">
      <div class="form-row">
        <TextField v-model="form.name" :label="$t('common.name')" required :error="crud.fieldErrors.value.name" />
        <div class="form-group">
          <label>{{ $t('master_data.category') }}</label>
          <BaseSearchSelect v-model="form.category" category="playlist" :options="categories" :nullLabel="$t('master_data.none')"
                            :error="crud.fieldErrors.value.category" />
        </div>
      </div>
      <TextField v-model="form.description" rows="3" class="mb-15" :label="$t('common.description')" :placeholder="$t('modal.desc_placeholder')" />
      <div class="form-group">
        <label>{{ $t('views.playlist.assigned_label') }} *</label>
        <PlaylistShuffle v-model="form.stimuli" :availableItems="stimuli" :categories="stimulusCategories" boxHeight="550px" />
        <BaseInputError :message="crud.fieldErrors.value.stimuli" />
      </div>
    </RecordDialog>
  </div>
</template>

<script setup>
import { useI18n } from 'vue-i18n'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import RecordDialog from '@/components/ui/RecordDialog.vue'
import TextField from '@/components/ui/TextField.vue'
import CategoryBadge from '@/components/table/CategoryBadge.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import PlaylistShuffle from '@/components/domain/stimuli/PlaylistShuffle.vue'
import MetadataHeaderActions from '@/components/domain/forms/MetadataHeaderActions.vue'
import { useFormatters } from '@/composables/useFormatters'
import { useRecordForm } from '@/composables/useRecordForm'
import { useRecords } from '@/composables/useRecords'
import { nameById } from '@/utils/ui/recordNames'
import { isGiven } from '@/utils/values'

const { t } = useI18n()
const { formatDuration } = useFormatters()

const records = useRecords({
  endpoint: 'playlists',
  related: { stimuli: 'stimuli', stimulusCategories: 'category/stimulus', categories: 'category/playlist' },
  metadata: 'playlist',
  columns: {
    name: item => item.name,
    category: item => categoryName(item),
    description: item => item.description,
    items: item => (item.stimuli || []).length,
    creator: item => item.creator
  },
  facets: { category: 'master_data.category' }
})
const { stimuli, stimulusCategories, categories, list, showCreator, loadData } = records

const categoryName = (item) => item.category && nameById(categories.value, item.category)

const hasDuration = ({ duration }) => isGiven(duration)
const durationOf = (playlist) => {
  const entries = (playlist.stimuli || []).map(id => stimuli.value.find(stimulus => stimulus.id === id)).filter(Boolean)
  const timed = entries.filter(hasDuration)
  const total = formatDuration(timed.reduce((sum, stimulus) => sum + Number(stimulus.duration), 0))
  const untimed = entries.length - timed.length
  return untimed ? `${total} + ${t('views.playlist.untimed_count', { count: untimed })}` : total
}

const { crud, form, openNew, openItem, save } = useRecordForm({
  endpoint: 'playlists',
  empty: () => ({ name: '', category: null, description: '', stimuli: [] }),
  fromItem: ({ name, category, description, stimuli: chosen }) => ({
    name, category: category || null, description: description || '', stimuli: [...(chosen || [])]
  }),
  check: (playlist, errors) => {
    if (!playlist.stimuli.length) errors.stimuli = t('views.playlist.needs_stimulus')
  },
  onSaved: loadData
})
</script>
