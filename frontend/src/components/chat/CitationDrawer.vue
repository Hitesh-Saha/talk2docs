<script setup lang="ts">
import { computed, onBeforeUnmount, ref, useId, watch } from 'vue'
import {
  Check,
  ChevronLeft,
  ChevronRight,
  Copy,
  FileCode2,
  FileText,
  Github,
  Globe,
  Hash,
  Sparkles,
  X,
} from 'lucide-vue-next'
import { Button } from '@/components/ui/button'
import type { Citation } from '@/types'

const props = defineProps<{
  open: boolean
  citations: Citation[]
  activeIndex: number
}>()

const emit = defineEmits<{
  (e: 'update:open', value: boolean): void
  (e: 'update:activeIndex', index: number): void
}>()

const dialogRef = ref<HTMLDialogElement | null>(null)
const titleId = useId()
const copiedPath = ref(false)
const copiedContent = ref(false)
let copyTimer: number | null = null

let supportsDisplayTransitionCache: boolean | undefined
const canTransitionDisplay = (): boolean => {
  if (supportsDisplayTransitionCache !== undefined) return supportsDisplayTransitionCache
  if (!window.CSS?.supports?.('transition-behavior', 'allow-discrete') || !document.body) {
    return false
  }
  const probe = document.createElement('div')
  probe.style.cssText = 'transition: display 1s allow-discrete !important; display: block;'
  document.body.appendChild(probe)
  getComputedStyle(probe).display
  probe.style.display = 'none'
  supportsDisplayTransitionCache = getComputedStyle(probe).display === 'block'
  probe.remove()
  return supportsDisplayTransitionCache
}

const supportsTopLayerExit = (): boolean =>
  Boolean(window.CSS?.supports?.('overlay', 'auto')) && canTransitionDisplay()

const closeAnimated = async () => {
  const dialog = dialogRef.value
  if (!dialog || !dialog.open) return

  if (!supportsTopLayerExit()) {
    dialog.setAttribute('data-closing', '')
    const animations = dialog.getAnimations({ subtree: true })
    if (animations.length > 0) {
      await Promise.race([
        Promise.allSettled(animations.map((a) => a.finished)),
        new Promise((resolve) => setTimeout(resolve, 400)),
      ])
    }
    if (!dialog.hasAttribute('data-closing')) return
    dialog.removeAttribute('data-closing')
  }
  dialog.close()
}

watch(
  () => props.open,
  (isOpen) => {
    const dialog = dialogRef.value
    if (!dialog) return
    if (isOpen && !dialog.open) {
      dialog.removeAttribute('data-closing')
      dialog.showModal()
    } else if (!isOpen && dialog.open) {
      void closeAnimated()
    }
  }
)

const handleCancel = (event: Event) => {
  event.preventDefault()
  void closeAnimated()
}

const handleClose = () => {
  const dialog = dialogRef.value
  if (dialog) dialog.removeAttribute('data-closing')
  copiedPath.value = false
  copiedContent.value = false
  emit('update:open', false)
}

// Fallback for browsers without native <dialog closedby="any">
const handleDialogClick = (event: MouseEvent) => {
  const dialog = dialogRef.value
  if (!dialog || ('closedBy' in HTMLDialogElement.prototype)) return
  if (event.target !== dialog) return
  const rect = dialog.getBoundingClientRect()
  const inside =
    rect.top <= event.clientY &&
    event.clientY <= rect.top + rect.height &&
    rect.left <= event.clientX &&
    event.clientX <= rect.left + rect.width
  if (!inside) {
    void closeAnimated()
  }
}

const activeCitation = computed<Citation | null>(
  () => props.citations[props.activeIndex] ?? props.citations[0] ?? null
)

const resolvedFilePath = computed(() => {
  const c = activeCitation.value
  if (!c) return null
  if (c.file_path?.trim()) return c.file_path.trim()
  const raw = c.full_content || c.chunk_text || ''
  const matches = [...raw.matchAll(/^---\s+([^\n]+?)\s+---\s*$/gm)]
  if (matches.length > 0) {
    return Array.from(new Set(matches.map((m) => m[1].trim()).filter(Boolean))).join(', ')
  }
  return null
})

const displayContent = computed(() => {
  const c = activeCitation.value
  if (!c) return ''
  const raw = (c.full_content || c.chunk_text || '').trim()
  if (!resolvedFilePath.value) return raw
  // Strip redundant leading `--- file_path ---` marker when already displayed in the path banner.
  return raw.replace(/^---\s+[^\n]+?\s+---\s*\n?/, '').trim() || raw
})

const similarityPercent = computed(() => {
  const score = activeCitation.value?.score
  if (typeof score !== 'number' || Number.isNaN(score)) return null
  return Math.max(0, Math.min(100, Math.round(score * 100)))
})

const sourceTypeMeta = computed(() => {
  const type = activeCitation.value?.source_type
  if (type === 'github') {
    return { label: 'GitHub Repository', icon: Github }
  }
  if (type === 'website') {
    return { label: 'Website', icon: Globe }
  }
  if (type === 'file') {
    return { label: 'PDF Document', icon: FileText }
  }
  return {
    label: resolvedFilePath.value ? 'Repository File' : 'Document Source',
    icon: resolvedFilePath.value ? FileCode2 : FileText,
  }
})

const hasPrev = computed(() => props.activeIndex > 0)
const hasNext = computed(() => props.activeIndex < props.citations.length - 1)

const goPrev = () => {
  if (hasPrev.value) emit('update:activeIndex', props.activeIndex - 1)
}

const goNext = () => {
  if (hasNext.value) emit('update:activeIndex', props.activeIndex + 1)
}

const copyText = async (value: string, kind: 'path' | 'content') => {
  if (!value) return
  try {
    await navigator.clipboard.writeText(value)
    copiedPath.value = kind === 'path'
    copiedContent.value = kind === 'content'
    if (copyTimer !== null) window.clearTimeout(copyTimer)
    copyTimer = window.setTimeout(() => {
      copiedPath.value = false
      copiedContent.value = false
      copyTimer = null
    }, 1800)
  } catch {
    copiedPath.value = false
    copiedContent.value = false
  }
}

onBeforeUnmount(() => {
  if (copyTimer !== null) window.clearTimeout(copyTimer)
})
</script>

<template>
  <dialog
    ref="dialogRef"
    closedby="any"
    :aria-labelledby="titleId"
    @cancel="handleCancel"
    @close="handleClose"
    @click="handleDialogClick"
    class="citation-drawer m-0 ml-auto h-dvh max-h-dvh w-[min(94vw,32rem)] max-w-none flex-col border-l border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] text-slate-800 dark:text-slate-100 shadow-2xl p-0"
  >
    <template v-if="activeCitation">
      <!-- Drawer Header -->
      <div class="flex items-start justify-between gap-3 px-5 py-4 border-b border-slate-200/80 dark:border-slate-800 shrink-0">
        <div class="flex items-start gap-3 min-w-0">
          <div class="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-indigo-600 dark:text-indigo-400 shrink-0 mt-0.5">
            <component :is="sourceTypeMeta.icon" class="w-4 h-4" />
          </div>
          <div class="min-w-0">
            <p class="text-[10px] font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">
              {{ sourceTypeMeta.label }}
            </p>
            <h2 :id="titleId" class="text-sm font-bold text-slate-900 dark:text-white truncate mt-0.5">
              {{ activeCitation.source_name }}
            </h2>
          </div>
        </div>

        <Button
          type="button"
          size="icon-sm"
          variant="ghost"
          aria-label="Close source drawer"
          @click="closeAnimated"
          class="h-8 w-8 rounded-lg text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 shrink-0 cursor-pointer"
        >
          <X class="w-4 h-4" />
        </Button>
      </div>

      <!-- Metadata Strip -->
      <div class="px-5 py-3 border-b border-slate-200/70 dark:border-slate-800/70 bg-slate-50/70 dark:bg-slate-900/40 flex flex-wrap items-center gap-2 shrink-0">
        <span
          v-if="similarityPercent !== null"
          class="inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tabular-nums"
          :class="
            similarityPercent >= 75
              ? 'border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-400'
              : similarityPercent >= 50
              ? 'border-indigo-500/25 bg-indigo-500/10 text-indigo-700 dark:text-indigo-300'
              : 'border-slate-300/60 dark:border-slate-700 bg-slate-200/60 dark:bg-slate-800 text-slate-600 dark:text-slate-300'
          "
        >
          <Sparkles class="w-3 h-3" />
          {{ similarityPercent }}% similarity match
        </span>

        <span
          v-if="activeCitation.chunk_index !== null && activeCitation.chunk_index !== undefined"
          class="inline-flex items-center gap-1 rounded-full border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-2.5 py-0.5 text-[11px] font-medium text-slate-600 dark:text-slate-300 tabular-nums"
        >
          <Hash class="w-3 h-3 text-slate-400" />
          Chunk {{ activeCitation.chunk_index + 1 }}{{
            activeCitation.total_chunks ? ` of ${activeCitation.total_chunks}` : ''
          }}
        </span>

        <span
          v-if="citations.length > 1"
          class="ml-auto text-[11px] font-medium text-slate-400 dark:text-slate-500 tabular-nums"
        >
          Source {{ activeIndex + 1 }} of {{ citations.length }}
        </span>
      </div>

      <!-- Drawer Body -->
      <div class="flex-1 overflow-y-auto p-5 space-y-4">
        <!-- Exact File Path / Location -->
        <div
          v-if="resolvedFilePath"
          class="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/70 p-3"
        >
          <div class="flex items-center justify-between gap-2 mb-1">
            <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500 flex items-center gap-1">
              <FileCode2 class="w-3 h-3 text-indigo-500" />
              File Path
            </span>
            <button
              type="button"
              @click="copyText(resolvedFilePath, 'path')"
              class="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] font-semibold transition-colors cursor-pointer"
              :class="
                copiedPath
                  ? 'text-emerald-600 dark:text-emerald-400 bg-emerald-500/10'
                  : 'text-slate-500 hover:text-slate-800 dark:hover:text-slate-200 hover:bg-slate-200/60 dark:hover:bg-slate-800'
              "
            >
              <Check v-if="copiedPath" class="w-3 h-3" />
              <Copy v-else class="w-3 h-3" />
              <span>{{ copiedPath ? 'Copied' : 'Copy path' }}</span>
            </button>
          </div>
          <p class="font-mono text-xs text-slate-800 dark:text-indigo-200 break-all leading-relaxed">
            {{ resolvedFilePath }}
          </p>
        </div>

        <!-- Full Chunk Context -->
        <div class="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#0f1420] overflow-hidden">
          <div class="flex items-center justify-between gap-2 px-3.5 py-2.5 border-b border-slate-200/80 dark:border-slate-800 bg-slate-50/80 dark:bg-slate-900/60">
            <span class="text-[10px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Retrieved Chunk Context
            </span>
            <button
              type="button"
              @click="copyText(displayContent, 'content')"
              class="inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-medium transition-colors cursor-pointer"
              :class="
                copiedContent
                  ? 'text-emerald-600 dark:text-emerald-400 bg-emerald-500/10'
                  : 'text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200 hover:bg-slate-200/60 dark:hover:bg-slate-800'
              "
            >
              <Check v-if="copiedContent" class="w-3 h-3" />
              <Copy v-else class="w-3 h-3" />
              <span>{{ copiedContent ? 'Copied' : 'Copy excerpt' }}</span>
            </button>
          </div>

          <pre
            class="p-4 text-xs leading-relaxed text-slate-700 dark:text-slate-200 whitespace-pre-wrap break-words overflow-x-auto"
            :class="
              activeCitation.source_type === 'github' || resolvedFilePath
                ? 'font-mono text-[11.5px]'
                : 'font-sans text-[13px]'
            "
          >{{ displayContent }}</pre>
        </div>
      </div>

      <!-- Footer Navigation (when multiple sources cited) -->
      <div
        v-if="citations.length > 1"
        class="flex items-center justify-between gap-2 px-5 py-3 border-t border-slate-200/80 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900/40 shrink-0"
      >
        <Button
          type="button"
          size="sm"
          variant="outline"
          :disabled="!hasPrev"
          @click="goPrev"
          class="h-8 gap-1 text-xs cursor-pointer"
        >
          <ChevronLeft class="w-3.5 h-3.5" />
          Previous
        </Button>
        <Button
          type="button"
          size="sm"
          variant="outline"
          :disabled="!hasNext"
          @click="goNext"
          class="h-8 gap-1 text-xs cursor-pointer"
        >
          Next
          <ChevronRight class="w-3.5 h-3.5" />
        </Button>
      </div>
    </template>
  </dialog>
</template>

<style scoped>
.citation-drawer {
  display: none;
  opacity: 0;
  transition-property: opacity, transform, display, overlay;
  transition-duration: 0.24s;
  transition-timing-function: cubic-bezier(0.22, 1, 0.36, 1);
  transition-behavior: allow-discrete;
}

.citation-drawer[open]:not([data-closing]) {
  display: flex;
  opacity: 1;
}

.citation-drawer[data-closing] {
  display: flex;
  opacity: 0;
}

.citation-drawer::backdrop {
  background-color: rgb(2 6 23 / 0);
  transition-property: background-color, display, overlay;
  transition-duration: 0.24s;
  transition-timing-function: ease-out;
  transition-behavior: allow-discrete;
  overscroll-behavior: contain;
}

.citation-drawer[open]:not([data-closing])::backdrop {
  background-color: rgb(2 6 23 / 0.55);
  backdrop-filter: blur(2px);
}

.citation-drawer:modal {
  overscroll-behavior: contain;
}

@starting-style {
  .citation-drawer[open]:not([data-closing]) {
    opacity: 0;
  }

  .citation-drawer[open]:not([data-closing])::backdrop {
    background-color: rgb(2 6 23 / 0);
  }
}

@media (prefers-reduced-motion: no-preference) {
  .citation-drawer {
    transform: translateX(100%);
  }

  .citation-drawer[open]:not([data-closing]) {
    transform: translateX(0);
  }

  .citation-drawer[data-closing] {
    transform: translateX(100%);
  }

  @starting-style {
    .citation-drawer[open]:not([data-closing]) {
      transform: translateX(100%);
    }
  }
}

@media (prefers-reduced-motion: reduce) {
  .citation-drawer,
  .citation-drawer::backdrop {
    transition-duration: 0.1s;
  }
}
</style>
