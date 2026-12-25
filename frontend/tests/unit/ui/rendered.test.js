import { describe, expect, it } from 'vitest'
import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { createI18n } from 'vue-i18n'
import { createMemoryHistory, createRouter } from 'vue-router'
import de from '@/locales/de.json'
import en from '@/locales/en.json'
import BaseTabs from '@/components/ui/BaseTabs.vue'
import BackupView from '@/views/admin/BackupView.vue'

async function render (component, props = {}, locale = 'de') {
  const app = createSSRApp({ render: () => h(component, props) })
  app.use(createI18n({ legacy: false, locale, fallbackLocale: 'de', messages: { de, en }, missingWarn: false, fallbackWarn: false }))
  app.use(createRouter({ history: createMemoryHistory(), routes: [{ path: '/:any(.*)*', component: { render: () => null } }] }))
  return renderToString(app)
}

const tags = (html, pattern) => [...html.matchAll(pattern)].map(match => match[0])

describe('BaseTabs: tabs a screen reader knows as tabs', () => {
  const tabs = [{ key: 'general', label: 'Allgemein' }, { key: 'groups', label: 'Gruppen' }, { key: 'roles', label: 'Rollen' }]

  it('renders a tablist with tabs, the chosen one selected and the only one in the tab order', async () => {
    const html = await render(BaseTabs, { tabs, modelValue: 'groups', label: 'Bereiche der Studie', idPrefix: 'study' })
    expect(html).toContain('role="tablist"')
    expect(html).toContain('aria-label="Bereiche der Studie"')
    const buttons = tags(html, /<button[^>]*>/g)
    expect(buttons).toHaveLength(3)
    expect(buttons.every(tag => tag.includes('role="tab"') && tag.includes('aria-controls="study-panel"'))).toBe(true)
    expect(buttons.map(tag => /aria-selected="(\w+)"/.exec(tag)[1])).toEqual(['false', 'true', 'false'])
    expect(buttons.map(tag => /tabindex="(-?\d)"/.exec(tag)[1])).toEqual(['-1', '0', '-1'])
    expect(buttons.map(tag => /id="([^"]+)"/.exec(tag)[1])).toEqual(['study-tab-general', 'study-tab-groups', 'study-tab-roles'])
    expect(html).toContain('>Gruppen<')
  })
})

describe('the backups page as it is drawn', () => {
  it('starts with its title and holds the automatic backups itself, loading the list', async () => {
    const html = await render(BackupView)
    expect(html).toMatch(/<h1[^>]*>Sicherungen<\/h1>/)
    expect(html).not.toContain('href="/admin/settings"')
    expect(html).toContain('Wird geladen …')
  })
})
