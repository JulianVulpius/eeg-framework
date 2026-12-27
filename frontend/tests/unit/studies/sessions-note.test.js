import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import PageBuilder from '@/components/domain/studies/PageBuilder.vue'
import { useAuth } from '@/composables/useAuth'
import api from '@/services/api'
import FormView from '@/views/forms/FormView.vue'
import { fakeBrowser, fakeServer, mountPage, pass, restore, textOf } from '../mountPage.js'

const APPOINTMENTS = [
  { id: 4, name: 'Vorher', pages: [21], session_count: 1 }, { id: 5, name: 'Nachher', pages: [21, 22], session_count: 2 },
  { id: 6, name: 'Neu', pages: [], session_count: 0 }
]
const LISTS = {
  'page-groups/': APPOINTMENTS,
  'pages/': [{ id: 21, name: 'Start', components: [31] }, { id: 22, name: 'Ende', components: [] }],
  'components/': [{ id: 31, name: 'Bogen', parameter: { metadata_group_id: 9 } }],
  'metadata/groups/9/': { id: 9, name: 'Bogen', full_definitions: [] }
}

let page
beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { levels: { studies: 'edit', metadata: 'edit' }, study_grants: [] }
  fakeServer(api, ({ url }) => LISTS[url] ?? (url === 'preview/' ? { pages: [] } : []))
})
afterEach(async () => {
  await page.leave()
  restore()
})
const note = (id) => (page.node(id) ? textOf(page.node(id)) : '')

describe('before somebody changes what sessions already use', () => {
  const builder = async (props) => {
    page = await mountPage(PageBuilder, props)
    await pass(20)
    return note('sessions-note')
  }

  it('the appointment says how many sessions keep their state', async () => {
    expect(await builder({ groupId: 4 }))
      .toBe('Es gibt schon 1 Sitzung damit. Sie behält ihren Stand, Änderungen gelten erst für neue Sitzungen.')
    await page.leave()
    expect(await builder({ groupId: 6 })).toBe('')
  })

  it('a page counts the sessions of all its appointments, and only for those who may change it', async () => {
    expect(await builder({ pageId: 21 })).toContain('Es gibt schon 3 Sitzungen damit. Sie behalten ihren Stand')
    await page.leave()
    expect(await builder({ pageId: 21, canEdit: false })).toBe('')
  })

  it('a form names its appointments and the sessions in one note', async () => {
    page = await mountPage(FormView, {}, { path: '/metadata/groups/9', route: '/metadata/groups/:id' })
    await pass(20)
    expect(note('form-places')).toBe('Dieses Formular gehört zu mehreren Terminen: Vorher, Nachher. Änderungen gelten in allen. '
      + 'Es gibt schon 3 Sitzungen damit. Sie behalten ihren Stand, Änderungen gelten erst für neue Sitzungen.')
  })
})
