<script setup lang="ts">
import { computed } from 'vue'
import { renderMarkdown } from '@/lib/markdown'

const props = defineProps<{
  content: string
  streaming?: boolean
}>()

const renderedHtml = computed(() => renderMarkdown(props.content))

const handleClick = async (event: MouseEvent) => {
  const target = event.target as HTMLElement | null
  const copyBtn = target?.closest<HTMLButtonElement>('.md-copy-btn')
  if (!copyBtn) return

  const codeEl = copyBtn.closest('.md-code-block')?.querySelector('pre code')
  const codeText = codeEl?.textContent ?? ''
  if (!codeText) return

  try {
    await navigator.clipboard.writeText(codeText)
    copyBtn.textContent = 'Copied'
    copyBtn.classList.add('is-copied')
    window.setTimeout(() => {
      copyBtn.textContent = 'Copy'
      copyBtn.classList.remove('is-copied')
    }, 1800)
  } catch {
    copyBtn.textContent = 'Failed'
    window.setTimeout(() => {
      copyBtn.textContent = 'Copy'
    }, 1800)
  }
}
</script>

<template>
  <div class="md-prose-root" @click="handleClick">
    <div class="md-prose" v-html="renderedHtml" />
    <span
      v-if="streaming"
      class="inline-block w-1.5 h-4 bg-indigo-500 dark:bg-indigo-400 ml-0.5 align-middle animate-pulse"
      aria-hidden="true"
    />
  </div>
</template>

<style scoped>
.md-prose-root {
  min-width: 0;
  word-break: break-word;
}

.md-prose :deep(> :first-child) {
  margin-top: 0;
}

.md-prose :deep(> :last-child) {
  margin-bottom: 0;
}

.md-prose :deep(p) {
  margin: 0.55em 0;
  line-height: 1.65;
}

.md-prose :deep(h1),
.md-prose :deep(h2),
.md-prose :deep(h3),
.md-prose :deep(h4) {
  font-weight: 700;
  line-height: 1.35;
  margin: 0.9em 0 0.45em;
  color: inherit;
}

.md-prose :deep(h1) { font-size: 1.15rem; }
.md-prose :deep(h2) { font-size: 1.05rem; }
.md-prose :deep(h3) { font-size: 0.95rem; }
.md-prose :deep(h4) { font-size: 0.875rem; }

.md-prose :deep(ul),
.md-prose :deep(ol) {
  margin: 0.5em 0;
  padding-left: 1.35rem;
}

.md-prose :deep(ul) {
  list-style-type: disc;
}

.md-prose :deep(ol) {
  list-style-type: decimal;
}

.md-prose :deep(li) {
  margin: 0.25em 0;
  line-height: 1.6;
}

.md-prose :deep(li > p) {
  margin: 0.2em 0;
}

.md-prose :deep(blockquote) {
  margin: 0.65em 0;
  padding: 0.35rem 0.85rem;
  border-left: 3px solid rgb(99 102 241);
  background: rgba(99, 102, 241, 0.06);
  border-radius: 0 0.5rem 0.5rem 0;
  color: rgb(71 85 105);
}

:global(html.dark) .md-prose :deep(blockquote) {
  background: rgba(99, 102, 241, 0.12);
  color: rgb(203 213 225);
}

.md-prose :deep(hr) {
  margin: 0.9em 0;
  border: 0;
  border-top: 1px solid rgb(226 232 240);
}

:global(html.dark) .md-prose :deep(hr) {
  border-top-color: rgb(30 41 59);
}

.md-prose :deep(a) {
  color: rgb(79 70 229);
  text-decoration: underline;
  text-underline-offset: 2px;
  font-weight: 500;
}

:global(html.dark) .md-prose :deep(a) {
  color: rgb(129 140 248);
}

/* Inline code */
.md-prose :deep(:not(pre) > code) {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.82em;
  padding: 0.14em 0.4em;
  border-radius: 0.375rem;
  background: rgb(241 245 249);
  border: 1px solid rgb(226 232 240);
  color: rgb(79 70 229);
}

:global(html.dark) .md-prose :deep(:not(pre) > code) {
  background: rgba(30, 41, 59, 0.85);
  border-color: rgb(51 65 85);
  color: rgb(165 180 252);
}

/* Tables */
.md-prose :deep(.md-table-wrap) {
  margin: 0.75em 0;
  overflow-x: auto;
  border-radius: 0.65rem;
  border: 1px solid rgb(226 232 240);
}

:global(html.dark) .md-prose :deep(.md-table-wrap) {
  border-color: rgb(30 41 59);
}

.md-prose :deep(table) {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.8rem;
  text-align: left;
}

.md-prose :deep(thead) {
  background: rgb(248 250 252);
}

:global(html.dark) .md-prose :deep(thead) {
  background: rgba(15, 23, 42, 0.75);
}

.md-prose :deep(th),
.md-prose :deep(td) {
  padding: 0.5rem 0.75rem;
  border-bottom: 1px solid rgb(226 232 240);
}

:global(html.dark) .md-prose :deep(th),
:global(html.dark) .md-prose :deep(td) {
  border-bottom-color: rgb(30 41 59);
}

.md-prose :deep(tbody tr:last-child td) {
  border-bottom: 0;
}

.md-prose :deep(th) {
  font-weight: 600;
  color: rgb(51 65 85);
  white-space: nowrap;
}

:global(html.dark) .md-prose :deep(th) {
  color: rgb(226 232 240);
}

/* Code Blocks */
.md-prose :deep(.md-code-block) {
  margin: 0.75em 0;
  border-radius: 0.75rem;
  overflow: hidden;
  border: 1px solid rgb(30 41 59);
  background: #0d1117;
  color: #e6edf3;
}

.md-prose :deep(.md-code-header) {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.42rem 0.75rem;
  background: #161b22;
  border-bottom: 1px solid rgba(148, 163, 184, 0.14);
}

.md-prose :deep(.md-code-lang) {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.68rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #94a3b8;
}

.md-prose :deep(.md-copy-btn) {
  font-size: 0.68rem;
  font-weight: 600;
  padding: 0.18rem 0.55rem;
  border-radius: 0.4rem;
  border: 1px solid rgba(148, 163, 184, 0.22);
  background: rgba(255, 255, 255, 0.04);
  color: #cbd5e1;
  cursor: pointer;
  transition: background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease;
}

.md-prose :deep(.md-copy-btn:hover) {
  background: rgba(99, 102, 241, 0.2);
  border-color: rgba(129, 140, 248, 0.45);
  color: #ffffff;
}

.md-prose :deep(.md-copy-btn.is-copied) {
  background: rgba(16, 185, 129, 0.18);
  border-color: rgba(52, 211, 153, 0.45);
  color: #6ee7b7;
}

.md-prose :deep(.md-code-block pre) {
  margin: 0;
  padding: 0.85rem 0.95rem;
  overflow-x: auto;
  font-size: 0.78rem;
  line-height: 1.55;
}

.md-prose :deep(.md-code-block pre code) {
  font-family: 'JetBrains Mono', monospace;
  background: transparent;
  padding: 0;
  border: 0;
  color: inherit;
}

/* Highlight.js GitHub Dark-inspired tokens */
.md-prose :deep(.hljs-comment),
.md-prose :deep(.hljs-quote) {
  color: #8b949e;
  font-style: italic;
}

.md-prose :deep(.hljs-keyword),
.md-prose :deep(.hljs-selector-tag),
.md-prose :deep(.hljs-subst) {
  color: #ff7b72;
}

.md-prose :deep(.hljs-number),
.md-prose :deep(.hljs-literal),
.md-prose :deep(.hljs-variable),
.md-prose :deep(.hljs-template-variable),
.md-prose :deep(.hljs-attr) {
  color: #79c0ff;
}

.md-prose :deep(.hljs-string),
.md-prose :deep(.hljs-doctag),
.md-prose :deep(.hljs-regexp) {
  color: #a5d6ff;
}

.md-prose :deep(.hljs-title),
.md-prose :deep(.hljs-section),
.md-prose :deep(.hljs-selector-id),
.md-prose :deep(.hljs-title\.function_) {
  color: #d2a8ff;
}

.md-prose :deep(.hljs-type),
.md-prose :deep(.hljs-class .hljs-title),
.md-prose :deep(.hljs-built_in) {
  color: #ffa657;
}

.md-prose :deep(.hljs-tag),
.md-prose :deep(.hljs-name),
.md-prose :deep(.hljs-attribute) {
  color: #7ee787;
}
</style>
