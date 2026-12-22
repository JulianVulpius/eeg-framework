<template>
  <div class="page-manager">
    <CrudHeader :title="$t('nav.pages')" @add="adding = true" />

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader class="col-20" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader v-if="list.has('category')" class="col-15" :list="list" column="category" :title="$t('master_data.category')" />
            <SortHeader class="col-15" :list="list" column="scope" :title="$t('views.pages.scope')" />
            <SortHeader v-if="list.has('description')" class="col-20" :list="list" column="description" :title="$t('common.description')" />
            <SortHeader v-if="showCreator" class="col-15" :list="list" column="creator" :title="$t('common.creator')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in list.rows.value" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><RowName :name="item.name" level="view" :title="$t('flow.action_page')" @open="build(item.id)" /></td>
            <td v-if="list.has('category')"><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            <td><span class="badge secondary-badge">{{ getScopeLabel(item.scope) }}</span></td>
            <td v-if="list.has('description')">{{ item.description || '-' }}</td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons :item="item" show-copy show-preview show-build :show-edit="false" @build="build(item.id)" @preview="previewTarget = { kind: 'page', id: item.id, name: item.name }" @copy="copyRecord(item)" @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
          <ListEnd :list="list" />
        </tbody>
      </table>
    </div>

    <PageDialog v-if="adding" @close="adding = false" @saved="page => build(page.id)" />
    <RunnerPreview v-if="previewTarget" :target="previewTarget" @close="previewTarget = null" />
  </div>
</template>

<script setup>
import { hasSeveralCreators } from '@/utils/creators'
import { ref, onMounted, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import api, { reportApiError } from '@/services/api'
import { useCopy } from '@/composables/useCopy'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'

import CrudHeader from '@/components/ui/CrudHeader.vue'

import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import { useList } from '@/composables/useList'
import PageDialog from '@/components/domain/event/PageDialog.vue'
import RunnerPreview from '@/components/domain/runner/RunnerPreview.vue'

const { t } = useI18n()
const crud = useCrud()
const previewTarget = ref(null)
const { requireConfirmation } = useGlobalModal()

const items = ref([])
const showCreator = computed(() => hasSeveralCreators(items.value))
const categories = ref([])
const adding = ref(false)
const router = useRouter()
const build = (id) => router.push(`/events/pages/${id}`)
const getScopeLabel = (scope) => t(`views.pages.scope_${String(scope || 'ALL').toLowerCase()}`)

const list = useList(items, {
  columns: {
    name: item => item.name,
    category: item => item.category ? getCategoryName(item.category) : null,
    scope: item => getScopeLabel(item.scope),
    description: item => item.description,
    creator: item => item.creator
  },
  facets: { category: 'master_data.category' }
})

const getCategoryName = (id) => {
  const cat = categories.value.find(c => c.id === id)
  return cat ? cat.name : '-'
}

const loadData = async () => {
  try {
    const [pages, cats] = await Promise.all([api.get('pages/'), api.get('category/page/')])
    items.value = pages.data
    categories.value = cats.data
  } catch (error) { reportApiError(error) }
}

const confirmAndDelete = (id) => {
  requireConfirmation(async () => {
    try { 
      await api.delete(`pages/${id}/`)
      loadData() 
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `pages/${id}/delete-preview/` })
}

const { copyRecord } = useCopy('pages', loadData)

onMounted(loadData)
</script>