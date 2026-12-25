import { isEmpty } from '@/utils/analysisBuilder'

const MAX_VALUES = 30

export function useBuilderColumns (results, columnLabel) {
  const tableAbove = (index) => results.value.slice(0, index).findLast(result => result?.table)?.table || null

  const above = (index) => {
    const columns = tableAbove(index)?.columns || []
    const isAnswer = (column) => Boolean(column.form) || !column.labelKey
    return [...columns.filter(isAnswer), ...columns.filter(column => !isAnswer(column))]
  }

  const withLists = (index) => {
    const texts = above(index).filter(column => column.type === 'text')
    const lists = texts.filter(({ key }) => {
      const first = tableAbove(index).rows.find(row => !isEmpty(row[key]))?.[key]
      return Array.isArray(first) || (typeof first === 'string' && first.trim().startsWith('['))
    })
    return lists.length ? lists : texts
  }

  const titleOf = (index, key) => {
    const column = results.value[index]?.table?.columns.find(entry => entry.key === key)
    return column ? columnLabel(column) : ''
  }

  const valuesOf = (index, key) => {
    const values = new Set()
    for (const row of (key && results.value[index - 1]?.table?.rows) || []) {
      if (!isEmpty(row[key])) values.add(String(row[key]))
      if (values.size === MAX_VALUES) break
    }
    return [...values]
  }

  return { tableAbove, above, withLists, titleOf, valuesOf }
}
