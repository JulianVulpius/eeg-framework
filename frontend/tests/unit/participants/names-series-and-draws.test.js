import { describe, expect, it } from 'vitest'
import { plainName } from '@/utils/names'
import { identifierSeries, nextIdentifier } from '@/utils/participants/subjectSeries'
import { allocateToGroups, randomInt, shuffle } from '@/utils/random'

describe('randomInt', () => {
  it('stays in range', () => {
    for (let i = 0; i < 1000; i++) {
      const value = randomInt(3)
      expect(value).toBeGreaterThanOrEqual(0)
      expect(value).toBeLessThan(3)
    }
  })
})

describe('shuffle', () => {
  it('returns a permutation and does not change the input', () => {
    const input = [1, 2, 3, 4, 5]
    const result = shuffle(input)
    expect([...result].sort()).toEqual(input)
    expect(input).toEqual([1, 2, 3, 4, 5])
  })

  it('gives every order about the same probability', () => {
    const counts = {}
    const runs = 6000
    for (let i = 0; i < runs; i++) {
      const key = shuffle(['a', 'b', 'c']).join('')
      counts[key] = (counts[key] || 0) + 1
    }
    expect(Object.keys(counts)).toHaveLength(6)
    for (const n of Object.values(counts)) {
      expect(n).toBeGreaterThan(850)
      expect(n).toBeLessThan(1150)
    }
  })
})

describe('allocateToGroups', () => {
  it('assigns every subject exactly once and balances the groups', () => {
    const subjects = [1, 2, 3, 4, 5, 6, 7]
    const allocation = allocateToGroups(subjects, ['A', 'B'])
    expect(allocation.map(a => a.subject).sort()).toEqual(subjects)
    const sizes = ['A', 'B'].map(g => allocation.filter(a => a.group === g).length).sort()
    expect(sizes).toEqual([3, 4])
  })

  it('returns nothing without groups', () => {
    expect(allocateToGroups([1, 2], [])).toEqual([])
  })
})

describe('adding subjects as a series', () => {
  it('continues the usual way of counting', () => {
    expect(nextIdentifier(['P-001', 'P-009', 'TEST-1'])).toBe('P-010')
    expect(nextIdentifier(['P-099', 'P-100'])).toBe('P-101')
    expect(nextIdentifier([])).toBe('P-001')
    expect(nextIdentifier(['P-001', 'P-002', 'VP07', 'VP08'], ['P-001', 'VP07', 'Anna']), 'the study decides how, everybody counts').toBe('VP09')
    expect(nextIdentifier(['P-001', 'P-002', 'Anna'], ['Anna'])).toBe('P-003')
    expect(identifierSeries('P-098', 4)).toEqual(['P-098', 'P-099', 'P-100', 'P-101'])
    expect(identifierSeries('Anna', 3)).toEqual([])
    expect(identifierSeries('Anna', 1)).toEqual(['Anna'])
    expect(identifierSeries('P-1', '')).toEqual([])
  })
})

describe('names in front of subjects', () => {
  it('do not say that something came from a template', () => {
    expect(['Vorlage – Befinden jetzt (kurz)', 'Vorlage – Experiment: Reize vergleichen', 'Template – Experiment: comparing stimuli', 'Meine Vorlage – A', null].map(plainName))
      .toEqual(['Befinden jetzt (kurz)', 'Reize vergleichen', 'comparing stimuli', 'Meine Vorlage – A', ''])
  })
})
