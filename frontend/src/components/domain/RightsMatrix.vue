<template>
  <div class="rights-matrix">
    <button type="button" class="btn-link explain" :aria-pressed="explained ? 'true' : 'false'" data-testid="rights-explain"
            @click="explained = !explained">
      <AppIcon name="info" :size="14" /> {{ $t(explained ? 'admin.explain_off' : 'admin.explain_on') }}
    </button>
    <table v-for="group in groups" :key="group.title" class="matrix" :data-matrix-group="group.key">
      <caption>{{ group.title }}</caption>
      <thead>
        <tr>
          <th scope="col">{{ $t('admin.area') }}</th>
          <th v-for="level in LEVELS" :key="level" scope="col" class="level-col">{{ $t(`auth.levels.${level}`) }}</th>
        </tr>
      </thead>
      <tbody>
        <template v-for="area in group.areas" :key="area">
          <tr :data-area="area">
            <th scope="row" class="area-cell">
              <span>{{ $t(`auth.areas.${areaKey(area)}`) }}</span>
              <template v-if="explained">
                <small class="area-desc">{{ $t(`${descPrefix}.${areaKey(area)}`) }}</small>
                <small v-if="impliedText(area)" class="implied">{{ impliedText(area) }}</small>
              </template>
              <label v-if="showOwn && OWN_AREAS.includes(area)" class="own-toggle">
                <input type="checkbox" :checked="modelValue[`${area}.own`]" :disabled="readOnly || ownForced(area)"
                       :data-own="area" @change="setOwn(area, $event.target.checked)" />
                {{ $t('admin.only_own') }}
              </label>
              <button v-if="showTabs && area === 'studies'" type="button" class="tabs-toggle"
                      :aria-expanded="tabsOpen" data-testid="rights-tabs-toggle" @click="tabsOpen = !tabsOpen">
                <AppIcon name="chevronRight" :size="14" class="toggle-icon" :class="{ open: tabsOpen }" />
                {{ $t('admin.tabs_one_by_one', { count: customTabs }) }}
              </button>
            </th>
            <td v-for="level in LEVELS" :key="level" class="level-cell">
              <label class="level-label">
                <input type="radio" :name="`${idPrefix}-${area}`" :value="level" :checked="modelValue[area] === level"
                       :disabled="readOnly || beyond(area, level)"
                       :aria-label="`${$t(`auth.areas.${areaKey(area)}`)}: ${$t(`auth.levels.${level}`)}`"
                       @change="set(area, level)" />
              </label>
            </td>
          </tr>
          <template v-if="showTabs && area === 'studies' && tabsOpen">
            <tr v-for="tab in TAB_AREAS" :key="tab" class="tab-row" :data-area="tab">
              <th scope="row" class="area-cell tab-cell">
                <span>{{ $t(`auth.areas.${areaKey(tab)}`) }}</span>
                <label class="inherit-toggle">
                  <input type="checkbox" :checked="modelValue[tab] === 'inherit'" :disabled="readOnly"
                         :data-inherit="tab" @change="set(tab, $event.target.checked ? 'inherit' : roleLevel(modelValue, 'studies'))" />
                  {{ $t('admin.like_studies') }}
                </label>
              </th>
              <td v-for="level in LEVELS" :key="level" class="level-cell">
                <label class="level-label">
                  <input type="radio" :name="`${idPrefix}-${tab}`" :value="level"
                         :checked="effective(tab) === level" :disabled="readOnly || modelValue[tab] === 'inherit' || beyond(tab, level)"
                         :aria-label="`${$t(`auth.areas.${areaKey(tab)}`)}: ${$t(`auth.levels.${level}`)}`"
                         @change="set(tab, level)" />
                </label>
              </td>
            </tr>
          </template>
        </template>
      </tbody>
    </table>
    <p v-if="limit" class="hint">{{ $t('admin.not_above_own') }}</p>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import { LEVELS, LEVEL_RANK, OWN_AREAS, TAB_AREAS, areaKey, roleLevel } from '@/utils/permissions'

const props = defineProps({
  modelValue: { type: Object, required: true },
  groups: { type: Array, required: true },
  implied: { type: Object, default: () => ({}) },
  readOnly: { type: Boolean, default: false },
  showTabs: { type: Boolean, default: true },
  showOwn: { type: Boolean, default: false },
  limit: { type: Object, default: null },
  limitOwn: { type: Array, default: () => [] },
  idPrefix: { type: String, default: 'lvl' },
  descPrefix: { type: String, default: 'auth.area_desc' }
})
const emit = defineEmits(['update:modelValue'])
const { t } = useI18n()

const explained = ref(false)
const tabsOpen = ref(TAB_AREAS.some(tab => props.modelValue[tab] && props.modelValue[tab] !== 'inherit'))
const customTabs = computed(() => TAB_AREAS.filter(tab => props.modelValue[tab] && props.modelValue[tab] !== 'inherit').length)

const effective = (tab) => (props.modelValue[tab] && props.modelValue[tab] !== 'inherit'
  ? props.modelValue[tab] : roleLevel(props.modelValue, 'studies'))

const beyond = (area, level) => !!props.limit && LEVEL_RANK[level] > LEVEL_RANK[roleLevel(props.limit, area)]
const ownForced = (area) => props.limitOwn.includes(area)

const set = (area, level) => {
  const next = { ...props.modelValue, [area]: level }
  for (const own of OWN_AREAS) if (ownForced(own) && next[own] !== 'none') next[`${own}.own`] = true
  emit('update:modelValue', next)
}
const setOwn = (area, value) => emit('update:modelValue', { ...props.modelValue, [`${area}.own`]: value })

const impliedText = (area) => {
  const list = props.implied[area] || []
  if (!list.length) return ''
  return t('admin.implied', { areas: list.map(entry => t(`auth.areas.${areaKey(entry)}`)).join(', ') })
}
</script>

<style scoped>
.matrix { width: 100%; border-collapse: collapse; margin-top: var(--space-3); }
.matrix caption { text-align: left; font-weight: var(--fw-semibold); color: var(--text-2); padding-bottom: var(--space-1); }
.explain { display: inline-flex; align-items: center; gap: 4px; font-size: var(--fs-sm); }
.matrix th, .matrix td { border-bottom: 1px solid var(--border); padding: 3px 6px; }
.matrix tbody tr:hover { background: var(--surface-2); }
.matrix thead th { font-size: var(--fs-sm); color: var(--text-2); text-align: center; }
.matrix thead th:first-child { text-align: left; }
.area-cell { text-align: left; font-weight: var(--fw-semibold); width: 52%; }
.area-desc, .implied { display: block; font-weight: normal; font-size: var(--fs-xs); color: var(--text-muted); margin-top: 2px; }
.implied { font-style: italic; }
.level-col { width: 12%; }
.level-cell { text-align: center; }
.level-label { display: flex; justify-content: center; align-items: center; min-height: 28px; cursor: pointer; margin: 0; }
.level-label input { width: 18px; height: 18px; cursor: pointer; margin: 0; }
.tab-row th { padding-left: var(--space-5); font-weight: normal; }
.tab-row { background: var(--surface-2); }
.own-toggle, .inherit-toggle { display: inline-flex; align-items: center; gap: 6px; font-weight: normal; font-size: var(--fs-xs);
  color: var(--text-2); margin: 0 0 0 var(--space-3); cursor: pointer; }
.tabs-toggle { display: inline-flex; align-items: center; gap: 4px; background: none; border: none; padding: 0; margin-left: var(--space-3);
  color: var(--accent-text); font-size: var(--fs-xs); text-align: left; cursor: pointer; }
.toggle-icon { transition: transform var(--transition); }
.toggle-icon.open { transform: rotate(90deg); }
.hint { font-size: var(--fs-xs); color: var(--text-muted); margin: var(--space-2) 0 0; }
@media (max-width: 640px) {
  .area-cell { width: 40%; font-size: var(--fs-sm); overflow-wrap: anywhere; }
  .matrix th, .matrix td { padding-left: 2px; padding-right: 2px; }
  .matrix thead th { font-size: 10px; }
  .level-col { width: 15%; }
  .own-toggle, .inherit-toggle, .tabs-toggle { display: flex; margin-left: 0; }
}
</style>
