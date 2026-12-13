import { describe, expect, it } from 'vitest'
import { BACKUP_RESERVE_BYTES, backupSpaceLow, formatBytes } from '@/utils/systemSettings'

const MB = 1024 ** 2

describe('backup space warning (iteration 15)', () => {
  it('warns when the drive has no room for two more backups and the reserve', () => {
    const last = { size: 800 * MB }
    expect(backupSpaceLow({ last, free_space: 2 * 800 * MB + BACKUP_RESERVE_BYTES })).toBe(false)
    expect(backupSpaceLow({ last, free_space: 2 * 800 * MB + BACKUP_RESERVE_BYTES - 1 })).toBe(true)
    expect(backupSpaceLow({ last, free_space: 50 * 1024 * MB })).toBe(false)
  })

  it('does not warn without a backup or without knowing the free space', () => {
    expect(backupSpaceLow(null)).toBe(false)
    expect(backupSpaceLow({ last: null, free_space: 1 })).toBe(false)
    expect(backupSpaceLow({ last: { size: 800 * MB }, free_space: null })).toBe(false)
  })

  it('shows sizes like the backend messages', () => {
    expect(formatBytes(819.5 * MB)).toBe('819.5 MB')
    expect(formatBytes(11.5 * 1024 * MB)).toBe('11.50 GB')
  })
})
