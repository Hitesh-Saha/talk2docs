<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  ArrowUpRight,
  BookOpen,
  Check,
  ChevronRight,
  Copy,
  FileCode2,
  FileText,
  GitBranch,
  Layers,
  ListChecks,
  SlidersHorizontal,
  Sparkles,
  Upload,
} from 'lucide-vue-next'
import BrandLogo from '@/components/common/BrandLogo.vue'
import CitationDrawer from '@/components/chat/CitationDrawer.vue'
import MarkdownRenderer from '@/components/chat/MarkdownRenderer.vue'
import ResponseTrace from '@/components/chat/ResponseTrace.vue'
import type { Citation, Message } from '@/types'

const props = defineProps<{
  messages: Message[]
  isInitializing: boolean
  isLoadingMessages: boolean
  isTyping: boolean
  streamingContent: string
  statusMessage?: string
  activeChatId: string | null
  userName?: string
  disabled?: boolean
}>()

const emit = defineEmits<{
  (e: 'select-prompt', prompt: string): void
}>()

const scrollContainer = ref<HTMLDivElement | null>(null)
const copiedMessageId = ref<string | null>(null)
let copyResetTimer: number | null = null

const drawerOpen = ref(false)
const drawerCitations = ref<Citation[]>([])
const drawerIndex = ref(0)

const openCitationDrawer = (citations: Citation[], index: number) => {
  drawerCitations.value = citations
  drawerIndex.value = index
  drawerOpen.value = true
}

const formatScore = (score: number | null | undefined): string | null => {
  if (typeof score !== 'number' || Number.isNaN(score)) return null
  return `${Math.max(0, Math.min(100, Math.round(score * 100)))}%`
}

const copyAnswer = async (message: Message) => {
  if (!message.content) return
  try {
    await navigator.clipboard.writeText(message.content)
    copiedMessageId.value = message.id
    if (copyResetTimer !== null) {
      window.clearTimeout(copyResetTimer)
    }
    copyResetTimer = window.setTimeout(() => {
      copiedMessageId.value = null
      copyResetTimer = null
    }, 1800)
  } catch {
    copiedMessageId.value = null
  }
}

onBeforeUnmount(() => {
  if (copyResetTimer !== null) {
    window.clearTimeout(copyResetTimer)
  }
})

const firstName = computed(() => {
  const raw = props.userName?.trim()
  if (!raw) return ''
  return raw.split(/\s+/)[0] || ''
})

const starterPrompts = [
  {
    icon: FileText,
    title: 'Summarize documents',
    prompt: 'Summarize the key takeaways across my uploaded documents.',
    accent: 'text-indigo-600 dark:text-indigo-400 bg-indigo-500/10 border-indigo-500/20',
  },
  {
    icon: GitBranch,
    title: 'Explain repository',
    prompt: 'Explain the overall architecture and main modules in my GitHub repository.',
    accent: 'text-purple-600 dark:text-purple-400 bg-purple-500/10 border-purple-500/20',
  },
  {
    icon: ListChecks,
    title: 'Extract action items',
    prompt: 'List the core requirements, metrics, and action items from my sources.',
    accent: 'text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
  },
  {
    icon: Layers,
    title: 'Compare sources',
    prompt: 'Compare the key concepts and differences across my indexed sources.',
    accent: 'text-sky-600 dark:text-sky-400 bg-sky-500/10 border-sky-500/20',
  },
]

const scrollToBottom = () => {
  nextTick(() => {
    if (scrollContainer.value) {
      scrollContainer.value.scrollTop = scrollContainer.value.scrollHeight
    }
  })
}

watch(() => props.messages.length, () => {
  scrollToBottom()
})

watch(() => props.streamingContent, () => {
  scrollToBottom()
})

watch(() => props.activeChatId, () => {
  scrollToBottom()
})

onMounted(() => {
  scrollToBottom()
})
</script>

<template>
  <div
    ref="scrollContainer"
    class="relative flex-1 overflow-y-auto px-4 sm:px-6 py-6 bg-slate-50/70 dark:bg-[#121620] space-y-4"
  >
    <!-- Center Initializing State -->
    <div v-if="isInitializing" class="flex flex-col items-center justify-center h-full text-slate-400 dark:text-slate-500 gap-2">
      <div class="flex gap-1.5 justify-center items-center">
        <span class="w-2.5 h-2.5 rounded-full bg-indigo-500 animate-bounce" style="animation-delay: 0.1s" />
        <span class="w-2.5 h-2.5 rounded-full bg-indigo-500 animate-bounce" style="animation-delay: 0.2s" />
        <span class="w-2.5 h-2.5 rounded-full bg-indigo-500 animate-bounce" style="animation-delay: 0.3s" />
      </div>
      <p class="text-xs font-semibold uppercase tracking-wider">Initializing Workspace…</p>
    </div>

    <!-- New Chat Hero Canvas -->
    <div
      v-else-if="!activeChatId && messages.length === 0 && !isTyping"
      class="relative flex flex-col items-center justify-center min-h-full py-6"
    >
      <div
        class="pointer-events-none absolute inset-x-0 top-0 h-64 bg-[radial-gradient(ellipse_at_top,rgba(99,102,241,0.11),transparent_70%)] dark:bg-[radial-gradient(ellipse_at_top,rgba(99,102,241,0.18),transparent_70%)]"
      />

      <div class="relative z-10 flex flex-col items-center text-center max-w-2xl w-full mx-auto">
        <div class="mb-5 p-2 rounded-3xl bg-white/80 dark:bg-[#151b29]/80 border border-slate-200/80 dark:border-slate-800/80 shadow-sm">
          <BrandLogo :show-text="false" size="lg" glow />
        </div>

        <h2 class="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          {{ firstName ? `What can I help with, ${firstName}?` : 'Ask anything about your docs' }}
        </h2>
        <p class="mt-2 text-xs sm:text-sm text-slate-500 dark:text-slate-400 max-w-lg leading-relaxed">
          Search across your uploaded PDFs, crawled websites, and GitHub repositories with grounded, source-cited answers.
        </p>

        <!-- Starter Prompts Grid -->
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 w-full mt-7 text-left">
          <button
            v-for="item in starterPrompts"
            :key="item.title"
            type="button"
            :disabled="disabled"
            @click="emit('select-prompt', item.prompt)"
            class="group flex items-start gap-3 rounded-2xl border border-slate-200/85 dark:border-slate-800/90 bg-white/90 dark:bg-[#151b29]/85 p-3.5 shadow-sm transition-all duration-200 hover:border-indigo-400/70 dark:hover:border-indigo-500/50 hover:shadow-md hover:-translate-y-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 cursor-pointer disabled:opacity-50 disabled:pointer-events-none"
          >
            <div
              class="flex h-8 w-8 items-center justify-center rounded-xl border shrink-0 transition-transform duration-200 group-hover:scale-105"
              :class="item.accent"
            >
              <component :is="item.icon" class="w-4 h-4" />
            </div>
            <div class="min-w-0 flex-1">
              <div class="flex items-center justify-between gap-2">
                <p class="text-xs font-bold text-slate-800 dark:text-slate-100">
                  {{ item.title }}
                </p>
                <ArrowUpRight class="w-3.5 h-3.5 text-slate-300 dark:text-slate-600 group-hover:text-indigo-500 transition-colors shrink-0" />
              </div>
              <p class="mt-1 text-[11px] text-slate-500 dark:text-slate-400 line-clamp-2 leading-relaxed">
                {{ item.prompt }}
              </p>
            </div>
          </button>
        </div>

        <!-- Subtle Utility Links -->
        <div class="mt-6 flex flex-wrap items-center justify-center gap-2 text-[11px]">
          <router-link
            to="/secure/ingest"
            class="inline-flex items-center gap-1.5 rounded-full border border-slate-200/80 dark:border-slate-800 bg-white/75 dark:bg-[#151b29]/75 px-3 py-1.5 font-medium text-slate-600 dark:text-slate-300 hover:text-indigo-600 dark:hover:text-indigo-400 hover:border-indigo-300 dark:hover:border-indigo-500/40 transition-colors"
          >
            <Upload class="w-3 h-3" />
            <span>Add documents or repos</span>
          </router-link>
          <router-link
            to="/secure/settings"
            class="inline-flex items-center gap-1.5 rounded-full border border-slate-200/80 dark:border-slate-800 bg-white/75 dark:bg-[#151b29]/75 px-3 py-1.5 font-medium text-slate-600 dark:text-slate-300 hover:text-indigo-600 dark:hover:text-indigo-400 hover:border-indigo-300 dark:hover:border-indigo-500/40 transition-colors"
          >
            <SlidersHorizontal class="w-3 h-3" />
            <span>Manage models &amp; keys</span>
          </router-link>
        </div>
      </div>
    </div>

    <!-- Center Loading Messages State -->
    <div v-else-if="isLoadingMessages && messages.length === 0 && !isTyping" class="flex flex-col items-center justify-center h-full text-slate-400 dark:text-slate-500 gap-2">
      <div class="flex gap-1.5 justify-center items-center">
        <span class="w-2.5 h-2.5 rounded-full bg-indigo-500 animate-bounce" style="animation-delay: 0.1s" />
        <span class="w-2.5 h-2.5 rounded-full bg-indigo-500 animate-bounce" style="animation-delay: 0.2s" />
        <span class="w-2.5 h-2.5 rounded-full bg-indigo-500 animate-bounce" style="animation-delay: 0.3s" />
      </div>
      <p class="text-xs font-semibold uppercase tracking-wider">Loading conversation history…</p>
    </div>

    <!-- Messages list -->
    <div v-else class="flex flex-col gap-4 max-w-4xl mx-auto w-full">
      <!-- Welcome assistant message when conversation is empty -->
      <div v-if="messages.length === 0 && !isTyping" class="flex flex-col items-center justify-center text-center p-8 border border-dashed border-slate-200 dark:border-slate-800/80 rounded-2xl bg-white dark:bg-[#151b29]/50 shadow-sm max-w-xl mx-auto my-12">
        <div class="mb-3">
          <BrandLogo :show-text="false" glow />
        </div>
        <h3 class="text-sm font-bold text-slate-800 dark:text-slate-200">Assistant Ready</h3>
        <p class="text-xs text-slate-500 dark:text-slate-400 max-w-sm mt-1 leading-relaxed">
          Ask me anything about your uploaded documents, and I'll generate precise, source-cited answers.
        </p>
      </div>

      <div
        v-for="message in messages"
        :key="message.id"
        class="flex gap-3 items-start"
        :class="message.role === 'user' ? 'justify-end' : 'justify-start'"
      >
        <!-- AI Avatar -->
        <div
          v-if="message.role === 'assistant'"
          class="w-7 h-7 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-white shadow-sm shrink-0 mt-0.5"
        >
          <Sparkles class="w-3.5 h-3.5" />
        </div>

        <!-- Bubble -->
        <div
          class="rounded-2xl px-4 py-2.5 shadow-sm text-sm border min-w-0"
          :class="message.role === 'user'
            ? 'max-w-[75%] bg-indigo-600 dark:bg-indigo-500 text-white border-transparent'
            : 'max-w-[85%] bg-white dark:bg-[#151b29] text-slate-800 dark:text-slate-100 border-slate-200 dark:border-slate-800/80'"
        >
          <MarkdownRenderer v-if="message.role === 'assistant'" :content="message.content" />
          <p v-else class="whitespace-pre-wrap leading-relaxed">{{ message.content }}</p>

          <!-- Assistant Actions & Traceability -->
          <div
            v-if="message.role === 'assistant' && message.content"
            class="mt-2.5 flex flex-wrap items-start justify-between gap-2"
          >
            <div class="min-w-0 flex-1">
              <ResponseTrace
                :latency-ms="message.latency_ms"
                :prompt-tokens="message.prompt_tokens"
                :completion-tokens="message.completion_tokens"
                :total-tokens="message.total_tokens"
                :model="message.model"
              />
            </div>

            <button
              type="button"
              @click="copyAnswer(message)"
              :aria-label="copiedMessageId === message.id ? 'Copied response' : 'Copy response'"
              class="inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium transition-colors cursor-pointer shrink-0"
              :class="
                copiedMessageId === message.id
                  ? 'text-emerald-600 dark:text-emerald-400 bg-emerald-500/10'
                  : 'text-slate-400 hover:text-slate-700 dark:text-slate-500 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/70'
              "
            >
              <Check v-if="copiedMessageId === message.id" class="w-3 h-3" />
              <Copy v-else class="w-3 h-3" />
              <span>{{ copiedMessageId === message.id ? 'Copied' : 'Copy' }}</span>
            </button>
          </div>

          <!-- Source Citations (Collapsible) -->
          <details
            v-if="message.citations && message.citations.length > 0"
            class="citations-disclosure mt-3 pt-2.5 border-t border-slate-100 dark:border-slate-800/60 group/sources"
          >
            <summary
              class="inline-flex items-center gap-1.5 rounded-lg px-2 py-1 -ml-1 text-[11px] font-semibold text-slate-500 dark:text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 hover:bg-slate-100/80 dark:hover:bg-slate-800/60 transition-colors cursor-pointer select-none list-none"
            >
              <ChevronRight class="citations-chevron w-3.5 h-3.5 text-slate-400 shrink-0" />
              <BookOpen class="w-3.5 h-3.5 text-indigo-500 shrink-0" />
              <span>
                {{ message.citations.length }}
                {{ message.citations.length === 1 ? 'Source' : 'Sources' }}
              </span>
              <span class="text-[10px] font-normal text-slate-400 dark:text-slate-500">
                · Click to expand
              </span>
            </summary>

            <div class="grid grid-cols-1 gap-2 mt-2">
              <button
                v-for="(c, idx) in message.citations"
                :key="idx"
                type="button"
                @click="openCitationDrawer(message.citations, idx)"
                class="group w-full text-left rounded-xl p-2.5 border border-slate-200/80 dark:border-slate-800/80 bg-slate-50/70 dark:bg-slate-900/45 text-[10px] transition-all hover:border-indigo-400/70 dark:hover:border-indigo-500/50 hover:bg-white dark:hover:bg-slate-900/80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 cursor-pointer"
              >
                <div class="flex items-center justify-between gap-2">
                  <div class="flex items-center gap-1.5 min-w-0">
                    <span class="font-bold text-slate-700 dark:text-slate-200 truncate">
                      {{ c.source_name }}
                    </span>
                    <span
                      v-if="c.file_path"
                      class="hidden sm:inline-flex items-center gap-1 rounded bg-slate-200/70 dark:bg-slate-800 px-1.5 py-0.5 font-mono text-[9px] text-slate-600 dark:text-slate-300 truncate max-w-[200px]"
                    >
                      <FileCode2 class="w-2.5 h-2.5 text-indigo-500 shrink-0" />
                      <span class="truncate">{{ c.file_path }}</span>
                    </span>
                  </div>
                  <div class="flex items-center gap-1.5 shrink-0">
                    <span
                      v-if="formatScore(c.score)"
                      class="rounded-full bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 px-1.5 py-0.5 text-[9px] font-semibold tabular-nums"
                    >
                      {{ formatScore(c.score) }}
                    </span>
                    <ChevronRight class="w-3.5 h-3.5 text-slate-300 dark:text-slate-600 group-hover:text-indigo-500 transition-colors" />
                  </div>
                </div>
                <p class="text-slate-500 dark:text-slate-400 mt-1 line-clamp-2 leading-normal">
                  {{ c.chunk_text }}
                </p>
              </button>
            </div>
          </details>
        </div>
      </div>

      <!-- Active Typing/Streaming Indicator -->
      <div v-if="isTyping" class="flex gap-3 items-start justify-start">
        <div class="w-7 h-7 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-white shadow-sm shrink-0 mt-0.5">
          <Sparkles class="w-3.5 h-3.5" />
        </div>
        <div class="max-w-[85%] min-w-0 rounded-2xl px-4 py-2.5 shadow-sm text-sm border bg-white dark:bg-[#151b29] text-slate-800 dark:text-slate-100 border-slate-200 dark:border-slate-800/80">
          <MarkdownRenderer
            v-if="streamingContent"
            :content="streamingContent"
            streaming
          />
          <ResponseTrace
            v-else
            live
            :status-message="statusMessage"
          />
        </div>
      </div>
    </div>

    <CitationDrawer
      v-model:open="drawerOpen"
      v-model:active-index="drawerIndex"
      :citations="drawerCitations"
    />
  </div>
</template>

<style scoped>
.citations-disclosure > summary::-webkit-details-marker {
  display: none;
}

.citations-disclosure[open] > summary .citations-chevron {
  transform: rotate(90deg);
}

.citations-disclosure::details-content {
  interpolate-size: allow-keywords;
  overflow: clip;
  contain: layout;
}

.citations-disclosure:not([open])::details-content {
  block-size: 0;
}

@media (prefers-reduced-motion: no-preference) {
  .citations-disclosure > summary .citations-chevron {
    transition: transform 0.2s ease;
  }

  .citations-disclosure::details-content {
    transition-property: block-size, content-visibility, display;
    transition-duration: 0.25s;
    transition-timing-function: ease-in-out;
    transition-behavior: allow-discrete;
  }
}
</style>
