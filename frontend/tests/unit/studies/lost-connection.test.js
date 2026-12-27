import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import MetaDataManagerModal from '@/components/domain/forms/MetaDataManagerModal.vue'
import PhaseConfigMetadataModal from '@/components/domain/studies/PhaseConfigMetadataModal.vue'
import PageBuilder from '@/components/domain/studies/PageBuilder.vue'
import StudyDetails from '@/components/domain/studies/StudyDetails.vue'
import { useAuth } from '@/composables/useAuth'
import api from '@/services/api'
import { fakeBrowser, fakeServer, mountPage, offline, pass, restore } from '../mountPage.js'

let page, server, down
const stateOf = (name) => page.parts(name)[0].setupState

beforeEach(() => {
  vi.useFakeTimers()
  fakeBrowser()
  useAuth().user.value = { username: 'admin', is_admin: true }
  down = false
})
afterEach(async () => {
  await page.leave()
  restore()
})

describe('the connection breaks while a study is prepared', () => {
  it('the old logo is only deleted when the new one is stored', async () => {
    server = fakeServer(api, ({ method }) => {
      if (method === 'patch' && down) throw offline()
      return method === 'get' ? [] : {}
    })
    page = await mountPage(StudyDetails, { event: { id: 3, name: 'Schlaf', logo: 8 } })
    await pass(10)
    down = true
    await stateOf('StudyDetails').replaceImage('logo', 9)
    expect(server.of('delete')).toEqual([])
    down = false
    await stateOf('StudyDetails').replaceImage('logo', 9)
    expect(server.of('delete').map(call => call.url)).toEqual(['media/assets/8/'])
  })

  it('trying again does not make a second page', async () => {
    const group = { id: 4, name: 'Termin', pages: [] }
    server = fakeServer(api, ({ method, url, data }) => {
      if (method === 'patch' && down) throw offline()
      if (method === 'patch') return Object.assign(group, data)
      if (method === 'post') return { id: 21, components: [], ...data }
      return url === 'page-groups/4/' ? { ...group } : []
    })
    page = await mountPage(PageBuilder, { groupId: 4 })
    await pass(50)
    const builder = stateOf('PageBuilder')
    const create = async () => {
      builder.newPageName = 'Begrüßung'
      await builder.createPage()
      await pass(50)
    }
    down = true
    await create()
    expect(group.pages).toEqual([])
    down = false
    await create()
    expect([server.of('post pages/').length, group.pages]).toEqual([1, [21]])
  })

  it('a page picked from the list after a failed attempt is not put in twice', async () => {
    const [group, made] = [{ id: 4, name: 'Termin', pages: [] }, []]
    server = fakeServer(api, ({ method, url, data }) => {
      if (method === 'patch' && down) throw offline()
      if (method === 'patch') return Object.assign(group, data)
      if (method === 'post') return made[made.push({ id: 21 + made.length, components: [], ...data }) - 1]
      if (url === 'preview/') return { pages: group.pages.map(id => ({ ...made.find(entry => entry.id === id) })) }
      return { 'pages/': made, 'page-groups/': [group] }[url] || []
    })
    page = await mountPage(PageBuilder, { groupId: 4 })
    await pass(50)
    const builder = stateOf('PageBuilder')
    for (const step of ['fails', 'picked', 'made again']) {
      down = step === 'fails'
      builder.newPageName = 'Pause'
      await (step === 'picked' ? builder.addPage(21) : builder.createPage())
      await pass(50)
    }
    expect(group.pages).toEqual([21, 22])
  })
})

describe('the forms of a record', () => {
  const question = { id: 2, name: 'Notiz', expected_data_type: 'STRING' }
  const second = { id: 3, name: 'Raum', expected_data_type: 'STRING' }
  const form = (id) => ({ id, name: `Formular ${id}`, full_definitions: [question, second], definitions: [2, 3] })
  const open = async (initialMode) => {
    server = fakeServer(api, ({ method, url }) => {
      if (method !== 'get') return {}
      if (url === 'metadata-instances/') return [11, 12].map(id => ({ id, group: id, creation_source: 'MANUAL', values: [{ definition: 2, value: 'alt' }] }))
      return url.startsWith('metadata/groups/') ? [form(11), form(12)] : []
    })
    page = await mountPage(MetaDataManagerModal, { isOpen: false, contentTypeId: 1, objectId: 5, initialMode })
    page.props.isOpen = true
    await pass(50)
    return stateOf('MetaDataManagerModal')
  }

  it('saving one keeps what was typed into the other', async () => {
    const modal = await open('edit')
    modal.edited[11][2] = 'neu'
    modal.edited[12][2] = 'noch nicht gespeichert'
    const saved = modal.saveEntry(modal.entries.find(entry => entry.id === 11))
    modal.edited[12] = { 2: 'beim Speichern getippt' }
    await saved
    await pass(50)
    expect([modal.edited[11][2], modal.edited[12][2]]).toEqual(['alt', 'beim Speichern getippt'])
  })

  it('saving sends only the answers somebody changed', async () => {
    const modal = await open('edit')
    modal.edited[11][3] = 'Labor 2'
    await modal.saveEntry(modal.entries.find(entry => entry.id === 11))
    expect(server.of('put').map(call => call.data.values)).toEqual([[{ definition: 3, value: 'Labor 2' }]])
  })

  it('those of a device go the same way, also with ticked options', async () => {
    const questions = [{ id: 1, name: 'Hinweis', expected_data_type: 'STRING' }, { id: 2, name: 'Filter', expected_data_type: 'MULTI_CHOICE', choices: ['50 Hz', 'aus'] }]
    server = fakeServer(api, ({ url }) => (url.includes('groups') ? { full_definitions: questions } : { group: 5, values: [{ definition: 1, value: 'alt' }] }))
    page = await mountPage(PhaseConfigMetadataModal, { isOpen: false, instanceId: 9 })
    page.props.isOpen = true
    await pass(10)
    const modal = stateOf('PhaseConfigMetadataModal')
    modal.form.values[2] = ['aus']
    await modal.save()
    expect(server.calls.filter(call => call.method !== 'get').map(call => [call.url, call.data]))
      .toEqual([['metadata-instances/9/update-manual-instance/', { values: [{ definition: 2, value: ['aus'] }] }]])
  })

  it('who may only read gets no way to change them', async () => {
    await open('view')
    expect(page.text).toContain('Formular 11')
    expect(page.nodes(node => node.type === 'input' || String(node.props.class).includes('modes')).map(node => node.type)).toEqual([])
  })
})
