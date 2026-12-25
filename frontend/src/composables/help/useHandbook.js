import DOMPurify from 'dompurify'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { renderMarkdown } from '@/utils/help/markdown'
import { docImage } from '@/utils/help/docImages'
import german from '../../../../docs/HANDBUCH.md?raw'
import english from '../../../../docs/MANUAL.md?raw'

export const manualSource = (locale) => (locale === 'de' ? german : english)

export function useHandbook () {
  const { t, locale } = useI18n()
  const sections = computed(() =>
    renderMarkdown(manualSource(locale.value), { fileTitle: (file) => t('handbook.file_hint', { file }), image: docImage }).map((section) => ({
      ...section,
      html: DOMPurify.sanitize(section.html, { ADD_ATTR: ['target'] })
    }))
  )
  const chapters = computed(() => sections.value.filter(section => section.title))
  return { sections, chapters }
}
