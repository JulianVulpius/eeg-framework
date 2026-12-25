<template>
  <div class="text-block-card">
    <div class="content" v-html="sanitizedContent"></div>
    
    </div>
</template>

<script setup>
import { computed } from 'vue'
import DOMPurify from 'dompurify'
import { toQuill2Html } from '@/utils/editorHtml'

const props = defineProps({
  parameters: { type: Object, default: () => ({}) }
})

const sanitizedContent = computed(() => {
  const rawText = props.parameters.text || props.parameters.content || '...'
  return DOMPurify.sanitize(toQuill2Html(rawText))
})

const submit = async () => {
  return true
}

defineExpose({ submit })
</script>

<style scoped>
.text-block-card { background: var(--surface); padding: 30px; border-radius: var(--radius-lg); box-shadow: var(--shadow-md); }
.content { font-size: var(--fs-lg); line-height: 1.6; color: var(--text); } 

.content { counter-reset: list-0 list-1 list-2 list-3; }
.content :deep(p), .content :deep(h1), .content :deep(h2), .content :deep(h3) { counter-set: list-0 list-1 list-2 list-3; }
.content :deep(li[data-list]) { list-style-type: none; counter-set: list-1 list-2 list-3; }
.content :deep(li[data-list].ql-indent-1) { counter-set: list-2 list-3; }
.content :deep(li[data-list].ql-indent-2) { counter-set: list-3; }
.content :deep(li[data-list].ql-indent-3) { counter-set: none; }
@supports not (counter-set: none) {
  .content :deep(p), .content :deep(h1), .content :deep(h2), .content :deep(h3) { counter-reset: list-0 list-1 list-2 list-3; }
  .content :deep(li[data-list]) { counter-reset: list-1 list-2 list-3; }
  .content :deep(li[data-list].ql-indent-1) { counter-reset: list-2 list-3; }
  .content :deep(li[data-list].ql-indent-2) { counter-reset: list-3; }
  .content :deep(li[data-list].ql-indent-3) { counter-reset: none; }
}
.content :deep(li[data-list])::before {
  display: inline-block; width: 1.2em; margin-left: -1.5em; margin-right: 0.3em; text-align: right; white-space: nowrap;
}
.content :deep(li[data-list="bullet"])::before { content: '\2022'; }
.content :deep(li[data-list="checked"])::before,
.content :deep(li[data-list="unchecked"])::before {
  content: ''; width: 1em; height: 1em; margin-left: -1.3em; vertical-align: -0.15em; background-color: currentColor;
  -webkit-mask: var(--check-box) no-repeat center / contain; mask: var(--check-box) no-repeat center / contain;
}
.content :deep(li[data-list="checked"]) { --check-box: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M7 4.5h10a2.5 2.5 0 0 1 2.5 2.5v10a2.5 2.5 0 0 1 -2.5 2.5h-10a2.5 2.5 0 0 1 -2.5 -2.5v-10a2.5 2.5 0 0 1 2.5 -2.5z'/%3E%3Cpath d='M8.5 12.2l2.5 2.5 4.7-5'/%3E%3C/svg%3E"); }
.content :deep(li[data-list="unchecked"]) { --check-box: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M7 4.5h10a2.5 2.5 0 0 1 2.5 2.5v10a2.5 2.5 0 0 1 -2.5 2.5h-10a2.5 2.5 0 0 1 -2.5 -2.5v-10a2.5 2.5 0 0 1 2.5 -2.5z'/%3E%3C/svg%3E"); }
.content :deep(li[data-list="ordered"]) { counter-increment: list-0; }
.content :deep(li[data-list="ordered"])::before { content: counter(list-0, decimal) '.'; }
.content :deep(li[data-list="ordered"].ql-indent-1) { counter-increment: list-1; }
.content :deep(li[data-list="ordered"].ql-indent-1)::before { content: counter(list-1, lower-alpha) '.'; }
.content :deep(li[data-list="ordered"].ql-indent-2) { counter-increment: list-2; }
.content :deep(li[data-list="ordered"].ql-indent-2)::before { content: counter(list-2, lower-roman) '.'; }
.content :deep(li[data-list="ordered"].ql-indent-3) { counter-increment: list-3; }
.content :deep(li[data-list="ordered"].ql-indent-3)::before { content: counter(list-3, decimal) '.'; }
.content :deep(.ql-ui) { display: none; }
.content :deep(.ql-align-center) { text-align: center; }
.content :deep(.ql-align-right) { text-align: right; }
.content :deep(.ql-align-justify) { text-align: justify; }
.content :deep(.ql-indent-1) { padding-left: 3em; }
.content :deep(.ql-indent-2) { padding-left: 6em; }
.content :deep(.ql-indent-3) { padding-left: 9em; }
</style>
