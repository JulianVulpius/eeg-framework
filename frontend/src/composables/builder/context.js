import { computed, inject, provide } from 'vue'

const BUILDER = Symbol('builder')
const BLOCK = Symbol('block')

export const provideBuilder = (builder) => provide(BUILDER, builder)

export const useBuilder = () => inject(BUILDER)

export function provideBlock (props) {
  const { columns, results } = useBuilder()
  const block = {
    step: props.step,
    index: computed(() => props.index),
    result: computed(() => results.value[props.index] || {}),
    columns: computed(() => columns.above(props.index)),
    numberColumns: computed(() => columns.above(props.index).filter(column => column.type === 'number')),
    listColumns: computed(() => columns.withLists(props.index)),
    tableAbove: computed(() => columns.tableAbove(props.index)),
    valuesOf: (key) => columns.valuesOf(props.index, key),
    titleOf: (key) => columns.titleOf(props.index, key)
  }
  provide(BLOCK, block)
  return block
}

export const useBlock = () => inject(BLOCK)
