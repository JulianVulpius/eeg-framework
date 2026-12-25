import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { failureMessage, serverDetail } from '@/utils/apiErrors'
import { MAX_REPORTS, createReporter, describeError, isRequestError, shouldReport } from '@/utils/errorReport'
import { entryScore, normalize, pageEntries, recordEntries, searchEntries, wordScore } from '@/utils/quickSearch'

const SRC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'src')
const read = (file) => fs.readFileSync(path.join(SRC, ...file.split('/')), 'utf8')

describe('message for a failed request (iteration 18)', () => {
  const failed = (method, status) => ({ config: { method }, response: { status, data: {} } })

  it('says whether loading, saving or deleting failed', () => {
    expect(failureMessage(failed('get', 403)).key).toBe('errors.load_failed')
    expect(failureMessage(failed('GET', 409)).key).toBe('errors.load_failed')
    expect(failureMessage(failed('post', 409)).key).toBe('errors.save_failed')
    expect(failureMessage(failed('patch', 409)).key).toBe('errors.save_failed')
    expect(failureMessage(failed('delete', 409)).key).toBe('errors.delete_failed')
  })

  it('tells a server that is off from one that answers too late', () => {
    expect(failureMessage({ message: 'Network Error', config: { method: 'get' } }).key).toBe('errors.server_unreachable')
    expect(failureMessage({ code: 'ECONNABORTED', message: 'timeout of 5000ms exceeded' }).key).toBe('errors.timeout')
    expect(failureMessage({ message: 'timeout of 5000ms exceeded' }).key).toBe('errors.timeout')
    expect(failureMessage(undefined).key).toBe('errors.server_unreachable')
  })

  it('a closed backend window behind the development server is "not reachable", not a server error', () => {
    const proxy = (status, data) => ({ config: { method: 'get' }, response: { status, data } })
    for (const empty of ['', '  ', null, undefined]) {
      expect(failureMessage(proxy(500, empty)).key, JSON.stringify(empty)).toBe('errors.server_unreachable')
    }
    for (const status of [502, 503, 504]) {
      expect(failureMessage(proxy(status, '<html>Bad Gateway</html>')).key, String(status)).toBe('errors.server_unreachable')
    }
  })

  it('names server errors with their number and missing records', () => {
    expect(failureMessage(failed('post', 500))).toEqual({ key: 'errors.server_error', params: { status: 500 } })
    expect(failureMessage(failed('get', 501)).params.status).toBe(501)
    const page = { config: { method: 'get' }, response: { status: 500, data: '<!doctype html><h1>Server Error (500)</h1>' } }
    expect(failureMessage(page).key).toBe('errors.server_error')
    expect(failureMessage(failed('get', 404)).key).toBe('errors.not_found')
    expect(failureMessage(failed('post', 413)).key).toBe('errors.too_large')
  })

  it('uses a short message of the server, never an HTML error page', () => {
    expect(serverDetail({ response: { data: { detail: ' Nicht gefunden. ' } } })).toBe('Nicht gefunden.')
    expect(serverDetail({ response: { data: { message: 'Belegt' } } })).toBe('Belegt')
    expect(serverDetail({ response: { data: '<!DOCTYPE html><html>Server Error (500)</html>' } })).toBe('')
    expect(serverDetail({ response: { data: { detail: ['a'] } } })).toBe('')
    expect(serverDetail({ response: { data: { detail: 'x'.repeat(501) } } })).toBe('')
    expect(serverDetail({})).toBe('')
  })

  it('the API client uses it and every text exists in both languages', () => {
    const client = read('services/api.js')
    expect(client).toContain('return serverDetail(error) || t(failure.key, failure.params)')
    for (const language of ['de', 'en']) {
      const errors = JSON.parse(read(`locales/${language}.json`)).errors
      for (const key of ['load_failed', 'save_failed', 'delete_failed', 'server_unreachable', 'timeout',
        'server_error', 'not_found', 'too_large', 'unexpected']) {
        expect(typeof errors[key], `${language}: errors.${key}`).toBe('string')
      }
      expect(errors.server_error).toContain('{status}')
    }
  })
})

describe('unexpected errors are reported once (iteration 18)', () => {
  it('describes whatever was thrown', () => {
    expect(describeError(new TypeError('x is undefined')).message).toBe('TypeError: x is undefined')
    expect(describeError(new Error('kaputt')).message).toBe('kaputt')
    expect(describeError('nur Text')).toEqual({ message: 'nur Text', stack: '' })
    expect(describeError({ code: 7 }).message).toBe('{"code":7}')
    expect(describeError(null)).toEqual({ message: '', stack: '' })
    expect(describeError(new Error('y'.repeat(900))).message.length).toBe(500)
    expect(describeError(new Error('mit Stapel')).stack).toContain('mit Stapel')
  })

  it('leaves failed requests to the API client', () => {
    expect(isRequestError({ isAxiosError: true })).toBe(true)
    expect(isRequestError({ name: 'CanceledError' })).toBe(true)
    expect(isRequestError(new Error('x'))).toBe(false)
    expect(isRequestError(null)).toBe(false)
  })

  it('skips repeats, empty messages, browser notices and everything after the limit', () => {
    const seen = new Set(['schon gemeldet'])
    expect(shouldReport('neu', seen)).toBe(true)
    expect(shouldReport('schon gemeldet', seen)).toBe(false)
    expect(shouldReport('', seen)).toBe(false)
    expect(shouldReport('ResizeObserver loop completed with undelivered notifications.', seen)).toBe(false)
    expect(shouldReport('Script error.', seen)).toBe(false)
    const full = new Set(Array.from({ length: MAX_REPORTS }, (_, number) => `Fehler ${number}`))
    expect(shouldReport('noch einer', full)).toBe(false)
  })

  it('sends each new error once and survives a failing send', () => {
    const sent = []
    const report = createReporter((payload) => { sent.push(payload); return Promise.reject(new Error('offline')) })
    expect(report(new Error('a'), 'vue', 'render', '/events')).toBe(true)
    expect(report(new Error('a'), 'vue', 'render', '/events')).toBe(false)
    expect(report({ isAxiosError: true, message: 'Network Error' }, 'promise')).toBe(false)
    expect(sent.length).toBe(1)
    expect(sent[0]).toMatchObject({ message: 'a', source: 'vue', info: 'render', path: '/events' })
    const throwing = createReporter(() => { throw new Error('send kaputt') })
    expect(throwing(new Error('b'), 'window')).toBe(true)
    for (let number = 0; number < MAX_REPORTS + 3; number++) report(new Error(`Fehler ${number}`), 'vue')
    expect(sent.length).toBe(MAX_REPORTS)
  })

  it('the app hands Vue errors, unhandled promises and window errors to it and still logs them', () => {
    const main = read('main.js')
    expect(main).toContain('app.config.errorHandler = (error, _instance, info) => {')
    expect(main).toContain('console.error(error);')
    expect(main).toContain("window.addEventListener('unhandledrejection'")
    expect(main).toContain("api.post('client-errors/', report, { hideToast: true, silentErrors: true })")
  })
})

describe('unsaved input is protected (iteration 18)', () => {
  it('a dialog asks before ESC, the close button or a click next to it throw input away', () => {
    const modal = read('components/ui/BaseModal.vue')
    expect(modal).toContain('<div v-if="isOpen" class="modal-overlay" @click.self="$event.detail < 2 && requestClose()">')
    expect(modal).toMatch(/if \(!props\.confirmDiscard \|\| !event\.target\?\.closest\?\.\('form'\)\) return\s+dirty\.value = true/)
    expect(modal).toMatch(/if \(askDiscard\.value\) keepEditing\(\)\s+else requestClose\(\)/)
    expect(modal).not.toContain("@click.self=\"$emit('close')\"")
    expect(modal).toMatch(/const onOpen = async \(\) => \{\s+dirty\.value = false\s+sent\.value = false\s+askDiscard\.value = false/)
  })

  it('viewers and the PIN dialog never ask', () => {
    for (const file of ['components/domain/lsl/XdfViewerModal.vue', 'components/domain/TriggerAnalysisModal.vue',
      'components/auth/KioskExitModal.vue']) {
      expect(read(file), file).toContain(':confirmDiscard="false"')
    }
  })

  it('the runner warns before the tab is closed with answers that are not saved yet', () => {
    const runner = read('views/session/SessionRunnerView.vue')
    expect(runner).toContain('data-tour="runner-page" @input="markDirty" @change="markDirty"')
    expect(runner).toContain('useUnsaved(() => pageDirty.value && !isFinished.value, {')
    const unsaved = read('composables/useUnsaved.js')
    expect(unsaved).toContain("window.addEventListener('beforeunload', warnOnClose)")
    expect(unsaved).toContain("window.removeEventListener('beforeunload', warnOnClose)")
    expect(runner).toMatch(/const goTo = async \(index\) => \{\s+if \(index !== currentPageIndex\.value && !\(await askBeforeLeaving\(\)\)\) return\s+isFinished\.value = false/)
    expect(runner).toContain('for (const index of [...dirtyPages.value]) if (!(await savePage(index)))')
  })

  it('the runner says when a session cannot be loaded instead of showing an empty page', () => {
    const runner = read('views/session/SessionRunnerView.vue')
    expect(runner).toContain('data-testid="runner-load-failed"')
    expect(runner).toContain("$t(sessionId ? 'views.runner.load_failed' : 'views.runner.no_session')")
    expect(runner).toMatch(/if \(!sessionId\) \{[^}]*isLoading\.value = false\s+return/)
  })
})

describe('copies (iteration 18)', () => {
  it('building blocks, pages and groups of pages offer a copy', () => {
    for (const [file, resource] of [['ComponentManagerView', 'components'], ['PageManagerView', 'pages'],
      ['PageGroupView', 'page-groups']]) {
      const view = read(`views/events/${file}.vue`)
      expect(view, file).toContain(`useCopy('${resource}', loadData)`)
      expect(view, file).toContain('showCopy: true')
      expect(view, file).toContain('@copy="copyRecord"')
    }
    const composable = read('composables/useCopy.js')
    expect(composable).toContain('api.post(`${resource}/${item.id}/copy/`, body, { hideToast: true })')
    const buttons = read('components/table/TableActionButtons.vue')
    expect(buttons).toContain("props.showCopy && canEdit.value && own('copy', 'copy', t('copies.action'))")
    expect(buttons).toContain("defineEmits(['edit', 'copy', 'delete', 'preview', 'build', 'view-metadata', 'edit-metadata'])")
  })

  it('a study is copied with a name; only with the right to edit studies everywhere, never the practice study', () => {
    const view = read('views/events/EventManagementView.vue')
    expect(view).toContain('showCopy: canCopyStudies.value && !item.is_practice')
    expect(view).toContain("const canCopyStudies = computed(() => auth.can('studies', 'edit'))")
    expect(view).toContain('api.post(`events/${copyState.source.id}/copy/`, { name: copyState.name }, { hideToast: true })')
    expect(view).toContain("data?.error_code === 'NAME_EXISTS'")
    expect(view).toContain("t('copies.study_name_exists')")
  })

  it('a text block shows how the runner will draw it', () => {
    const view = read('components/domain/event/ComponentSettings.vue')
    expect(view).toContain('<StandardTextBlock :parameters="{ text: modelValue.text }" />')
  })
})

describe('quick search (iteration 18)', () => {
  const t = (key) => ({
    'nav.events': 'Studien', 'nav.pages': 'Seiten', 'nav.subjects': 'Probanden', 'nav.master_data': 'Stammdaten',
    'nav.sessions': 'Sitzung starten', 'search.home': 'Startseite'
  }[key] || key)
  const menu = [
    { titleKey: 'nav.run', items: [{ labelKey: 'nav.sessions', route: '/sessions/list' }] },
    { titleKey: 'nav.events', items: [{ labelKey: 'nav.events', route: '/events' }, { labelKey: 'nav.pages', route: '/events/pages' }] },
    { titleKey: 'nav.master_data', items: [{ labelKey: 'nav.subjects', route: '/masterdata/subjects' }] }
  ]
  const pages = pageEntries({ menu, extraPages: [{ labelKey: 'search.home', route: '/' }], t })
  const records = recordEntries({
    studies: [{ id: 3, name: 'Emotionsstudie 2026' }, { id: 4, name: 'Übungs-Studie' }],
    subjects: [{ id: 9, identifier: 'P-004', firstname: 'Erika', lastname: 'Müller' }]
  })
  const all = [...pages, ...records]
  const labels = (query) => searchEntries(all, query).map(entry => entry.label)

  it('ignores case and accents', () => {
    expect(normalize('  Übungs-Studie ')).toBe('ubungs-studie')
    expect(labels('ubungs')).toEqual(['Übungs-Studie'])
    expect(labels('MÜLLER')).toEqual([])
    expect(labels('p-004')).toEqual(['P-004'])
    expect(labels('Emotions-Studie')).toEqual(['Emotionsstudie 2026'])
  })

  it('ranks: start of the label, start of a word, somewhere, only the section', () => {
    expect(wordScore('sitzung starten', 'sit')).toBe(3)
    expect(wordScore('sitzung starten', 'sta')).toBe(2)
    expect(wordScore('sitzung starten', 'art')).toBe(1)
    expect(wordScore('sitzung starten', 'xyz')).toBe(0)
    expect(labels('st')).toEqual(['Studien', 'Startseite', 'Sitzung starten', 'Übungs-Studie', 'Emotionsstudie 2026', 'Seiten', 'Probanden'])
    expect(entryScore({ label: 'Probanden', context: 'Stammdaten' }, ['stamm'])).toBeGreaterThan(0)
    expect(entryScore({ label: 'Probanden', context: 'Stammdaten' }, ['stamm', 'xyz'])).toBe(0)
  })

  it('needs every typed word and finds nothing for an empty search', () => {
    expect(labels('emotion 2026')).toEqual(['Emotionsstudie 2026'])
    expect(labels('emotion 2027')).toEqual([])
    expect(labels('   ')).toEqual([])
    expect(searchEntries(all, 's', 2).length).toBe(2)
  })

  it('offers only pages the rights allow, each once, and leads to the right place', () => {
    const allowed = pageEntries({ menu: [menu[1], menu[1], menu[2]], t, canOpen: (route) => route !== '/masterdata/subjects' })
    expect(allowed.map(entry => entry.route)).toEqual(['/events', '/events/pages'])
    expect(allowed[1]).toEqual({ kind: 'page', label: 'Seiten', context: 'Studien', route: '/events/pages' })
    expect(records[0].route).toBe('/events/3')
    expect(records[2].route).toEqual({ path: '/masterdata/subjects', query: { search: 'P-004' } })
    expect(JSON.stringify(records[2])).not.toContain('Müller')
  })

  it('opens with Ctrl+K, but not in the text editor, over a dialog or during a tour', () => {
    const search = read('components/ui/QuickSearch.vue')
    expect(search).toContain("if (event.target?.closest?.('.ql-editor')) return")
    expect(search).toContain('if (tour.active.value || isDialogOpen()) return')
    expect(search).toContain('if (!auth.canOpen(page)) return []')
    expect(search).toContain("recordsOf('subjects/', '/masterdata/subjects')")
    const layout = read('layouts/MainLayout.vue')
    expect(layout).toContain('<QuickSearch v-if="visibleMenu.length"')
    expect(read('composables/useList.js')).toContain('route?.query?.q || route?.query?.search')
    expect(read('views/masterdata/SubjectProfileView.vue')).toContain('useRecords(')
    expect(read('composables/useRecords.js')).toContain('useList(')
  })
})
