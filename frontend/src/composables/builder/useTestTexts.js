import { useI18n } from 'vue-i18n'
import { GROUP_TESTS, alphaWord, effectSize, effectWord, formatCell, testTables } from '@/utils/analysisBuilder'

const SIGNIFICANT = 0.05
const GOOD_ALPHA = 0.7
const digits = (value, places = 2) => formatCell(value, 'number', { digits: places })
const pText = (p) => (p < 0.001 ? 'p < 0.001' : `p = ${formatCell(p, 'number', { format: 'p' })}`)

export function useTestTexts () {
  const { t } = useI18n()

  const namesOf = (test, titleOf) => (
    GROUP_TESTS.includes(test.kind) ? test.names : (test.keys || []).map((key, index) => titleOf(key) || test.names[index]))

  const sideTitle = (test, step, names, titleOf) => {
    if (GROUP_TESTS.includes(test.kind)) return titleOf(step.group)
    if (test.kind === 'chi2') return t('builder.test.cross', { rows: names[0], columns: names[1] })
    return t(test.kind === 'cronbach' ? 'builder.test.item' : 'builder.test.column')
  }

  const tables = (test, step, titleOf) => {
    const names = namesOf(test, titleOf)
    return testTables({ ...test, names }, { side: sideTitle(test, step, names, titleOf) })
  }

  const sentence = (test, step, titleOf) => {
    const [a, b] = namesOf(test, titleOf)
    return t(`builder.test.sentence.${test.kind}`, {
      a, b, value: titleOf(step.value), ma: digits(test.mean1), mb: digits(test.mean2), mda: digits(test.median1), mdb: digits(test.median2),
      na: test.n1, nb: test.n2, n: test.n ?? test.n1, diff: digits(test.difference), low: digits(test.low), high: digits(test.high),
      t: digits(test.t), df: digits(test.df), p: pText(test.p), d: digits(test.d), mu: digits(test.mu), u: digits(test.u, 1),
      w: digits(test.w, 1), used: test.used, rb: digits(test.rb), f: digits(test.f), df1: test.df1, df2: test.df2, eta2: digits(test.eta2, 3),
      groups: test.sides?.length, chi2: digits(test.chi2), v: digits(test.v), alpha: digits(test.alpha), items: test.items
    })
  }

  const isFound = (test) => (test.kind === 'cronbach' ? test.alpha >= GOOD_ALPHA : test.p < SIGNIFICANT)

  const verdict = (test) => {
    if (test.kind === 'cronbach') return t(`builder.test.alpha.${alphaWord(test.alpha)}`)
    const found = isFound(test) ? 'yes' : 'no'
    const sizeOfR = (value) => t(`builder.test.size_r.${effectWord('r', value)}`)
    if (test.kind === 'anova') {
      return t(`builder.test.verdict.anova_${found}`, { size: t(`builder.test.size_eta.${effectWord('eta2', test.eta2)}`) })
    }
    if (test.kind === 'chi2') return t(`builder.test.verdict.chi2_${found}`, { size: sizeOfR(test.v) })
    if (['mannwhitney', 'wilcoxon'].includes(test.kind)) return t(`builder.test.verdict.${found}`, { size: sizeOfR(test.rb) })
    const size = t(`builder.test.size.${effectSize(test.d)}`)
    if (test.kind === 'onesample') return t(`builder.test.verdict.one_${found}`, { mu: digits(test.mu), size })
    return t(`builder.test.verdict.${found}`, { size })
  }

  return { tables, sentence, isFound, verdict }
}
