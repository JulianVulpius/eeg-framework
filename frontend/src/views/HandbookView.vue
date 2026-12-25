<template>
  <div class="handbook-view">
    <div class="handbook-head">
      <div>
        <h1 class="page-title">{{ $t('handbook.title') }}</h1>
        <p class="page-lead">{{ $t('handbook.hint') }}</p>
      </div>
      <input
        v-model.trim="query" type="search" class="form-control handbook-search" :placeholder="$t('handbook.search')"
        :aria-label="$t('handbook.search')"
      />
    </div>

    <div class="handbook-layout">
      <nav class="card handbook-toc" :aria-label="$t('handbook.contents')">
        <details :open="!narrow">
          <summary class="toc-title">{{ $t('handbook.contents') }}</summary>
          <ul>
            <li v-for="chapter in chapters" :key="chapter.id" :class="{ dim: words.length && !hits.has(chapter.id) }">
              <a :href="`#${chapter.id}`" @click.prevent="choose($event, chapter.id)">{{ chapter.title }}</a>
            </li>
          </ul>
        </details>
      </nav>
      <article class="card handbook-text" @click="openAnchor">
        <p v-if="words.length && !shown.length" class="empty-state">{{ $t('handbook.no_hits', { q: query }) }}</p>
        <p v-else-if="words.length" class="hint mt-0" role="status">{{ $t('handbook.hits', { n: shown.length }) }}</p>
        <section v-for="section in shown" :key="section.id" class="md" v-html="section.html"></section>
      </article>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useHandbook } from '@/composables/useHandbook'

const route = useRoute()
const router = useRouter()
const query = ref('')

const { sections, chapters } = useHandbook()

const words = computed(() => query.value.toLowerCase().split(/\s+/).filter(Boolean))
const hits = computed(() => new Set(sections.value
  .filter(section => words.value.every(word => section.text.includes(word))).map(section => section.id)))
const shown = computed(() => (words.value.length ? sections.value.filter(section => hits.value.has(section.id)) : sections.value))

const calm = () => !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
let written = ''
const jump = async (id, glide = true) => {
  if (words.value.length && !hits.value.has(id)) query.value = ''
  await nextTick()
  document.getElementById(id)?.scrollIntoView({ behavior: glide && !calm() ? 'smooth' : 'auto', block: 'start' })
  if (route.hash !== `#${id}`) {
    written = `#${id}`
    router.replace({ hash: written })
  }
}

const narrow = !!window.matchMedia?.('(max-width: 900px)').matches
const choose = (event, id) => {
  if (narrow) event.currentTarget.closest('details')?.removeAttribute('open')
  jump(id)
}

const anchorOf = (hash) => {
  const id = String(hash || '').replace(/^#/, '')
  try { return decodeURIComponent(id) } catch { return id }
}

const openAnchor = (event) => {
  const anchor = event.target instanceof Element ? event.target.closest('a[href^="#"]') : null
  if (!anchor) return
  event.preventDefault()
  jump(anchorOf(anchor.getAttribute('href')))
}

onMounted(() => {
  if (route.hash) jump(anchorOf(route.hash), false)
})
watch(() => route.hash, (hash) => {
  if (hash && hash !== written) jump(anchorOf(hash))
  written = ''
})
</script>

<style scoped>
.handbook-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: var(--space-3);
  margin-bottom: var(--space-3); }
.handbook-search { width: min(320px, 100%); }
.handbook-layout { display: grid; grid-template-columns: 250px minmax(0, 1fr); gap: var(--space-4); align-items: start; }
.handbook-toc { position: sticky; top: var(--space-3); padding: var(--space-3); max-height: calc(100vh - 120px); overflow: auto; }
.toc-title { font-size: var(--fs-sm); font-weight: var(--fw-semibold); cursor: pointer; }
.handbook-toc ul { list-style: none; margin: 0; padding: var(--space-2) 0 0; display: flex; flex-direction: column; gap: 2px; }
.handbook-toc a { display: block; padding: 4px 6px; border-radius: var(--radius); color: var(--text); text-decoration: none; font-size: var(--fs-sm);
  }
.handbook-toc a:hover, .handbook-toc a:focus-visible { background: var(--surface-2); }
.handbook-toc .dim a { color: var(--text-muted); }
.handbook-text { padding: var(--space-5); max-width: 980px; }
.mt-0 { margin-top: 0; }

.md :deep(h1) { font-size: var(--fs-xl); margin: 0 0 var(--space-3); }
.md :deep(h2) { font-size: var(--fs-lg); margin: var(--space-5) 0 var(--space-2); padding-top: var(--space-2); scroll-margin-top: var(--space-4); }
.md :deep(h3) { font-size: var(--fs-md); margin: var(--space-4) 0 var(--space-2); }
.md :deep(p), .md :deep(li) { line-height: 1.55; max-width: 80ch; }
.md :deep(ul), .md :deep(ol) { padding-left: 1.4em; }
.md :deep(li) { margin-bottom: 4px; }
.md :deep(code), .md :deep(.md-file) { font-family: var(--font-mono); font-size: 0.92em; background: var(--surface-2); padding: 1px 4px;
  border-radius: 4px; }
.md :deep(.md-file) { cursor: help; border-bottom: 1px dotted var(--text-muted); }
.md :deep(.md-file code) { background: none; padding: 0; }
.md :deep(.md-image) { display: block; max-width: 100%; height: auto; margin: 0.6rem 0; border: 1px solid var(--border); border-radius: 8px; }
.md :deep(blockquote) { margin: var(--space-3) 0; padding: var(--space-2) var(--space-3); border-left: 3px solid var(--accent);
  background: var(--accent-subtle); border-radius: var(--radius); }
.md :deep(blockquote p) { margin: 0; }
.md :deep(hr) { border: none; border-top: 1px solid var(--border); margin: var(--space-4) 0; }
.md :deep(.table-container) { margin: var(--space-2) 0 var(--space-3); }

@media (max-width: 900px) {
  .handbook-layout { grid-template-columns: minmax(0, 1fr); }
  .handbook-toc { position: static; max-height: none; }
}
</style>
