<script setup lang="ts">
import { computed, nextTick, ref, useId, watch } from 'vue'
import {
  ArrowUp,
  AtSign,
  Check,
  ChevronDown,
  Cpu,
  FileText,
  Github,
  Globe,
  X,
} from 'lucide-vue-next'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  LLM_PROVIDERS,
  type ProviderApiKeys,
  type ProviderId,
} from '@/lib/llmProviders'
import type { Document } from '@/types'

const props = withDefaults(
  defineProps<{
    isTyping: boolean
    disabled: boolean
    selectedProvider: ProviderId | ''
    selectedModel: string
    apiKeys: ProviderApiKeys
    isUpdatingModel?: boolean
    documents?: Document[]
    selectedDocIds?: string[]
  }>(),
  {
    documents: () => [],
    selectedDocIds: () => [],
  }
)

const emit = defineEmits<{
  (e: 'send-message', content: string): void
  (e: 'change-model', payload: { provider: ProviderId; model: string }): void
  (e: 'update:selected-doc-ids', docIds: string[]): void
}>()

const composerId = useId()
const newMessage = ref('')
const messageInput = ref<any>(null)
const cursorPosition = ref(0)
const mentionDismissed = ref(false)
const mentionActiveIndex = ref(0)

const getTextareaEl = (): HTMLTextAreaElement | null => {
  const raw = messageInput.value?.$el || messageInput.value
  return raw instanceof HTMLTextAreaElement ? raw : null
}

const syncCursor = () => {
  const el = getTextareaEl()
  cursorPosition.value = el ? (el.selectionStart ?? newMessage.value.length) : newMessage.value.length
}

const activeModelLabel = computed(() => {
  for (const provider of LLM_PROVIDERS) {
    const match = provider.models.find((m) => m.id === props.selectedModel)
    if (match) return match.label
  }
  return props.selectedModel || 'Select model'
})

const activeProviderLabel = computed(() => {
  if (!props.selectedProvider) return ''
  const provider = LLM_PROVIDERS.find((p) => p.id === props.selectedProvider)
  return provider?.label.split(' ')[0] || props.selectedProvider
})

const selectedDocs = computed(() => {
  const selectedSet = new Set(props.selectedDocIds)
  return props.documents.filter((doc) => selectedSet.has(doc.id))
})

const sourceFilterLabel = computed(() => {
  if (selectedDocs.value.length === 0) return 'All sources'
  if (selectedDocs.value.length === 1) return selectedDocs.value[0].source_name
  return `${selectedDocs.value.length} sources`
})

const getSourceIcon = (sourceType: Document['source_type']) => {
  if (sourceType === 'github') return Github
  if (sourceType === 'website') return Globe
  return FileText
}

const getSourceTypeLabel = (sourceType: Document['source_type']) => {
  if (sourceType === 'github') return 'GitHub'
  if (sourceType === 'website') return 'Website'
  return 'PDF'
}

// Detect active `@query` immediately before cursor
const mentionContext = computed(() => {
  const textBeforeCursor = newMessage.value.slice(0, cursorPosition.value)
  const match = /(?:^|\s)@([^\s@]*)$/.exec(textBeforeCursor)
  if (!match) return null
  const tokenStart = textBeforeCursor.lastIndexOf('@')
  return {
    query: match[1].toLowerCase(),
    start: tokenStart,
    end: cursorPosition.value,
  }
})

const mentionCandidates = computed(() => {
  if (!mentionContext.value || mentionDismissed.value) return []
  const q = mentionContext.value.query
  const docs = props.documents
  if (!q) return docs.slice(0, 8)
  return docs
    .filter(
      (doc) =>
        doc.source_name.toLowerCase().includes(q) ||
        getSourceTypeLabel(doc.source_type).toLowerCase().includes(q)
    )
    .slice(0, 8)
})

const isMentionOpen = computed(() => mentionCandidates.value.length > 0)

watch(
  () => mentionContext.value?.start,
  () => {
    mentionDismissed.value = false
    mentionActiveIndex.value = 0
  }
)

watch(mentionCandidates, (list) => {
  if (mentionActiveIndex.value >= list.length) {
    mentionActiveIndex.value = 0
  }
})

const toggleDocId = (docId: string) => {
  const exists = props.selectedDocIds.includes(docId)
  const next = exists
    ? props.selectedDocIds.filter((id) => id !== docId)
    : [...props.selectedDocIds, docId]
  emit('update:selected-doc-ids', next)
}

const clearAllSources = () => {
  if (props.selectedDocIds.length === 0) return
  emit('update:selected-doc-ids', [])
}

const selectMention = (doc: Document) => {
  if (!props.selectedDocIds.includes(doc.id)) {
    emit('update:selected-doc-ids', [...props.selectedDocIds, doc.id])
  }

  const ctx = mentionContext.value
  if (ctx) {
    const before = newMessage.value.slice(0, ctx.start)
    const after = newMessage.value.slice(ctx.end)
    const cleanedAfter = before.endsWith(' ') && after.startsWith(' ') ? after.slice(1) : after
    newMessage.value = `${before}${cleanedAfter}`
    const nextCursor = before.length
    nextTick(() => {
      const el = getTextareaEl()
      if (el) {
        el.focus()
        el.setSelectionRange(nextCursor, nextCursor)
      }
      cursorPosition.value = nextCursor
      autoResize()
    })
  }
  mentionDismissed.value = true
}

const autoResize = () => {
  if (typeof CSS !== 'undefined' && CSS.supports?.('field-sizing', 'content')) return
  nextTick(() => {
    const el = getTextareaEl()
    if (el) {
      el.style.height = 'auto'
      el.style.height = Math.min(el.scrollHeight, 160) + 'px'
    }
  })
}

const handleInput = () => {
  syncCursor()
  mentionDismissed.value = false
  autoResize()
}

const handleSubmit = () => {
  if (!newMessage.value.trim() || props.isTyping || props.disabled) return
  emit('send-message', newMessage.value.trim())
  newMessage.value = ''
  cursorPosition.value = 0
  mentionDismissed.value = false
  autoResize()
}

const handleKeyDown = (event: KeyboardEvent) => {
  if (isMentionOpen.value) {
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      mentionActiveIndex.value = (mentionActiveIndex.value + 1) % mentionCandidates.value.length
      return
    }
    if (event.key === 'ArrowUp') {
      event.preventDefault()
      mentionActiveIndex.value =
        (mentionActiveIndex.value - 1 + mentionCandidates.value.length) % mentionCandidates.value.length
      return
    }
    if (event.key === 'Escape') {
      event.preventDefault()
      mentionDismissed.value = true
      return
    }
    if (event.key === 'Enter' || event.key === 'Tab') {
      if (event.isComposing || event.keyCode === 229) return
      event.preventDefault()
      const picked = mentionCandidates.value[mentionActiveIndex.value]
      if (picked) selectMention(picked)
      return
    }
  }

  if (event.key === 'Enter' && !event.shiftKey) {
    if (event.isComposing || event.keyCode === 229) return
    event.preventDefault()
    handleSubmit()
  }
}

const selectModel = (provider: ProviderId, model: string) => {
  if (provider === props.selectedProvider && model === props.selectedModel) return
  emit('change-model', { provider, model })
}
</script>

<template>
  <div class="bg-gradient-to-t from-slate-50 via-slate-50/95 to-transparent dark:from-[#121620] dark:via-[#121620]/95 dark:to-transparent px-4 sm:px-6 pb-4 pt-2 shrink-0">
    <div class="relative max-w-3xl mx-auto w-full">
      <!-- Inline @mention Autocomplete Popover -->
      <div
        v-if="isMentionOpen"
        role="listbox"
        aria-label="Filter by ingested source"
        class="absolute bottom-full left-0 mb-2 w-full max-w-md z-40 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] p-1.5 shadow-xl"
      >
        <div class="px-2 py-1 text-[10px] font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500 flex items-center justify-between">
          <span>Scope to source</span>
          <span class="font-medium normal-case">Enter or click to add</span>
        </div>
        <div class="max-h-56 overflow-y-auto flex flex-col gap-0.5 mt-0.5">
          <button
            v-for="(doc, idx) in mentionCandidates"
            :key="doc.id"
            type="button"
            role="option"
            :aria-selected="idx === mentionActiveIndex"
            @mouseenter="mentionActiveIndex = idx"
            @mousedown.prevent="selectMention(doc)"
            class="flex items-center justify-between gap-2.5 w-full rounded-lg px-2.5 py-2 text-left text-xs transition-colors cursor-pointer"
            :class="
              idx === mentionActiveIndex
                ? 'bg-indigo-500/10 text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300'
                : 'text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/70'
            "
          >
            <div class="flex items-center gap-2 min-w-0">
              <component
                :is="getSourceIcon(doc.source_type)"
                class="w-3.5 h-3.5 text-indigo-500 shrink-0"
              />
              <span class="truncate font-medium">{{ doc.source_name }}</span>
            </div>
            <div class="flex items-center gap-2 shrink-0">
              <span class="text-[10px] text-slate-400 dark:text-slate-500">
                {{ getSourceTypeLabel(doc.source_type) }} · {{ doc.chunk_count }}
              </span>
              <Check
                v-if="selectedDocIds.includes(doc.id)"
                class="w-3.5 h-3.5 text-indigo-500"
              />
            </div>
          </button>
        </div>
      </div>

      <form
        @submit.prevent="handleSubmit"
        class="relative flex flex-col gap-1.5 bg-white dark:bg-[#151b29] border border-slate-200/90 dark:border-slate-800/90 rounded-2xl p-2.5 shadow-[0_8px_30px_rgb(15,23,42,0.06)] dark:shadow-[0_8px_30px_rgb(0,0,0,0.3)] focus-within:ring-2 focus-within:ring-indigo-500/20 focus-within:border-indigo-500/70 transition-all"
      >
        <!-- Selected Source Scope Chips -->
        <div
          v-if="selectedDocs.length > 0"
          class="flex flex-wrap items-center gap-1.5 px-2 pt-1 pb-0.5"
        >
          <span class="text-[10px] font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500 mr-0.5">
            Scoped:
          </span>
          <span
            v-for="doc in selectedDocs"
            :key="doc.id"
            class="inline-flex items-center gap-1.5 rounded-lg border border-indigo-500/25 bg-indigo-500/10 px-2 py-0.5 text-[11px] font-medium text-indigo-700 dark:text-indigo-300 max-w-[220px]"
          >
            <component
              :is="getSourceIcon(doc.source_type)"
              class="w-3 h-3 shrink-0"
            />
            <span class="truncate">{{ doc.source_name }}</span>
            <button
              type="button"
              @click="toggleDocId(doc.id)"
              :aria-label="`Remove ${doc.source_name} filter`"
              class="rounded p-0.5 hover:bg-indigo-500/20 transition-colors cursor-pointer"
            >
              <X class="w-2.5 h-2.5" />
            </button>
          </span>
          <button
            v-if="selectedDocs.length > 1"
            type="button"
            @click="clearAllSources"
            class="text-[11px] font-medium text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 px-1.5 py-0.5 rounded transition-colors cursor-pointer"
          >
            Clear all
          </button>
        </div>

        <label :for="composerId" class="sr-only">Ask a question about your documents</label>
        <Textarea
          :id="composerId"
          ref="messageInput"
          v-model="newMessage"
          @input="handleInput"
          @click="syncCursor"
          @keyup="syncCursor"
          @keydown="handleKeyDown"
          placeholder="Ask a question or type @ to scope to a source…"
          rows="1"
          :disabled="isTyping || disabled"
          class="chat-composer-textarea w-full bg-transparent border-0 ring-0 focus-visible:ring-0 focus-visible:ring-offset-0 resize-none py-2 px-3 text-slate-800 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 text-sm leading-relaxed"
        />

        <div class="flex items-center justify-between gap-2 px-1 pt-1 border-t border-slate-100 dark:border-slate-800/70">
          <div class="flex items-center gap-1.5 min-w-0 flex-wrap">
            <!-- Quick Model Switcher -->
            <DropdownMenu>
              <DropdownMenuTrigger as-child>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  :disabled="isTyping || isUpdatingModel"
                  aria-label="Switch chat model"
                  class="h-7 px-2.5 gap-1.5 rounded-lg text-xs font-medium text-slate-600 dark:text-slate-300 bg-slate-50 dark:bg-slate-900/70 border border-slate-200/80 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-slate-100 cursor-pointer"
                >
                  <Cpu class="w-3.5 h-3.5 text-indigo-500 shrink-0" />
                  <span class="truncate max-w-[150px]">{{ activeModelLabel }}</span>
                  <span
                    v-if="activeProviderLabel"
                    class="hidden sm:inline text-[10px] text-slate-400 dark:text-slate-500"
                  >
                    · {{ activeProviderLabel }}
                  </span>
                  <ChevronDown class="w-3 h-3 text-slate-400 shrink-0" />
                </Button>
              </DropdownMenuTrigger>

              <DropdownMenuContent
                side="top"
                align="start"
                class="w-64 max-h-80 overflow-y-auto p-1 border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] text-slate-700 dark:text-slate-300 rounded-xl shadow-xl"
              >
                <template v-for="(provider, idx) in LLM_PROVIDERS" :key="provider.id">
                  <DropdownMenuSeparator
                    v-if="idx > 0"
                    class="h-px bg-slate-200 dark:bg-slate-800 my-1"
                  />
                  <DropdownMenuLabel class="flex items-center justify-between px-2 py-1 text-[10px] font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                    <span>{{ provider.label }}</span>
                    <span
                      v-if="!apiKeys[provider.id]?.trim()"
                      class="text-[9px] font-medium normal-case text-amber-600 dark:text-amber-400"
                    >
                      No key
                    </span>
                  </DropdownMenuLabel>

                  <DropdownMenuItem
                    v-for="model in provider.models"
                    :key="model.id"
                    @select="selectModel(provider.id, model.id)"
                    class="flex items-center justify-between gap-2 px-2 py-1.5 text-xs rounded-lg cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 focus:bg-slate-100 dark:focus:bg-slate-800 outline-none"
                  >
                    <span
                      class="truncate"
                      :class="
                        selectedProvider === provider.id && selectedModel === model.id
                          ? 'font-semibold text-indigo-600 dark:text-indigo-400'
                          : 'text-slate-700 dark:text-slate-200'
                      "
                    >
                      {{ model.label }}
                    </span>
                    <Check
                      v-if="selectedProvider === provider.id && selectedModel === model.id"
                      class="w-3.5 h-3.5 text-indigo-500 shrink-0"
                    />
                  </DropdownMenuItem>
                </template>
              </DropdownMenuContent>
            </DropdownMenu>

            <!-- Source Filter Picker -->
            <DropdownMenu>
              <DropdownMenuTrigger as-child>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  :disabled="isTyping"
                  aria-label="Filter knowledge sources"
                  class="h-7 px-2.5 gap-1.5 rounded-lg text-xs font-medium border cursor-pointer transition-colors"
                  :class="
                    selectedDocs.length > 0
                      ? 'bg-indigo-500/10 border-indigo-500/30 text-indigo-700 dark:text-indigo-300 hover:bg-indigo-500/15'
                      : 'text-slate-600 dark:text-slate-300 bg-slate-50 dark:bg-slate-900/70 border-slate-200/80 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-slate-100'
                  "
                >
                  <AtSign class="w-3.5 h-3.5 text-indigo-500 shrink-0" />
                  <span class="truncate max-w-[130px]">{{ sourceFilterLabel }}</span>
                  <ChevronDown class="w-3 h-3 opacity-60 shrink-0" />
                </Button>
              </DropdownMenuTrigger>

              <DropdownMenuContent
                side="top"
                align="start"
                class="w-72 max-h-80 overflow-y-auto p-1 border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] text-slate-700 dark:text-slate-300 rounded-xl shadow-xl"
              >
                <DropdownMenuLabel class="px-2 py-1 text-[10px] font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                  Knowledge Scope
                </DropdownMenuLabel>

                <DropdownMenuItem
                  @select="clearAllSources"
                  class="flex items-center justify-between gap-2 px-2 py-1.5 text-xs rounded-lg cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 focus:bg-slate-100 dark:focus:bg-slate-800 outline-none"
                >
                  <span
                    :class="
                      selectedDocs.length === 0
                        ? 'font-semibold text-indigo-600 dark:text-indigo-400'
                        : 'text-slate-700 dark:text-slate-200'
                    "
                  >
                    All completed sources
                  </span>
                  <Check v-if="selectedDocs.length === 0" class="w-3.5 h-3.5 text-indigo-500 shrink-0" />
                </DropdownMenuItem>

                <DropdownMenuSeparator class="h-px bg-slate-200 dark:bg-slate-800 my-1" />

                <template v-if="documents.length > 0">
                  <DropdownMenuItem
                    v-for="doc in documents"
                    :key="doc.id"
                    @select.prevent="toggleDocId(doc.id)"
                    class="flex items-center justify-between gap-2 px-2 py-1.5 text-xs rounded-lg cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 focus:bg-slate-100 dark:focus:bg-slate-800 outline-none"
                  >
                    <div class="flex items-center gap-2 min-w-0">
                      <component
                        :is="getSourceIcon(doc.source_type)"
                        class="w-3.5 h-3.5 text-indigo-500 shrink-0"
                      />
                      <div class="min-w-0">
                        <p
                          class="truncate"
                          :class="
                            selectedDocIds.includes(doc.id)
                              ? 'font-semibold text-indigo-600 dark:text-indigo-400'
                              : 'text-slate-700 dark:text-slate-200'
                          "
                        >
                          {{ doc.source_name }}
                        </p>
                        <p class="text-[10px] text-slate-400 dark:text-slate-500">
                          {{ getSourceTypeLabel(doc.source_type) }} · {{ doc.chunk_count }} chunks
                        </p>
                      </div>
                    </div>
                    <Check
                      v-if="selectedDocIds.includes(doc.id)"
                      class="w-3.5 h-3.5 text-indigo-500 shrink-0"
                    />
                  </DropdownMenuItem>
                </template>

                <div
                  v-else
                  class="px-2.5 py-2 text-xs text-slate-400 dark:text-slate-500"
                >
                  No completed sources yet. Ingest a PDF, URL, or GitHub repo first.
                </div>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>

          <div class="flex items-center gap-2.5 shrink-0">
            <span class="hidden md:inline text-[10px] text-slate-400 dark:text-slate-500">
              @ to filter · Enter to send
            </span>

            <!-- Send Button -->
            <Button
              type="submit"
              size="icon"
              variant="default"
              aria-label="Send message"
              :disabled="!newMessage.trim() || isTyping || disabled"
              class="h-8 w-8 bg-gradient-to-br from-indigo-500 to-purple-600 hover:from-indigo-600 hover:to-purple-700 text-white rounded-xl shadow-sm transition-all shrink-0 cursor-pointer disabled:opacity-45"
            >
              <ArrowUp class="w-4 h-4" />
            </Button>
          </div>
        </div>
      </form>
    </div>
  </div>
</template>

<style scoped>
.chat-composer-textarea {
  field-sizing: content;
  height: auto;
  min-height: 44px;
  max-height: 160px;
}
</style>
