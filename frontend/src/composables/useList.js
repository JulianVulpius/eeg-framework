import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useAuth } from '@/composables/useAuth'

export const LIST_STEP = 50
const memory = new Map()

const isEmpty = (value) => value === null || value === undefined || value === '' || (Array.isArray(value) && !value.length)
const asText = (value) => (Array.isArray(value) ? value.join(' ') : String(value ?? ''))
const words = (text) => String(text || '').toLowerCase().split(/\s+/).filter(Boolean)

export function compareValues (a, b) {
  if (typeof a === 'number' && typeof b === 'number') return a - b
  return asText(a).localeCompare(asText(b), undefined, { numeric: true, sensitivity: 'base' })
}

function remembered (key) {
  const route = useRoute()
  const place = `${useAuth().user.value?.id ?? ''}|${key || route?.path || ''}`
  const wanted = route?.query?.q || route?.query?.search
  const kept = memory.get(place) || {}
  return { place, order: kept.order, limit: kept.limit, text: wanted ? String(wanted) : kept.text || '', chosen: wanted ? {} : { ...kept.chosen } }
}

export function useList (items, { columns, sort = 'name', facets = {}, step = LIST_STEP, key = '', narrowed = () => false }) {
  const kept = remembered(key)
  const text = ref(kept.text)
  const order = ref(kept.order || { column: sort, down: false })
  const chosen = ref(kept.chosen)
  const limit = ref(kept.limit || step)

  const source = computed(() => items.value || [])
  const answered = ref(false)
  watch(items, () => { answered.value = true })
  const waiting = computed(() => !answered.value && !source.value.length)
  const has = (column) => source.value.some(item => !isEmpty(columns[column](item)))
  const choices = computed(() => Object.entries(facets).map(([column, labelKey]) => ({
    column, labelKey, values: [...new Set(source.value.map(item => asText(columns[column](item))).filter(Boolean))].sort(compareValues)
  })).filter(choice => choice.values.length > 1 || chosen.value[choice.column]))

  const matches = computed(() => {
    const parts = words(text.value)
    const picked = Object.entries(chosen.value).filter(([column, value]) => value && columns[column])
    return source.value.filter(item => {
      if (picked.some(([column, value]) => asText(columns[column](item)) !== value)) return false
      if (!parts.length) return true
      const line = Object.values(columns).map(read => asText(read(item))).join(' ').toLowerCase()
      return parts.every(part => line.includes(part))
    })
  })

  const sorted = computed(() => {
    const read = columns[order.value.column]
    if (!read) return matches.value
    const way = order.value.down ? -1 : 1
    return matches.value.map(item => [item, read(item)]).sort(([, a], [, b]) => {
      if (isEmpty(a) || isEmpty(b)) return Number(isEmpty(a)) - Number(isEmpty(b))
      return way * compareValues(a, b)
    }).map(([item]) => item)
  })

  const rows = computed(() => sorted.value.slice(0, limit.value))
  const total = computed(() => source.value.length)
  const found = computed(() => matches.value.length)
  const left = computed(() => Math.max(0, found.value - rows.value.length))
  const isNarrowed = computed(() => !!narrowed())
  const filtered = computed(() => !!text.value.trim() || Object.values(chosen.value).some(Boolean))

  const sortBy = (column) => { order.value = { column, down: order.value.column === column && !order.value.down } }
  const more = () => { limit.value += step }
  const search = (value) => { text.value = value }
  const choose = (column, value) => { chosen.value = { ...chosen.value, [column]: value } }
  const clear = () => {
    text.value = ''
    chosen.value = {}
  }

  watch([text, chosen], () => { limit.value = step }, { deep: true })
  watch([text, order, chosen, limit], () => {
    memory.set(kept.place, { text: text.value, order: order.value, chosen: { ...chosen.value }, limit: limit.value })
  }, { deep: true })

  return {
    text, order, chosen, choices, rows, sorted, total, found, left, filtered, waiting, narrowed: isNarrowed, has, sortBy,
    more, search, choose, clear
  }
}
