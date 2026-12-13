import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { LEARNING_PATH, TOURS, stepKeys } from '@/utils/tours'
import { CATEGORY_USES, categoryInfoKey, categoryUse } from '@/utils/categoryInfo'
import { categoryPages, extraPages, menuStructure, quickActions } from '@/config/menuConfig'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const locale = (name) => JSON.parse(fs.readFileSync(path.resolve(HERE, '..', '..', 'src', 'locales', `${name}.json`), 'utf8'))
const lookup = (data, key) => key.split('.').reduce((node, part) => (node == null ? undefined : node[part]), data)
const NEW = ['masterdata', 'categories', 'stimuli', 'triggers']
const MORE = ['take_home', 'heartrate', 'account']
const tour = (id) => TOURS.find(item => item.id === id)

describe('tours of master data, categories, stimuli and triggers (iteration 33)', () => {
  it('exist, show only (no practice, nothing to edit) and explain their pages', () => {
    for (const id of NEW) {
      expect(tour(id), id).toBeTruthy()
      expect(tour(id).edit, id).toBeUndefined()
      expect(tour(id).pages.length, id).toBeGreaterThan(0)
      expect(LEARNING_PATH, id).not.toContain(id)
    }
  })

  it('every step has a title and a text in German and English', () => {
    const missing = []
    for (const lang of ['de', 'en']) {
      const data = locale(lang)
      for (const id of [...NEW, ...MORE, 'basics', 'admin']) {
        for (const key of [`tour.${id}.title`, `tour.${id}.desc`]) if (!lookup(data, key)) missing.push(`${lang}: ${key}`)
        for (const step of tour(id).steps) {
          const keys = stepKeys(id, step)
          for (const key of [keys.title, keys.body]) if (!lookup(data, key)) missing.push(`${lang}: ${key}`)
        }
      }
    }
    expect(missing).toEqual([])
  })

  it('the tours of the remaining pages explain their pages, show only', () => {
    for (const id of MORE) {
      expect(tour(id), id).toBeTruthy()
      expect(tour(id).edit, id).toBeUndefined()
      expect(tour(id).pages.length, id).toBeGreaterThan(0)
    }
    for (const key of ['signpost', 'search', 'fullscreen']) expect(tour('basics').steps.some(step => step.key === key), key).toBe(true)
    expect(tour('admin').steps.some(step => step.route === '/admin/mail')).toBe(true)
  })

  it('every page of the menu, the quick start and the account is opened by a tour', () => {
    const routes = new Set()
    for (const item of TOURS) {
      if (item.needs) routes.add(item.needs)
      for (const step of item.steps) if (typeof step.route === 'string') routes.add(step.route.split('?')[0])
    }
    const explained = (route) => route.startsWith('/categories/') || ['/masterdata/manufacturers', '/masterdata/component-types', '/help', '/'].includes(route)
    const pages = [...menuStructure.flatMap(area => area.items.map(entry => entry.route)), ...quickActions.map(entry => entry.route),
      ...extraPages.map(entry => entry.route)]
    expect(pages.filter(route => !routes.has(route) && !explained(route))).toEqual([])
  })

  it('every area of the menu has a tour that opens one of its pages', () => {
    const routes = new Set()
    for (const item of TOURS) {
      if (item.needs) routes.add(item.needs)
      for (const step of item.steps) if (typeof step.route === 'string') routes.add(step.route)
    }
    const without = menuStructure.filter(area => !area.items.some(entry => routes.has(entry.route))).map(area => area.id)
    expect(without).toEqual([])
  })
})

describe('the hint above a list of categories (iteration 33)', () => {
  const kinds = categoryPages.map(item => item.route.replace('/categories/', ''))

  it('knows every list of the menu and points to pages of the menu', () => {
    expect(kinds.filter(kind => !categoryUse(kind))).toEqual([])
    const pages = new Set(menuStructure.flatMap(area => area.items.map(item => item.route)))
    const nowhere = Object.entries(CATEGORY_USES).filter(([, use]) => use.route && !pages.has(use.route)).map(([kind]) => kind)
    expect(nowhere).toEqual([])
    expect(categoryInfoKey('metadata-group')).toBe('categories_info.metadata_group')
    expect(categoryUse('unbekannt')).toBeNull()
  })

  it('has a text for every list in German and English, and the names of the linked pages', () => {
    const missing = []
    for (const lang of ['de', 'en']) {
      const data = locale(lang)
      for (const kind of kinds) {
        if (!lookup(data, categoryInfoKey(kind))) missing.push(`${lang}: ${categoryInfoKey(kind)}`)
        const use = categoryUse(kind)
        if (use.labelKey && !lookup(data, use.labelKey)) missing.push(`${lang}: ${use.labelKey}`)
      }
      for (const key of ['categories_info.used', 'categories_info.metadata_group_note', 'categories_info.generic_recording_note']) {
        if (!lookup(data, key)) missing.push(`${lang}: ${key}`)
      }
      for (const page of ['locations', 'device_models', 'manufacturers', 'frequency_bands', 'eeg_channels', 'component_types']) {
        if (!lookup(data, `masterdata_hints.${page}`)) missing.push(`${lang}: masterdata_hints.${page}`)
      }
    }
    expect(missing).toEqual([])
  })
})

describe('no list of functions any more (iteration 33, removed when the help was tidied up)', () => {
  const file = (name) => path.resolve(HERE, '..', '..', 'src', name)

  it('the dialog, its data and its switch are gone', () => {
    for (const name of ['components/help/DiscoverDialog.vue', 'utils/features.js', 'composables/useDiscover.js']) {
      expect(fs.existsSync(file(name)), name).toBe(false)
    }
    expect(fs.readFileSync(file('layouts/MainLayout.vue'), 'utf8')).not.toMatch(/Discover/)
    for (const lang of ['de', 'en']) expect(locale(lang).discover, lang).toBeUndefined()
  })
})
