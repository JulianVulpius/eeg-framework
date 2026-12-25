import DOMPurify from 'dompurify'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import api from '@/services/api'
import { renderMarkdown } from '@/utils/markdown'
import { docImage } from '@/utils/docImages'
import { GUIDES, buildGuideHtml, guideFile, guideKey, guideTitle, isLabGuide, labGuideEntry, labGuideNumber, labGuideSource } from '@/utils/guides'

const FILES = import.meta.glob('../../../docs/anleitungen/*.md', { query: '?raw', import: 'default', eager: true })
const SOURCES = Object.fromEntries(Object.entries(FILES).map(([path, text]) => [path.split('/').pop(), text]))

export const guideSource = (id, locale) => SOURCES[guideFile(id, locale)] || SOURCES[guideFile(id, 'de')] || ''

export function useGuides () {
  const { t, locale } = useI18n()

  const labRows = ref([])
  const labState = ref('idle')
  const loadLab = async () => {
    labState.value = 'loading'
    try {
      const response = await api.get('lab-guides/', { hideToast: true })
      labRows.value = Array.isArray(response.data) ? response.data : (response.data?.results || [])
      labState.value = 'ready'
    } catch {
      labRows.value = []
      labState.value = 'error'
    }
  }
  const labRow = (id) => labRows.value.find(row => row.id === labGuideNumber(id)) || null
  const sourceOf = (id) => {
    if (!isLabGuide(id)) return guideSource(id, locale.value)
    return labRow(id) ? labGuideSource(labRow(id)) : ''
  }

  const renderSource = (source) => renderMarkdown(source, { fileTitle: (file) => t('handbook.file_hint', { file }), image: docImage })
    .map(section => ({ ...section, html: DOMPurify.sanitize(section.html, { ADD_ATTR: ['target'] }) }))
  const render = (id) => renderSource(sourceOf(id))

  const guides = computed(() => [
    ...GUIDES.map(guide => {
      const source = guideSource(guide.id, locale.value)
      const key = guideKey(guide.id)
      return {
        ...guide,
        title: guideTitle(source) || guide.id,
        text: t(`guides.items.${key}.text`),
        audience: t(`guides.items.${key}.for`),
        plain: source
      }
    }),
    ...labRows.value.map(labGuideEntry)
  ])

  const fileOf = (id, version = '') => {
    const title = isLabGuide(id) ? (labRow(id)?.title || id) : (guideTitle(guideSource(id, locale.value)) || id)
    const footer = t(isLabGuide(id) ? 'guides.lab.file_footer' : 'guides.file_footer', { version: version || '-' })
    return { title, html: buildGuideHtml({ title, sections: render(id), language: locale.value, footer }) }
  }

  return { guides, render, renderSource, fileOf, labState, loadLab, labRow }
}
