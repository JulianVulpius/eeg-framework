import { describe, expect, it } from 'vitest'
import { formatBytes } from '@/utils/files'

const MB = 1024 ** 2

describe('sizes of files', () => {
  it('are shown like in the messages of the backend', () => {
    expect([null, '', -1, 0, 512, 1536, 250 * MB, 819.5 * MB, 11.5 * 1024 * MB].map(formatBytes))
      .toEqual(['-', '-', '-', '0 B', '512 B', '2 KB', '250.0 MB', '819.5 MB', '11.50 GB'])
  })
})
