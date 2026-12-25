<template>
  <div class="builder-page">
    <p v-if="loading" class="loading-state">{{ $t('common.loading') }}</p>
    <div v-else-if="!recipe" class="card empty-state">{{ $t('builder.not_found') }}</div>
    <template v-else>
      <div class="page-header">
        <div class="builder-head">
          <router-link to="/sessions/analysis/builder" class="back-link"><AppIcon name="arrowLeft" /> {{ $t('builder.back') }}</router-link>
          <input v-model="name" class="form-control builder-name" maxlength="200" :aria-label="$t('builder.name_label')"
                 data-testid="builder-title" />
        </div>
        <div class="header-actions">
          <span class="save-state" :class="`state-${saveState}`" role="status" data-tour="builder-saved" data-testid="builder-save-state">
            {{ $t(`builder.save_${saveState}`) }}
          </span>
          <button type="button" class="btn-secondary" :disabled="!finalTable" data-tour="builder-csv" data-testid="builder-csv" @click="downloadCsv">
            <AppIcon name="download" /> {{ $t('builder.download_csv') }}
          </button>
          <button type="button" class="btn-secondary" :disabled="!finalTable || reporting" :title="$t('builder.report.hint')"
                  data-tour="builder-report" data-testid="builder-report" @click="downloadReport">
            <AppIcon name="file" /> {{ $t('builder.report.download') }}
          </button>
        </div>
      </div>

      <div v-if="!recipe.mine" class="info-box" role="note" data-testid="builder-readonly">
        {{ $t('builder.readonly', { name: recipe.created_by_name || '-' }) }}
        <button type="button" class="btn-primary btn-sm" @click="saveCopy">{{ $t('builder.save_copy') }}</button>
      </div>

      <details class="builder-notes">
        <summary>{{ $t('builder.description_label') }}</summary>
        <textarea v-model="description" class="form-control" rows="2" :aria-label="$t('builder.description_label')"></textarea>
      </details>

      <ol class="builder-steps">
        <BuilderBlock v-for="(step, index) in steps" :key="step.id" :step="step" :index="index" :isLast="index === steps.length - 1"
                      @move="by => moveStep(index, by)" @remove="removeStep(index)" />
      </ol>

      <div class="builder-add">
        <button type="button" class="btn-secondary" :disabled="steps.length >= MAX_STEPS" data-tour="builder-add" data-testid="builder-add"
                aria-haspopup="dialog" @click="paletteOpen = true">
          <AppIcon name="plus" /> {{ $t('builder.add_block') }}
        </button>
      </div>
      <BuilderPalette :isOpen="paletteOpen" @close="paletteOpen = false" @add="addStep" />
    </template>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import BuilderBlock from '@/components/domain/analysis/BuilderBlock.vue'
import BuilderPalette from '@/components/domain/analysis/BuilderPalette.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { provideBuilder } from '@/composables/analysis/context'
import { useBuilderAddons } from '@/composables/analysis/useBuilderAddons'
import { useBuilderColumns } from '@/composables/analysis/useBuilderColumns'
import { useBuilderReport } from '@/composables/analysis/useBuilderReport'
import { useBuilderSaving } from '@/composables/analysis/useBuilderSaving'
import { useBuilderSource } from '@/composables/analysis/useBuilderSource'
import { useBuilderTexts } from '@/composables/analysis/useBuilderTexts'
import { useSecondTables } from '@/composables/analysis/useSecondTables'
import { useStudyLists } from '@/composables/analysis/useStudyLists'
import { useBands } from '@/composables/signals/useBands'
import api, { reportApiError } from '@/services/api'
import { readAddonChart } from '@/utils/addons/addonResults'
import { MAX_STEPS, lastTable, newStep, runSteps, withIds } from '@/utils/analysis'
import { tableToCsv } from '@/utils/files/csv'
import { downloadText } from '@/utils/files/files'
import { listOf } from '@/utils/values'

const { t } = useI18n()
const route = useRoute()

const recipe = ref(null)
const loading = ref(true)
const name = ref('')
const description = ref('')
const steps = ref([])
const pictures = ref({})
const source = computed(() => steps.value[0] || {})

const texts = useBuilderTexts()
const bands = useBands()
const lists = useStudyLists()
const { saveState, loaded, keepPictures, saveCopy } = useBuilderSaving({ recipe, name, description, steps, pictures })
const addons = useBuilderAddons(source, keepPictures)
const data = useBuilderSource(source, texts.practice)
const second = useSecondTables({ recipe, source, runAddon: addons.runStep, texts })

const results = computed(() => runSteps(data.table.value, steps.value, { addon: addons.runStep, join: second.runJoin, label: texts.columnLabel }))
const finalTable = computed(() => lastTable(results.value))
const columns = useBuilderColumns(results, texts.columnLabel)

const titleOf = (step) => (step.type === 'addon' && addons.addonOf(step)?.name) || t(`builder.blocks.${step.type}.title`)
const descriptionOf = (step) => (step.type === 'addon' && addons.addonOf(step)?.description) || t(`builder.blocks.${step.type}.desc`)

const sourceChart = computed(() => (
  source.value.kind === 'addon' && source.value.data && source.value.chart ? readAddonChart(source.value.chart).chart || null : null))
const addonChartOf = (index) => (index === 0 ? sourceChart.value : results.value[index]?.addonChart || null)
const picturesOf = (index) => {
  if (index > 0) return results.value[index]?.pictures || []
  return ['recording', 'addon'].includes(source.value.kind) && source.value.data ? pictures.value[source.value.id] || [] : []
}
const warningsOf = (index) => (index === 0 ? data.warnings.value : results.value[index]?.warnings || [])

const builder = {
  name, description, steps, source, results, finalTable, texts, bands, lists, addons, data, second, columns, keepPictures,
  titleOf, descriptionOf, addonChartOf, picturesOf, warningsOf
}
provideBuilder(builder)
const { reporting, downloadReport } = useBuilderReport(builder)

const paletteOpen = ref(false)
const addStep = async (type, settings = {}) => {
  if (steps.value.length >= MAX_STEPS) return
  steps.value.push({ ...newStep(type), ...settings })
  paletteOpen.value = false
  await nextTick()
  document.querySelector(`[data-testid="builder-step-${steps.value.length - 1}"]`)?.scrollIntoView?.({ block: 'center', behavior: 'smooth' })
}
const moveStep = (index, by) => {
  const target = index + by
  if (target < 1 || target >= steps.value.length) return
  const moved = [...steps.value]
  ;[moved[index], moved[target]] = [moved[target], moved[index]]
  steps.value = moved
}
const removeStep = (index) => { if (index > 0) steps.value.splice(index, 1) }

const downloadCsv = () => {
  if (!finalTable.value) return
  const stem = (name.value || t('builder.csv_name')).replace(/[^\p{L}\p{N}_-]+/gu, '_').slice(0, 60) || 'analysis'
  downloadText(tableToCsv(finalTable.value, texts.columnLabel), `${stem}.csv`, 'text/csv')
}

const stepsOf = ({ steps: stored, event }) => {
  const known = withIds(stored).map(step => ({ ...newStep(step.type), ...step }))
  const all = known[0]?.type === 'source' ? known : [newStep('source'), ...known.filter(step => step.type !== 'source')]
  if (event && !all[0].event) all[0].event = String(event)
  return all
}

const load = async (id) => {
  loading.value = true
  recipe.value = null
  bands.loadBands()
  try {
    const [stored, events, groups, phases, allAddons] = (await Promise.all([
      api.get(`analysis/recipes/${id}/`), api.get('events/'), api.get('event-management/groups/'), api.get('page-groups/'),
      api.get('analysis/addons/')
    ])).map(response => response.data)
    addons.addons.value = listOf(allAddons)
    lists.set(events, groups, phases)
    recipe.value = stored
    pictures.value = stored.pictures || {}
    name.value = stored.name
    description.value = stored.description || ''
    steps.value = stepsOf(stored)
    addons.chooseExample()
    loaded()
    data.load()
  } catch (error) {
    if (error?.response?.status !== 404) reportApiError(error)
  } finally {
    loading.value = false
  }
}

const needsOthers = computed(() => steps.value.some(step => step.type === 'join' && step.kind === 'analysis'))
watch(needsOthers, (wanted) => { if (wanted) second.loadOthers() })
watch(() => route.params.id, (id) => { if (id) load(id) })
onMounted(() => load(route.params.id))
</script>

<style scoped>
.builder-head { display: flex; flex-direction: column; gap: var(--space-1); flex: 1 1 20rem; min-width: 0; }
.back-link { font-size: var(--fs-sm); }
.builder-name { font-size: var(--fs-xl); font-weight: var(--fw-semibold); max-width: 36rem; }
.header-actions { display: flex; gap: var(--space-2); align-items: center; flex-wrap: wrap; }
.save-state { font-size: var(--fs-sm); color: var(--text-muted); }
.save-state.state-failed { color: var(--danger-text); }
.save-state.state-saved { color: var(--success-text); }
.info-box { display: flex; gap: var(--space-3); align-items: center; flex-wrap: wrap; padding: var(--space-3); border: 1px solid var(--accent-border);
  background: var(--accent-subtle); border-radius: var(--radius); margin-bottom: var(--space-3); }
.builder-notes { margin-bottom: var(--space-3); }
.builder-notes summary { cursor: pointer; color: var(--text-muted); }
.builder-notes textarea { margin-top: var(--space-2); }
.builder-steps { list-style: none; padding: 0; margin: 0; display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--space-3); }
.builder-add { margin-top: var(--space-4); }
</style>
