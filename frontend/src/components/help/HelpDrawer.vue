<template>
  <aside ref="root" class="help-drawer" :aria-label="$t('help.drawer_title')" data-testid="help-drawer" @keydown.esc.stop="close">
    <header class="drawer-head">
      <h2 ref="heading" class="drawer-title" tabindex="-1"><AppIcon name="book" :size="18" /> {{ $t('help.drawer_title') }}</h2>
      <button type="button" class="btn btn-ghost drawer-close" :aria-label="$t('help.drawer_close')" :title="$t('help.drawer_close')"
              data-testid="help-drawer-close" @click="close">
        <AppIcon name="x" :size="18" />
      </button>
    </header>
    <div class="drawer-tools">
      <label class="sr-only" for="help-drawer-chapter">{{ $t('help.drawer_chapter') }}</label>
      <select id="help-drawer-chapter" v-model="current" class="form-control" data-testid="help-drawer-chapter">
        <option v-for="chapter in chapters" :key="chapter.id" :value="chapter.id">{{ chapter.title }}</option>
      </select>
      <a :href="fullHref" target="_blank" rel="noopener" class="drawer-full" data-testid="help-drawer-full">{{ $t('help.drawer_full') }}</a>
    </div>
    <article ref="text" class="drawer-text md" data-testid="help-drawer-text" tabindex="0" :aria-label="section?.title" @click="openAnchor"
             v-html="section?.html || ''"></article>
    <p class="drawer-foot">{{ $t('help.drawer_hint') }}</p>
  </aside>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useRouter } from 'vue-router'
import { useHandbook } from '@/composables/useHandbook'
import { useHelpDrawer } from '@/composables/useHelpDrawer'

const router = useRouter()
const { chapters } = useHandbook()
const { anchor, closeHelp } = useHelpDrawer()
const root = ref(null)
const heading = ref(null)
const text = ref(null)

const chapterOf = (id) => chapters.value.find(chapter => chapter.id === id) ||
  chapters.value.find(chapter => chapter.html.includes(` id="${id}"`)) || null
const current = ref('')
const section = computed(() => chapters.value.find(chapter => chapter.id === current.value) || chapters.value[0] || null)
const fullHref = computed(() => router.resolve({ path: '/help', hash: section.value ? `#${section.value.id}` : '' }).href)

const show = async (id) => {
  const chapter = chapterOf(id) || chapters.value[0]
  if (!chapter) return
  current.value = chapter.id
  await nextTick()
  const inside = id && id !== chapter.id ? text.value?.querySelector(`[id="${CSS.escape(id)}"]`) : null
  if (inside) inside.scrollIntoView({ block: 'start' })
  else if (text.value) text.value.scrollTop = 0
}
watch(anchor, (id) => show(id))
watch(current, async () => {
  await nextTick()
  if (text.value) text.value.scrollTop = 0
})

const openAnchor = (event) => {
  const link = event.target instanceof Element ? event.target.closest('a[href^="#"]') : null
  if (!link) return
  event.preventDefault()
  let id = String(link.getAttribute('href') || '').slice(1)
  try { id = decodeURIComponent(id) } catch {}
  show(id).then(() => text.value?.focus({ preventScroll: true }))
}

let before = null
const close = () => closeHelp()
onMounted(async () => {
  before = document.activeElement
  document.documentElement.classList.add('help-open')
  await show(anchor.value)
  if (!document.querySelector('[role="dialog"][aria-modal="true"]')) heading.value?.focus()
})
onBeforeUnmount(() => {
  document.documentElement.classList.remove('help-open')
  if (root.value?.contains(document.activeElement) && before && document.contains(before) && typeof before.focus === 'function') before.focus()
  before = null
})
</script>

<style scoped>
.help-drawer {
  position: relative; z-index: 1500; flex: 0 0 var(--help-width); display: flex; flex-direction: column; min-width: 0;
  height: 100vh; background: var(--surface); border-left: 1px solid var(--border); box-shadow: -6px 0 18px rgba(0, 0, 0, 0.08);
}
.drawer-head { display: flex; align-items: center; justify-content: space-between; gap: var(--space-2);
  padding: var(--space-3) var(--space-3) var(--space-2) var(--space-4); border-bottom: 1px solid var(--border); }
.drawer-title { margin: 0; font-size: var(--fs-md); }
.drawer-title:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; border-radius: var(--radius); }
.drawer-close { width: 34px; height: 34px; padding: 0; font-size: var(--fs-xl); line-height: 1; }
.drawer-tools { display: flex; flex-direction: column; gap: var(--space-2); padding: var(--space-3) var(--space-4) var(--space-2); }
.drawer-full { font-size: var(--fs-sm); align-self: flex-start; }
.drawer-text { flex: 1 1 auto; overflow: auto; padding: 0 var(--space-4) var(--space-3); }
.drawer-text:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
.drawer-foot { margin: 0; padding: var(--space-2) var(--space-4); border-top: 1px solid var(--border); font-size: var(--fs-sm);
  color: var(--text-muted); }

.md :deep(h1) { font-size: var(--fs-lg); margin: 0 0 var(--space-3); }
.md :deep(h2) { font-size: var(--fs-md); margin: var(--space-2) 0 var(--space-2); }
.md :deep(h3) { font-size: var(--fs-base, 1rem); margin: var(--space-4) 0 var(--space-2); }
.md :deep(p), .md :deep(li) { line-height: 1.55; }
.md :deep(ul), .md :deep(ol) { padding-left: 1.3em; }
.md :deep(li) { margin-bottom: 4px; }
.md :deep(code), .md :deep(.md-file) { font-family: var(--font-mono); font-size: 0.92em; background: var(--surface-2); padding: 1px 4px;
  border-radius: 4px; overflow-wrap: anywhere; }
.md :deep(.md-file) { cursor: help; border-bottom: 1px dotted var(--text-muted); }
.md :deep(.md-file code) { background: none; padding: 0; }
.md :deep(.md-image) { display: block; max-width: 100%; height: auto; margin: 0.6rem 0; border: 1px solid var(--border); border-radius: 8px; }
.md :deep(blockquote) { margin: var(--space-3) 0; padding: var(--space-2) var(--space-3); border-left: 3px solid var(--accent);
  background: var(--accent-subtle); border-radius: var(--radius); }
.md :deep(blockquote p) { margin: 0; }
.md :deep(hr) { border: none; border-top: 1px solid var(--border); margin: var(--space-4) 0; }
.md :deep(.table-container) { margin: var(--space-2) 0 var(--space-3); overflow-x: auto; }
.md :deep(th), .md :deep(td) { padding: 6px 8px; font-size: var(--fs-sm); vertical-align: top; }

@media (max-width: 1100px) {
  .help-drawer { position: fixed; top: 0; right: 0; bottom: 0; width: min(440px, 100vw); flex: none; box-shadow: -10px 0 30px rgba(0, 0, 0, 0.25); }
}
</style>
