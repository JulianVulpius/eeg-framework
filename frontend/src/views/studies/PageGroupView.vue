<template>
  <div class="page-group-manager">
    <CrudHeader :title="$t('nav.page_groups')" @add="openNew">
      <TemplatePicker place="appointments" @added="loadData" />
    </CrudHeader>

    <RecordTable :records="records" :actions="{ showCopy: true, showPreview: true, showBuild: true, showEdit: false }"
                 @build="build" @copy="copyRecord" @preview="preview">
      <template #columns>
        <SortHeader class="col-20" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader v-if="list.has('category')" class="col-20" :list="list" column="category" :title="$t('master_data.category')" />
        <SortHeader v-if="list.has('description')" class="col-25" :list="list" column="description" :title="$t('common.description')" />
        <SortHeader v-if="showCreator" class="col-20" :list="list" column="creator" :title="$t('common.creator')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.name" level="view" :title="$t('flow.action')" @open="build(item)" /></td>
        <td v-if="list.has('category')"><CategoryBadge :name="categoryName(item)" /></td>
        <td v-if="list.has('description')">{{ item.description || '-' }}</td>
        <td v-if="showCreator">{{ item.creator || '-' }}</td>
      </template>
    </RecordTable>

    <RecordDialog :crud="crud" testid="appointment" :saveLabel="$t('flow.create_and_build')" @save="save">
      <TextField id="appointment-name" v-model="form.name" :label="$t('common.name')" required maxlength="120" :error="crud.fieldErrors.value.name" />
      <div class="form-group">
        <label>{{ $t('master_data.category') }}</label>
        <BaseSearchSelect v-model="form.category" category="page-group" :options="categories" :placeholder="$t('views.events.select_category')"
                          :nullLabel="$t('master_data.none')" :error="crud.fieldErrors.value.category" />
      </div>
    </RecordDialog>
    <RunnerPreview v-if="previewed" :target="previewed" @close="previewed = null" />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import RecordDialog from '@/components/ui/RecordDialog.vue'
import TextField from '@/components/ui/TextField.vue'
import CategoryBadge from '@/components/table/CategoryBadge.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TemplatePicker from '@/components/domain/studies/TemplatePicker.vue'
import RunnerPreview from '@/components/domain/runner/RunnerPreview.vue'
import { useCopy } from '@/composables/useCopy'
import { useRecordForm } from '@/composables/useRecordForm'
import { useRecords } from '@/composables/useRecords'
import { nameById } from '@/utils/ui/recordNames'

const router = useRouter()

const records = useRecords({
  endpoint: 'page-groups',
  related: { categories: 'category/page-group' },
  columns: {
    name: item => item.name,
    category: item => categoryName(item),
    description: item => item.description,
    creator: item => item.creator
  },
  facets: { category: 'master_data.category' }
})
const { categories, list, showCreator, loadData } = records
const categoryName = (item) => item.category && nameById(categories.value, item.category)

const build = (appointment) => router.push(`/events/page-groups/${appointment.id}`)
const { crud, form, openNew, save } = useRecordForm({
  endpoint: 'page-groups',
  empty: () => ({ name: '', category: null, description: '', pages: [] }),
  onSaved: build
})

const previewed = ref(null)
const preview = ({ id, name }) => { previewed.value = { kind: 'page_group', id, name } }
const { copyRecord } = useCopy('page-groups', loadData)
</script>
