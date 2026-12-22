<template>
  <div class="component-manager">
    <CrudHeader :title="$t('nav.components')" @add="target = { component: null }">
      <TemplatePicker place="components" @added="loadData" />
    </CrudHeader>

    <ListBar :list="list" />
    <div class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th v-if="crud.showIdColumn.value" class="id-column">{{ $t('common.id') }}</th>
            <SortHeader class="col-15" :list="list" column="name" :title="$t('common.name')" />
            <SortHeader v-if="list.has('category')" class="col-15" :list="list" column="category" :title="$t('master_data.category')" />
            <SortHeader class="col-15" :list="list" column="type" :title="$t('views.components.type')" />
            <SortHeader v-if="list.has('description')" class="col-25" :list="list" column="description" :title="$t('common.description')" />
            <SortHeader class="col-10" :list="list" column="uses" :title="$t('views.components.uses')" />
            <SortHeader v-if="showCreator" class="col-15" :list="list" column="creator" :title="$t('common.creator')" />
            <th class="actions-column">{{ $t('actions.actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in list.rows.value" :key="item.id">
            <td v-if="crud.showIdColumn.value" class="id-column">{{ item.id }}</td>
            <td><RowName :name="item.name" @open="target = { component: item }" /></td>
            <td v-if="list.has('category')"><span v-if="item.category" class="badge category-badge">{{ getCategoryName(item.category) }}</span><span v-else class="text-faint">-</span></td>
            <td><span class="badge secondary-badge">{{ getTypeName(item.component_type) }}</span></td>
            <td v-if="list.has('description')">{{ item.description || '-' }}</td>
            <td>{{ usesOf(item.id) || $t('views.components.unused') }}</td>
            <td v-if="showCreator">{{ item.creator || '-' }}</td>
            <td class="actions-cell">
              <TableActionButtons :item="item" show-copy show-preview @preview="previewTarget = { kind: 'component', id: item.id, name: item.name }" @edit="target = { component: item }" @copy="copyRecord(item)" @delete="confirmAndDelete(item.id)" />
            </td>
          </tr>
          <ListEnd :list="list" />
        </tbody>
      </table>
    </div>

    <ComponentDialog v-if="target" :component="target.component" :types="loadedTypes" :uses="target.component ? usesOf(target.component.id) : 0" @close="target = null" @saved="saved" />
    <RunnerPreview v-if="previewTarget" :target="previewTarget" @close="previewTarget = null" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import ComponentDialog from '@/components/domain/event/ComponentDialog.vue'
import RunnerPreview from '@/components/domain/runner/RunnerPreview.vue'
import TemplatePicker from '@/components/domain/TemplatePicker.vue'
import ListBar from '@/components/table/ListBar.vue'
import ListEnd from '@/components/table/ListEnd.vue'
import RowName from '@/components/table/RowName.vue'
import SortHeader from '@/components/table/SortHeader.vue'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import CrudHeader from '@/components/ui/CrudHeader.vue'
import api, { reportApiError } from '@/services/api'
import { useCopy } from '@/composables/useCopy'
import { useCrud } from '@/composables/useCrud'
import { useGlobalModal } from '@/composables/useGlobalModal'
import { useList } from '@/composables/useList'
import { componentTypeName } from '@/utils/componentTypes'
import { hasSeveralCreators } from '@/utils/creators'

const { t } = useI18n()
const crud = useCrud()
const { requireConfirmation } = useGlobalModal()

const items = ref([])
const categories = ref([])
const loadedTypes = ref([])
const pages = ref([])
const target = ref(null)
const previewTarget = ref(null)

const showCreator = computed(() => hasSeveralCreators(items.value))
const getTypeName = (id) => {
  const type = loadedTypes.value.find(entry => entry.id === id)
  return type ? componentTypeName(type, t) : id
}
const getCategoryName = (id) => categories.value.find(entry => entry.id === id)?.name || '-'
const usesOf = (id) => pages.value.filter(page => (page.components || []).includes(id)).length

const list = useList(items, {
  columns: {
    name: item => item.name,
    category: item => item.category ? getCategoryName(item.category) : null,
    type: item => getTypeName(item.component_type),
    description: item => item.description,
    uses: item => usesOf(item.id),
    creator: item => item.creator
  },
  facets: { type: 'views.components.type', category: 'master_data.category' }
})

const loadData = async () => {
  try {
    const [components, cats, types, allPages] = await Promise.all([
      api.get('components/'), api.get('category/component/'), api.get('component-types/'), api.get('pages/')
    ])
    items.value = components.data
    categories.value = cats.data
    loadedTypes.value = types.data
    pages.value = allPages.data
  } catch (error) { reportApiError(error) }
}

const saved = () => {
  target.value = null
  loadData()
}

const confirmAndDelete = (id) => {
  requireConfirmation(async () => {
    try {
      await api.delete(`components/${id}/`)
      loadData()
    } catch (error) { reportApiError(error) }
  }, { previewUrl: `components/${id}/delete-preview/` })
}

const { copyRecord } = useCopy('components', loadData)

onMounted(loadData)
</script>
