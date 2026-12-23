import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import * as sfc from 'vue/compiler-sfc'
import {
  ADMIN_AREAS, ALL_AREAS, AREAS, CONTENT_AREAS, OWN_AREAS, STUDY_AREAS, STUDY_TABS, TAB_AREAS,
  anyAreasForPath, areaForPath, areaKey, compactLevels, completeLevels, grantAllows, roleLevel
} from '../../src/utils/permissions.js'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..')
const read = (file) => fs.readFileSync(path.join(ROOT, file), 'utf-8')
const locale = (language) => JSON.parse(read(`frontend/src/locales/${language}.json`))
const lookup = (object, dotted) => dotted.split('.').reduce((value, key) => value?.[key], object)

describe('areas of the rights', () => {
  it('the work of the lab and the administration are separate lists, the tabs of a study areas of their own', () => {
    expect(CONTENT_AREAS.concat(ADMIN_AREAS)).toEqual(AREAS)
    expect(ADMIN_AREAS).toEqual(['users', 'roles', 'settings', 'areas', 'backups', 'server', 'audit', 'test_centre'])
    expect(TAB_AREAS).toEqual(STUDY_TABS.map(tab => `studies.${tab}`))
    expect(ALL_AREAS).toEqual(AREAS.concat(TAB_AREAS))
    expect(STUDY_AREAS).toEqual(['studies', 'sessions', ...TAB_AREAS])
    expect(OWN_AREAS).toEqual(['sessions', 'subjects'])
  })

  it('a tab without a level of its own follows "studies", also when it says "inherit"', () => {
    expect(roleLevel({ studies: 'edit' }, 'studies.media')).toBe('edit')
    expect(roleLevel({ studies: 'edit', 'studies.media': 'inherit' }, 'studies.media')).toBe('edit')
    expect(roleLevel({ studies: 'edit', 'studies.media': 'view' }, 'studies.media')).toBe('view')
    expect(roleLevel({}, 'stimuli')).toBe('none')
  })

  it('the editor fills every area and stores only what differs from the default', () => {
    const full = completeLevels({ studies: 'view', 'studies.gallery': 'edit', 'sessions.own': true })
    expect(full.stimuli).toBe('none')
    expect(full['studies.media']).toBe('inherit')
    expect(full['studies.gallery']).toBe('edit')
    expect(full['sessions.own']).toBe(true)
    expect(full['subjects.own']).toBe(false)
    expect(compactLevels(full)).toEqual({ studies: 'view', 'studies.gallery': 'edit', 'sessions.own': true })
  })

  it('a study role reaches a tab of its study only', () => {
    const grants = [{ event: 3, group: null, levels: { 'studies.gallery': 'edit' } }]
    expect(grantAllows(grants, 'studies.gallery', 'edit', { event: 3 })).toBe(true)
    expect(grantAllows(grants, 'studies.gallery', 'edit', { event: 4 })).toBe(false)
    expect(grantAllows(grants, 'studies.media', 'edit', { event: 3 })).toBe(false)
  })

  it('pages of the administration belong to their own areas; the mail page to settings or audit', () => {
    expect(areaForPath('/admin/backups')).toBe('backups')
    expect(areaForPath('/admin/tests')).toBe('test_centre')
    expect(areaForPath('/admin/audit-log')).toBe('audit')
    expect(areaForPath('/sessions/import')).toBe('import')
    expect(areaForPath('/sessions/lsl')).toBe('biosignals')
    expect(areaForPath('/sessions/analysis/builder')).toBe('analyses')
    expect(anyAreasForPath('/admin/mail')).toEqual({ areas: ['settings', 'audit'], level: 'view' })
    expect(anyAreasForPath('/sessions/devices')).toEqual({ areas: ['biosignals', 'sessions'], level: 'view' })
  })

  it('text keys of tab areas use an underscore', () => {
    expect(areaKey('studies.media')).toBe('studies_media')
    for (const language of ['de', 'en']) {
      const texts = locale(language)
      for (const area of ALL_AREAS) {
        expect(lookup(texts, `auth.areas.${areaKey(area)}`), `${language} auth.areas.${area}`).toBeTruthy()
      }
      for (const area of AREAS) {
        expect(lookup(texts, `auth.area_desc.${areaKey(area)}`), `${language} auth.area_desc.${area}`).toBeTruthy()
      }
      for (const area of STUDY_AREAS) {
        expect(lookup(texts, `study_roles.area_desc.${areaKey(area)}`), `${language} study_roles.area_desc.${area}`).toBeTruthy()
      }
    }
  })
})

describe('pages that use the new rights', () => {
  it('the role editor and the study roles use one matrix; a copy stays within the own rights', () => {
    const editor = read('frontend/src/views/admin/RoleManagementView.vue')
    expect(editor).toContain('<RightsMatrix')
    expect(editor).toContain("auth.can('roles', 'edit')")
    expect(editor).toContain('withinOwn(completeLevels(permissions))')
    expect(read('frontend/src/components/domain/event/EventRolesTab.vue')).toContain('<RightsMatrix')
    const matrix = read('frontend/src/components/domain/RightsMatrix.vue')
    expect(matrix).toContain('data-testid="rights-tabs-toggle"')
    expect(matrix).toContain(':data-own="area"')
  })

  it('every tab of a study page asks for its own area', () => {
    const page = read('frontend/src/views/events/EventDetailView.vue')
    expect(page).toContain("const can = (part, level = 'edit') => auth.can(`studies.${part}`, level, { event: eventId })")
    for (const area of ['flow', 'groups', 'phases', 'devices', 'subjects', 'staff', 'roles', 'general', 'media', 'gallery']) expect(page, area).toContain(`'${area}'`)
  })

  it('backups, the outbox, the test page, import and biosignals ask for their areas', () => {
    const backups = read('frontend/src/views/admin/BackupView.vue')
    expect(backups).toContain("auth.can('backups', 'delete')")
    expect(backups).toContain('v-if="mayEdit" :href="downloadUrl(backup.name)"')
    const mail = read('frontend/src/views/admin/MailView.vue')
    expect(mail).toContain("auth.can('audit', 'view')")
    expect(read('frontend/src/views/admin/TestCentreView.vue')).toContain("auth.can('test_centre', 'edit')")
    expect(read('frontend/src/views/session/DataImportView.vue')).toContain("auth.can('import', 'edit')")
    expect(read('frontend/src/components/domain/lsl/LslSettingsPanel.vue')).toContain("auth.can('biosignals', 'edit')")
    const builder = read('frontend/src/views/analysis/AnalysisBuilderListView.vue')
    expect(builder).toContain("auth.can('analyses', 'edit')")
    expect(builder).toContain('const canAddons = canBuild')
  })

  it('accounts show their rights, role ends and the overview of a person', () => {
    expect(read('frontend/src/views/admin/UserManagementView.vue')).toContain('data-testid="rights-overview"')
    const account = read('frontend/src/views/auth/AccountView.vue')
    expect(account).toContain('data-testid="account-role-until"')
    expect(account).toContain("$t('admin.only_own')")
  })
})

describe('one framework, license and test window', () => {
  it('the project folder runs the same framework: no development label in title or header', () => {
    expect(read('frontend/src/App.vue')).not.toMatch(/development/)
    expect(read('frontend/src/layouts/MainLayout.vue')).not.toMatch(/development|dev-badge/)
    expect(read('frontend/src/composables/useAuth.js')).not.toMatch(/development/)
    for (const language of ['de', 'en']) {
      expect(locale(language).app, language).toBeUndefined()
      expect(JSON.stringify(locale(language))).not.toMatch(/Entwicklerkopie|Entwicklerfassung|development copy/)
    }
  })

  it('opening the test page may take longer than an ordinary request', () => {
    const page = read('frontend/src/views/admin/TestCentreView.vue')
    expect(page).toContain('timeout: OPEN_TIMEOUT_MS')
    expect(Number(page.match(/const OPEN_TIMEOUT_MS = (\d+)/)[1])).toBeGreaterThanOrEqual(30000)
  })

  it('the help menu names the license and links the source code', () => {
    const menu = read('frontend/src/components/tour/TourMenu.vue')
    expect(menu).toContain('data-testid="app-license"')
    expect(read('frontend/src/config/project.js')).toContain("'https://github.com/JulianVulpius/eeg-framework'")
    for (const language of ['de', 'en']) expect(locale(language).help.license).toMatch(/AGPL/)
    expect(read('LICENSE')).toContain('GNU AFFERO GENERAL PUBLIC LICENSE')
    expect(read('LICENSE').split('\n').length).toBe(662)
  })

  it('on Windows the test page is a window of its own that stays when the app closes', () => {
    const page = read('frontend/src/views/admin/TestCentreView.vue')
    expect(page).toContain("state.value?.own_window ? null : window.open('', '_blank')")
    expect(page).toContain('data-testid="tests-opened"')
    for (const language of ['de', 'en']) expect(locale(language).test_centre.opened_window, language).toBeTruthy()
  })
})

describe('no comments in the code', () => {
  const filesIn = (dir, endings) => fs.readdirSync(path.join(ROOT, dir), { withFileTypes: true }).flatMap(entry => {
    const relative = path.join(dir, entry.name)
    if (entry.isDirectory()) return entry.name === 'node_modules' ? [] : filesIn(relative, endings)
    return endings.some(ending => entry.name.endsWith(ending)) ? [relative] : []
  })
  const KEEP = /^\s*(eslint|global\b|@vite-ignore|istanbul|c8\b|@ts-|#__PURE__)/
  const jsComments = (code) => sfc.babelParse(code, { sourceType: 'module', plugins: ['jsx'] }).comments
    .filter(comment => !KEEP.test(comment.value)).length
  const templateComments = (node) => (node.type === 3 ? 1 : 0) +
    [...(node.children || []), ...(node.branches || [])].reduce((sum, child) => sum + templateComments(child), 0)

  it('the web app carries no comments - the reasons are in docs/ENTWICKLUNG.md and docs/ai', () => {
    const found = []
    for (const file of filesIn('frontend/src', ['.vue', '.js', '.css'])) {
      const text = read(file)
      let count = 0
      if (file.endsWith('.js')) count = jsComments(text)
      else if (file.endsWith('.css')) count = (text.match(/\/\*/g) || []).length
      else {
        const { descriptor } = sfc.parse(text)
        for (const block of [descriptor.script, descriptor.scriptSetup].filter(Boolean)) count += jsComments(block.content)
        if (descriptor.template) count += templateComments(descriptor.template.ast)
        for (const style of descriptor.styles) count += (style.content.match(/\/\*/g) || []).length
      }
      if (count) found.push(`${file}: ${count}`)
    }
    expect(found).toEqual([])
    expect(read('docs/ENTWICKLUNG.md')).toContain('## 3. Rights')
  })
})
