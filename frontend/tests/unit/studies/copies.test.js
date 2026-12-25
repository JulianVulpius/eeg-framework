import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import TableActionButtons from '@/components/table/TableActionButtons.vue'
import { useAuth } from '@/composables/useAuth'
import { useCopy } from '@/composables/useCopy'
import { useGlobalModal } from '@/composables/useGlobalModal'
import api from '@/services/api'
import { fakeBrowser, fakeServer, mountPage, pass, refused, restore } from '../mountPage.js'

let page
const signIn = (levels) => { useAuth().user.value = { id: 5, is_admin: false, levels, roles: [], study_grants: [] } }

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
})
afterEach(async () => {
  await page?.leave()
  page = null
  restore()
})

describe('copies of building blocks, pages and appointments', () => {
  const start = async (reload) => {
    let copy
    page = await mountPage({ setup () { copy = useCopy('pages', reload).copyRecord; return () => null } })
    return copy
  }

  it('one click makes one copy and shows it in the list', async () => {
    const reload = vi.fn()
    const server = fakeServer(api, ({ url }) => ({ id: 9, name: `Kopie von ${url}` }))
    const copy = await start(reload)
    const both = Promise.all([copy({ id: 3 }), copy({ id: 3 })])
    await pass(10)
    expect((await both).map(Boolean)).toEqual([true, false])
    expect(server.of('pages/3/copy/')).toHaveLength(1)
    expect(reload).toHaveBeenCalledTimes(1)
  })

  it('a refused copy says why and changes nothing', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    const reload = vi.fn()
    fakeServer(api, () => { throw refused(400, { detail: 'Name fehlt' }) })
    const copy = await start(reload)
    expect(await copy({ id: 3 })).toBeNull()
    expect([reload.mock.calls.length, useGlobalModal().warningMessage.value]).toEqual([0, 'Name fehlt'])
    useGlobalModal().closeWarning()
  })

  it('the button needs the right to edit', async () => {
    const offered = async (level) => {
      signIn({ studies: level })
      page = await mountPage(TableActionButtons, { item: { id: 1, name: 'Seite' }, area: 'studies', showCopy: true, showEdit: false, showDelete: false })
      const found = Boolean(page.node('row-copy'))
      await page.leave()
      return found
    }
    expect([await offered('view'), await offered('edit')]).toEqual([false, true])
    page = null
  })
})
