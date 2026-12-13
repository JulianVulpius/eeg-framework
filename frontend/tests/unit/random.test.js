import { describe, it, expect } from 'vitest'
import { randomInt, shuffle, allocateToGroups } from '@/utils/random'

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
