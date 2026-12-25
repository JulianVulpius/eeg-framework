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
  it('unsavedInput: the dialog notices input in a form and asks before it closes', () => {
    const modal = read(BASE_MODAL)
    const problems = []
    if (!/if \(!props\.confirmDiscard \|\| !event\.target\?\.closest\?\.\('form'\)\) return\s+dirty\.value = true/.test(modal)) {
      problems.push(`${rel(BASE_MODAL)}: Eingaben in einem Formular werden nicht mehr bemerkt (onEdit)`)
    }
    if (!/@input="onEdit"\s+@change="onEdit"/.test(modal)) {
      problems.push(`${rel(BASE_MODAL)}: der Dialog hört nicht mehr auf @input und @change`)
    }
    if (!/const requestClose = async \(\) => \{\s+if \(!dirty\.value\) \{\s+emit\('close'\)/.test(modal)) {
      problems.push(`${rel(BASE_MODAL)}: requestClose schließt nicht mehr nur ohne Eingaben sofort`)
    }
    for (const direct of ['@click.self="$emit(\'close\')"', '@click="$emit(\'close\')"']) {
      if (modal.includes(direct)) problems.push(`${rel(BASE_MODAL)}: ${direct} schließt ohne Rückfrage`)
    }
    expect(problems, report(problems, 'unsavedInput - ein Dialog würde Eingaben ohne Rückfrage verwerfen:',
      'ESC, ✕ und der Klick neben den Dialog müssen über requestClose() gehen (components/ui/BaseModal.vue).'))
      .toEqual([])
  })

  it('unsavedInput: every dialog with a form is a BaseModal', () => {
    const problems = walk(SRC, ['.vue'])
      .filter(file => file !== BASE_MODAL)
      .filter(file => /class="[^"]*\bmodal-overlay\b/.test(read(file)))
      .map(file => `${rel(file)}: eigener Dialog (modal-overlay) ohne BaseModal`)
    expect(problems, report(problems, 'unsavedInput - diese Dialoge umgehen die Rückfrage:',
      'Den Dialog mit <BaseModal> bauen - dort sind ESC, Fokus und die Rückfrage bei Eingaben geregelt.')).toEqual([])
  })

  it('unsavedInput: asking for help (F1) never leaves the page or takes the focus out of a dialog', () => {
    const menu = read(HELP_MENU)
    const drawer = read(HELP_DRAWER)
    const problems = []
    if (!/toggleHelp\(pageHelp\.value\)/.test(menu) || !/openHelp\(pageHelp\.value\)/.test(menu)) {
      problems.push(`${rel(HELP_MENU)}: F1 und "Hilfe zu dieser Seite" öffnen die Hilfe nicht mehr neben der Seite (toggleHelp / openHelp)`)
    }
    for (const leaving of ['router.push', 'router.replace', 'location.assign', 'location.href =', ":to=\"{ path: '/help', hash"]) {
      if (menu.includes(leaving)) problems.push(`${rel(HELP_MENU)}: "${leaving}" verlässt die Seite - Eingaben in einem offenen Dialog wären weg`)
    }
    if (!read(LAYOUT).includes('<HelpDrawer v-if="help.open.value" />')) {
      problems.push(`${rel(LAYOUT)}: die Hilfeleiste (HelpDrawer) wird nicht mehr neben der Seite gezeigt`)
    }
    if (!drawer.includes(`if (!document.querySelector('[role="dialog"][aria-modal="true"]')) heading.value?.focus()`)) {
      problems.push(`${rel(HELP_DRAWER)}: die Hilfe nimmt einem offenen Dialog den Fokus weg - wer weitertippt, tippt ins Leere`)
    }
    expect(problems, report(problems, 'unsavedInput - wer mitten in einem Formular Hilfe aufruft, verliert seine Eingaben:',
      'F1 und "Hilfe zu dieser Seite" zeigen das Kapitel in der Leiste neben der Seite (composables/help/useHelpDrawer.js, components/help/HelpDrawer.vue).'))
      .toEqual([])
  })

  it('unsavedInput: the runner warns before a tab with unsaved answers is closed', () => {
    const runner = read(RUNNER)
    const problems = []
    if (!runner.includes('@input="markDirty" @change="markDirty"')) problems.push('die Seite bemerkt Eingaben nicht mehr (markDirty)')
    if (!runner.includes('useUnsaved(() => pageDirty.value && !isFinished.value, {')) problems.push('die Seite meldet ungespeicherte Antworten nicht mehr an (useUnsaved)')
    const guard = read(UNSAVED)
    for (const call of ['add', 'remove']) {
      if (!guard.includes(`window.${call}EventListener('beforeunload', warnOnClose)`)) problems.push(`beforeunload: ${call}EventListener fehlt in useUnsaved.js`)
    }
    if (!read(ROUTER).includes('hasUnsaved() && !(await askBeforeLeaving())')) problems.push('ein Klick im Menü fragt nicht mehr nach')
    expect(problems.map(problem => `${rel(RUNNER)}: ${problem}`),
      report(problems, 'unsavedInput - der Runner würde Antworten beim Neuladen ohne Rückfrage verlieren:',
        'Siehe useUnsaved in views/sessions/SessionRunnerView.vue und composables/useUnsaved.js.')).toEqual([])
  })
})
