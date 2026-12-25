import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { recordEntries, searchEntries } from '@/utils/quickSearch'

const SRC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'src')
const read = (file) => fs.readFileSync(path.join(SRC, ...file.split('/')), 'utf8')
const locale = (name) => JSON.parse(read(`locales/${name}.json`))

describe('the quick search finds devices (iteration 27)', () => {
  const entries = recordEntries({
    studies: [{ id: 1, name: 'Schlafstudie' }],
    devices: [{ id: 3, name: 'Unicorn Hybrid Black', is_active: true }, { id: 4, name: 'Smartwatch' },
      { id: 5, name: 'Altes Unicorn', is_active: false }, { id: 6, name: '' }]
  })

  it('offers active devices and opens the list of devices filtered to the one found', () => {
    expect(entries.filter(entry => entry.kind === 'device').map(entry => entry.label)).toEqual(['Unicorn Hybrid Black', 'Smartwatch'])
    const hit = searchEntries(entries, 'unicorn')
    expect(hit.map(entry => entry.label)).toEqual(['Unicorn Hybrid Black'])
    expect(hit[0].route).toEqual({ path: '/masterdata/device-models', query: { search: 'Unicorn Hybrid Black' } })
  })

  it('the list of devices takes the search from the address, the search field names devices', () => {
    expect(read('composables/useList.js')).toContain('route?.query?.q || route?.query?.search')
    expect(read('views/masterdata/DeviceModelView.vue')).toContain('useRecords(')
    expect(read('composables/useRecords.js')).toContain('useList(')
    expect(read('components/ui/QuickSearch.vue')).toContain("recordsOf('device-models/', '/masterdata/device-models')")
    for (const lang of ['de', 'en']) expect(locale(lang).search.kind_device).toBeTruthy()
    expect(locale('de').search.placeholder).toContain('Gerät')
  })
})

describe('the column "Ersteller" (iteration 27)', () => {
  it('every list with the column reads `creator`, the name the server sends', () => {
    const lists = ['views/events/EventManagementView.vue', 'views/events/PageGroupView.vue', 'views/events/PageManagerView.vue',
      'views/events/ComponentManagerView.vue', 'views/metadata/MetaDataDefinitionView.vue', 'views/metadata/MetaDataGroupView.vue',
      'views/stimuli/StimulusView.vue', 'views/stimuli/PlaylistView.vue', 'views/triggers/TriggerGroupView.vue']
    for (const file of lists) {
      const source = read(file)
      expect(source, file).toContain("$t('common.creator')")
      expect(source, file).toContain('item.creator')
      expect(source, file).not.toMatch(/created_by_name|item\.created_by\b/)
    }
    expect(read('components/domain/event/EventMediaGallery.vue')).toContain('media_asset_details?.creator')
  })
})
