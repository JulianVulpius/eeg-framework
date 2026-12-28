import { runChart } from './charts'
import { runCompute } from './compute'
import { runReshape } from './reshape'
import { runColumns, runFilter, runSort, runSummarize } from './rows'
import { fail } from './table'
import { runTest } from './testBlock'
import { isGiven } from '@/utils/values'

const RUNNERS = {
  filter: runFilter, columns: runColumns, compute: runCompute, reshape: runReshape, summarize: runSummarize, sort: runSort,
  chart: runChart, test: runTest
}

export function applyStep (table, step, context = {}) {
  const run = RUNNERS[step?.type]
  if (!run) return fail('unknown_block')
  try {
    return run(table, step, context)
  } catch (error) {
    return fail('unexpected', { message: String(error?.message || error) })
  }
}

function countTests ({ test, chart }) {
  if (test) return 1
  return [...(chart?.fits || []), chart?.all].filter(fit => isGiven(fit?.p)).length
}

export function runSteps (source, steps, runners = null) {
  const { addon, join, label } = typeof runners === 'function' ? { addon: runners } : runners || {}
  const runOne = (step, table) => {
    if (step.type === 'addon') return addon ? addon(step, table) : fail('addon_missing')
    if (step.type === 'join') return join ? join(step, table) : fail('join_no_source')
    return applyStep(table, step, { labelOf: label || null })
  }
  let table = source
  const results = steps.map((step, index) => {
    if (!table) return { skipped: true }
    if (index === 0) return { table }
    const result = runOne(step, table)
    table = result.error || result.pending ? null : result.table
    return result
  })
  const n = results.reduce((sum, result) => sum + countTests(result), 0)
  if (n > 1) {
    for (const result of results.filter(countTests)) result.warnings = [...(result.warnings || []), { code: 'test_many', params: { n } }]
  }
  return results
}

export const lastTable = (results) => results.findLast(result => result?.table)?.table ?? null
