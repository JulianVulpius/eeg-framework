<template>
  <div class="component-manager">
    <CrudHeader :title="$t('nav.components')" @add="dialog = { component: null }">
      <TemplatePicker place="components" @added="loadData" />
    </CrudHeader>

    <RecordTable :records="records" :actions="{ showCopy: true, showPreview: true }" @edit="edit" @copy="copyRecord" @preview="preview">
      <template #columns>
        <SortHeader class="col-15" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader v-if="list.has('category')" class="col-15" :list="list" column="category" :title="$t('master_data.category')" />
        <SortHeader class="col-15" :list="list" column="type" :title="$t('views.components.type')" />
        <SortHeader v-if="list.has('description')" class="col-25" :list="list" column="description" :title="$t('common.description')" />
        <SortHeader class="col-10" :list="list" column="uses" :title="$t('views.components.uses')" />
        <SortHeader v-if="showCreator" class="col-15" :list="list" column="creator" :title="$t('common.creator')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.name" @open="edit(item)" /></td>
        <td v-if="list.has('category')"><CategoryBadge :name="categoryName(item)" /></td>
        <td><span class="badge badge-neutral">{{ typeName(item) }}</span></td>
        <td v-if="list.has('description')">{{ item.description || '-' }}</td>
        <td>{{ usesOf(item) || $t('views.components.unused') }}</td>
        <td v-if="showCreator">{{ item.creator || '-' }}</td>
      </template>
    </RecordTable>

    <ComponentDialog v-if="dialog" :component="dialog.component" :types="types" :uses="usesOf(dialog.component)" @close="dialog = null"
                     @saved="dialog = null; loadData()" />
    <RunnerPreview v-if="previewed" :target="previewed" @close="previewed = null" />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import CategoryBadge from '@/components/table/CategoryBadge.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TemplatePicker from '@/components/domain/studies/TemplatePicker.vue'
import ComponentDialog from '@/components/domain/studies/ComponentDialog.vue'
import RunnerPreview from '@/components/domain/runner/RunnerPreview.vue'
import { useCopy } from '@/composables/useCopy'
import { useRecords } from '@/composables/useRecords'
import { componentTypeName } from '@/utils/studies/componentTypes'
import { nameById } from '@/utils/ui/recordNames'

const { t } = useI18n()

const records = useRecords({
  endpoint: 'components',
  related: { categories: 'category/component', types: 'component-types', pages: 'pages' },
  columns: {
    name: item => item.name,
    category: item => categoryName(item),
    type: item => typeName(item),
    description: item => item.description,
    uses: item => usesOf(item),
    creator: item => item.creator
  },
  facets: { type: 'views.components.type', category: 'master_data.category' }
})
const { categories, types, pages, list, showCreator, loadData } = records

const categoryName = (item) => item.category && nameById(categories.value, item.category)
const typeName = (item) => {
  const type = types.value.find(entry => entry.id === item.component_type)
  return type ? componentTypeName(type, t) : item.component_type
}
const usesOf = (item) => pages.value.filter(page => page.components?.includes(item?.id)).length

const dialog = ref(null)
const edit = (component) => { dialog.value = { component } }
const previewed = ref(null)
const preview = ({ id, name }) => { previewed.value = { kind: 'component', id, name } }
const { copyRecord } = useCopy('components', loadData)
</script>
