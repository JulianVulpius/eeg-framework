import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { SRC, read, rel, report, walk } from '../support.js'

const BASE_MODAL = path.join(SRC, 'components', 'ui', 'BaseModal.vue')
const RUNNER = path.join(SRC, 'views', 'sessions', 'SessionRunnerView.vue')
const UNSAVED = path.join(SRC, 'composables', 'useUnsaved.js')
const ROUTER = path.join(SRC, 'router', 'index.js')
const HELP_MENU = path.join(SRC, 'components', 'help', 'TourMenu.vue')
const HELP_DRAWER = path.join(SRC, 'components', 'help', 'HelpDrawer.vue')
const LAYOUT = path.join(SRC, 'layouts', 'MainLayout.vue')

describe('unsaved input is protected', () => {
  it('unsavedInput: every dialog with a form is a BaseModal', () => {
    const problems = walk(SRC, ['.vue'])
      .filter(file => file !== BASE_MODAL)
      .filter(file => /class="[^"]*\bmodal-overlay\b/.test(read(file)))
      .map(file => `${rel(file)}: own dialog (modal-overlay) without BaseModal`)
    expect(problems, report(problems, 'unsavedInput - these dialogs go around the question:',
      'Build the dialog with <BaseModal> - it takes care of ESC, focus and the question about input.')).toEqual([])
  })

  it('unsavedInput: asking for help (F1) never leaves the page or takes the focus out of a dialog', () => {
    const menu = read(HELP_MENU)
    const drawer = read(HELP_DRAWER)
    const problems = []
    if (!/toggleHelp\(pageHelp\.value\)/.test(menu) || !/openHelp\(pageHelp\.value\)/.test(menu)) {
      problems.push(`${rel(HELP_MENU)}: F1 and the help for a page no longer open the help beside the page (toggleHelp / openHelp)`)
    }
    for (const leaving of ['router.push', 'router.replace', 'location.assign', 'location.href =', ":to=\"{ path: '/help', hash"]) {
      if (menu.includes(leaving)) problems.push(`${rel(HELP_MENU)}: "${leaving}" leaves the page - input in an open dialog would be gone`)
    }
    if (!read(LAYOUT).includes('<HelpDrawer v-if="help.open.value" />')) {
      problems.push(`${rel(LAYOUT)}: the help drawer (HelpDrawer) is no longer shown beside the page`)
    }
    if (!drawer.includes(`if (!document.querySelector('[role="dialog"][aria-modal="true"]')) heading.value?.focus()`)) {
      problems.push(`${rel(HELP_DRAWER)}: the help takes the focus away from an open dialog - whoever keeps typing types into nowhere`)
    }
    expect(problems, report(problems, 'unsavedInput - wer mitten in einem Formular Hilfe aufruft, verliert seine Eingaben:',
      'F1 and the help for a page show the chapter in the drawer beside the page (composables/help/useHelpDrawer.js, components/help/HelpDrawer.vue).'))
      .toEqual([])
  })

  it('unsavedInput: the runner warns before a tab with unsaved answers is closed', () => {
    const runner = read(RUNNER)
    const problems = []
    if (!runner.includes('@input="markDirty" @change="markDirty"')) problems.push('the page no longer notices input (markDirty)')
    if (!runner.includes('useUnsaved(() => pageDirty.value && !isFinished.value, {')) problems.push('the page no longer registers unsaved answers (useUnsaved)')
    const guard = read(UNSAVED)
    for (const call of ['add', 'remove']) {
      if (!guard.includes(`window.${call}EventListener('beforeunload', warnOnClose)`)) problems.push(`beforeunload: ${call}EventListener is missing in useUnsaved.js`)
    }
    if (!read(ROUTER).includes('hasUnsaved() && !(await askBeforeLeaving())')) problems.push('a click in the menu no longer asks')
    expect(problems.map(problem => `${rel(RUNNER)}: ${problem}`),
      report(problems, 'unsavedInput - the runner would lose answers on a reload without a question:',
        'See useUnsaved in views/sessions/SessionRunnerView.vue and composables/useUnsaved.js.')).toEqual([])
  })
})
