<template>
  <div class="page-manager">
    <CrudHeader :title="$t('nav.pages')" @add="adding = true" />

    <RecordTable :records="records" :actions="{ showCopy: true, showPreview: true, showBuild: true, showEdit: false }"
                 @build="build" @copy="copyRecord" @preview="preview">
      <template #columns>
        <SortHeader class="col-20" :list="list" column="name" :title="$t('common.name')" />
        <SortHeader v-if="list.has('category')" class="col-15" :list="list" column="category" :title="$t('master_data.category')" />
        <SortHeader class="col-15" :list="list" column="scope" :title="$t('views.pages.scope')" />
        <SortHeader v-if="list.has('description')" class="col-20" :list="list" column="description" :title="$t('common.description')" />
        <SortHeader v-if="showCreator" class="col-15" :list="list" column="creator" :title="$t('common.creator')" />
      </template>
      <template #cells="{ item }">
        <td><RowName :name="item.name" level="view" :title="$t('flow.action_page')" @open="build(item)" /></td>
        <td v-if="list.has('category')"><CategoryBadge :name="categoryName(item)" /></td>
        <td><span class="badge badge-neutral">{{ scopeLabel(item) }}</span></td>
        <td v-if="list.has('description')">{{ item.description || '-' }}</td>
        <td v-if="showCreator">{{ item.creator || '-' }}</td>
      </template>
    </RecordTable>

    <PageDialog v-if="adding" @close="adding = false" @saved="build" />
    <RunnerPreview v-if="previewed" :target="previewed" @close="previewed = null" />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import CategoryBadge from '@/components/table/CategoryBadge.vue'
import RecordTable from '@/components/table/RecordTable.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import PageDialog from '@/components/domain/studies/PageDialog.vue'
import RunnerPreview from '@/components/domain/runner/RunnerPreview.vue'
import { useCopy } from '@/composables/useCopy'
import { useRecords } from '@/composables/useRecords'
import { nameById } from '@/utils/ui/recordNames'

const { t } = useI18n()
const router = useRouter()

const records = useRecords({
  endpoint: 'pages',
  related: { categories: 'category/page' },
  columns: {
    name: item => item.name,
    category: item => categoryName(item),
    scope: item => scopeLabel(item),
    description: item => item.description,
    creator: item => item.creator
  },
  facets: { category: 'master_data.category' }
})
const { categories, list, showCreator, loadData } = records

const categoryName = (item) => item.category && nameById(categories.value, item.category)
const scopeLabel = (item) => t(`views.pages.scope_${String(item.scope || 'ALL').toLowerCase()}`)

const adding = ref(false)
const build = (page) => router.push(`/events/pages/${page.id}`)
const previewed = ref(null)
const preview = ({ id, name }) => { previewed.value = { kind: 'page', id, name } }
const { copyRecord } = useCopy('pages', loadData)
</script>
