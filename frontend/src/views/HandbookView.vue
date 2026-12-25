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
import { useHandbook } from '@/composables/help/useHandbook'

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

@media (max-width: 900px) {
  .handbook-layout { grid-template-columns: minmax(0, 1fr); }
  .handbook-toc { position: static; max-height: none; }
}
</style>
