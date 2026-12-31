import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { renderMarkdown } from '@/utils/help/markdown'
import { docImage } from '@/utils/help/docImages'
import { safeHtml } from '@/utils/ui/safeHtml'
import german from '../../../../docs/MANUAL.de.md?raw'
import english from '../../../../docs/MANUAL.md?raw'

const manualSource = (locale) => (locale === 'de' ? german : english)

export function useHandbook () {
  const { t, locale } = useI18n()
  const sections = computed(() =>
    renderMarkdown(manualSource(locale.value), { fileTitle: (file) => t('handbook.file_hint', { file }), image: docImage }).map((section) => ({
      ...section,
      html: safeHtml(section.html)
    }))
  )
  const chapters = computed(() => sections.value.filter(section => section.title))
  return { sections, chapters }
}
