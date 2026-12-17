<template>
  <div class="relative flex w-full h-screen overflow-hidden bg-slate-50 dark:bg-[#121620]">
    <!-- Left Chat History Sidebar -->
    <ChatSidebar
      :chats="chatHistory"
      :active-chat-id="activeChatId"
      :is-pending="createChatMutation.isPending.value"
      :collapsed="isSidebarCollapsed"
      @select-chat="selectChat"
      @create-chat="createNewChat"
      @rename-chat="renameChat"
      @toggle-archive="toggleArchiveChat"
      @delete-chat="requestDeleteChat"
    />

    <!-- Chat Sidebar Collapse / Expand Arrow -->
    <button
      type="button"
      @click="isSidebarCollapsed = !isSidebarCollapsed"
      :aria-expanded="!isSidebarCollapsed"
      :aria-label="isSidebarCollapsed ? 'Expand chat sidebar' : 'Collapse chat sidebar'"
      :title="isSidebarCollapsed ? 'Expand chat sidebar' : 'Collapse chat sidebar'"
      class="absolute top-5 z-30 flex h-6 w-6 items-center justify-center rounded-full border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] text-slate-500 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-100 dark:hover:bg-slate-800 shadow-sm transition-all duration-300 ease-in-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 cursor-pointer"
      :class="isSidebarCollapsed ? 'left-3' : 'left-64 -translate-x-1/2'"
    >
      <ChevronLeft
        class="h-3.5 w-3.5 transition-transform duration-300 ease-in-out"
        :class="{ 'rotate-180': isSidebarCollapsed }"
      />
    </button>

    <!-- Right Main Chat Workspace -->
    <div class="flex flex-col flex-1 min-w-0 h-full relative">
      <!-- Header -->
      <ChatHeader
        :active-chat="activeChat || null"
        :connected="connected"
        :sidebar-collapsed="isSidebarCollapsed"
        :can-export="displayMessages.length > 0"
        @new-chat="createNewChat"
        @rename-chat="renameChat"
        @toggle-archive="toggleArchiveChat"
        @export-chat="exportActiveChat"
        @delete-chat="requestDeleteChat"
      />

      <!-- Messages Stream -->
      <ChatMessages
        :messages="displayMessages"
        :is-initializing="isInitializing"
        :is-loading-messages="isLoadingMessages"
        :is-typing="isTyping"
        :streaming-content="streamingContent"
        :status-message="statusMessage"
        :active-chat-id="activeChatId"
        :user-name="userData?.name"
        :disabled="!connected || createChatMutation.isPending.value"
        @select-prompt="handleSendMessage"
      />

      <!-- Input Bar -->
      <ChatInput
        :is-typing="isTyping"
        :disabled="!connected || createChatMutation.isPending.value"
        :selected-provider="selectedProvider"
        :selected-model="selectedModel"
        :api-keys="apiKeys"
        :is-updating-model="updateProfileMutation.isPending.value"
        :documents="availableDocuments"
        :selected-doc-ids="selectedDocIds"
        @update:selected-doc-ids="selectedDocIds = $event"
        @send-message="handleSendMessage"
        @change-model="handleChangeModel"
      />
    </div>

    <ConfirmDialog
      v-model:open="deleteDialogOpen"
      title="Delete chat?"
      :description="`Are you sure you want to delete &quot;${pendingDeleteChat?.title || ''}&quot;? All messages in this conversation will be permanently removed.`"
      confirm-label="Delete Chat"
      @confirm="confirmDeleteChat"
      @cancel="pendingDeleteChat = null"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useQueryClient } from '@tanstack/vue-query'
import { ChevronLeft } from 'lucide-vue-next'
import { toast } from 'vue-sonner'
import {
  useGetChats,
  useCreateChat,
  useGetMessages,
  useUpdateChat,
  useDeleteChat,
} from '@/api/chat'
import { useGetUser, useUpdateProfile } from '@/api/auth'
import { useGetDocuments } from '@/api/ingestion'
import { useSocketChat } from '@/composables/useSocketChat'
import {
  inferProviderFromModel,
  isProviderId,
  LLM_PROVIDERS,
  normalizeApiKeys,
  type ProviderApiKeys,
  type ProviderId,
} from '@/lib/llmProviders'
import { getApiErrorMessage } from '@/lib/utils'
import type { Message, Session } from '@/types'

// Modular chat components
import ConfirmDialog from '@/components/common/ConfirmDialog.vue'
import ChatSidebar from '@/components/chat/ChatSidebar.vue'
import ChatHeader from '@/components/chat/ChatHeader.vue'
import ChatMessages from '@/components/chat/ChatMessages.vue'
import ChatInput from '@/components/chat/ChatInput.vue'

// ── State ────────────────────────────────────────────────────────────────────
const route = useRoute()
const router = useRouter()
const activeChatId = ref<string | null>(null)
const isSidebarCollapsed = ref(false)
const isTyping = ref(false)
const isInitializing = ref(false)
const localMessages = ref<Message[]>([])
const pendingDeleteChat = ref<Session | null>(null)
const deleteDialogOpen = ref(false)
const selectedDocIds = ref<string[]>([])

// ── Queries & mutations ───────────────────────────────────────────────────────
const queryClient = useQueryClient()
const { data: userData } = useGetUser()
const updateProfileMutation = useUpdateProfile()
const getChatsQuery = useGetChats()
const getDocumentsQuery = useGetDocuments()
const createChatMutation = useCreateChat()
const updateChatMutation = useUpdateChat()
const deleteChatMutation = useDeleteChat()

const availableDocuments = computed(() =>
  (getDocumentsQuery.data.value || []).filter((doc) => doc.status === 'completed')
)

watch(availableDocuments, (docs) => {
  if (selectedDocIds.value.length === 0) return
  const validIds = new Set(docs.map((doc) => doc.id))
  const filtered = selectedDocIds.value.filter((id) => validIds.has(id))
  if (filtered.length !== selectedDocIds.value.length) {
    selectedDocIds.value = filtered
  }
})

const selectedProvider = ref<ProviderId | ''>('')
const selectedModel = ref('')
const apiKeys = ref<ProviderApiKeys>({
  google: '',
  openai: '',
  anthropic: '',
  ollama: '',
})

watch(
  userData,
  (user) => {
    if (!user) return
    apiKeys.value = normalizeApiKeys(user.profile?.api_keys)
    const savedModel = String(user.profile?.models_config?.default_model || '').trim()
    const savedProvider = user.profile?.models_config?.default_provider
    selectedModel.value = savedModel
    selectedProvider.value = isProviderId(savedProvider)
      ? savedProvider
      : savedModel
      ? inferProviderFromModel(savedModel)
      : ''
  },
  { immediate: true }
)

const { data: messages, isLoading: isLoadingMessages } = useGetMessages(activeChatId)

const chatHistory = computed(() => getChatsQuery.data.value || [])
const activeChat = computed(() => chatHistory.value.find((c) => c.id === activeChatId.value))

// ── Socket.IO ─────────────────────────────────────────────────────────────────
const {
  connected,
  streamingContent,
  statusMessage,
  sendMessage: socketSend,
  onMessageSaved,
  onChunk,
  onDone,
  onError: onSocketError,
} = useSocketChat()

onMessageSaved((msg) => {
  localMessages.value.push(msg as Message)
})

onChunk(() => {
  /* streamingContent is reactive — ChatMessages watches it automatically */
})

onDone((msg) => {
  localMessages.value.push(msg as Message)
  isTyping.value = false
  if (activeChatId.value) {
    queryClient.invalidateQueries({ queryKey: ['messages', activeChatId.value] })
  }
  queryClient.invalidateQueries({ queryKey: ['usage-analytics'] })
  setTimeout(() => {
    localMessages.value = []
  }, 300)
})

onSocketError((message) => {
  isTyping.value = false
  toast.error(message || 'Socket error — please try again.')
})

// ── Computed display messages ─────────────────────────────────────────────────
const displayMessages = computed(() => {
  const serverMsgs = messages.value || []
  const serverIds = new Set(serverMsgs.map((m: Message) => m.id))
  const extras = localMessages.value.filter((m) => !serverIds.has(m.id))
  return [...serverMsgs, ...extras]
})

// ── Actions ───────────────────────────────────────────────────────────────────
const buildSessionTitle = (firstMessage: string): string => {
  const normalized = firstMessage.replace(/\s+/g, ' ').trim()
  if (!normalized) return 'New Chat'
  return normalized.length > 48 ? `${normalized.slice(0, 48).trimEnd()}…` : normalized
}

const handleSendMessage = async (messageContent: string) => {
  if (!connected.value || createChatMutation.isPending.value) return
  if (!selectedModel.value) {
    toast.warning('Please select a chat model from the picker below or in Settings before sending.')
    return
  }

  const autoTitle = buildSessionTitle(messageContent)
  let targetChatId = activeChatId.value

  if (!targetChatId) {
    try {
      const newChat = await createChatMutation.mutateAsync({
        title: autoTitle,
      })
      queryClient.setQueryData<Session[]>(['chats'], (existing = []) => {
        if (existing.some((c) => c.id === newChat.id)) return existing
        return [newChat, ...existing]
      })
      activeChatId.value = newChat.id
      targetChatId = newChat.id
    } catch (error: unknown) {
      toast.error(getApiErrorMessage(error, 'Failed to create chat'))
      return
    }
  } else if (
    displayMessages.value.length === 0 &&
    (activeChat.value?.title === 'New Chat' || activeChat.value?.title === 'New Session')
  ) {
    updateChatMutation
      .mutateAsync({ sessionId: targetChatId, payload: { title: autoTitle } })
      .catch(() => {})
  }

  isTyping.value = true
  socketSend(targetChatId, messageContent, {
    provider: selectedProvider.value || undefined,
    model: selectedModel.value || undefined,
    docIds: selectedDocIds.value,
  })
}

const handleChangeModel = async ({
  provider,
  model,
}: {
  provider: ProviderId
  model: string
}) => {
  const previousProvider = selectedProvider.value
  const previousModel = selectedModel.value
  selectedProvider.value = provider
  selectedModel.value = model

  try {
    await updateProfileMutation.mutateAsync({
      models_config: {
        default_provider: provider,
        default_model: model,
      },
    })
    const providerMeta = LLM_PROVIDERS.find((p) => p.id === provider)
    const modelLabel =
      providerMeta?.models.find((m) => m.id === model)?.label || model
    if (!apiKeys.value[provider]?.trim()) {
      toast.warning(
        `Switched to ${modelLabel} — add your ${providerMeta?.label || provider} API key in Settings before sending.`
      )
    } else {
      toast.success(`Switched to ${modelLabel}`)
    }
  } catch (error: unknown) {
    selectedProvider.value = previousProvider
    selectedModel.value = previousModel
    toast.error(getApiErrorMessage(error, 'Failed to switch model'))
  }
}

const createNewChat = () => {
  activeChatId.value = null
  localMessages.value = []
  selectedDocIds.value = []
  isTyping.value = false
}

const selectChat = (chatId: string) => {
  if (chatId === activeChatId.value) return
  localMessages.value = []
  selectedDocIds.value = []
  isTyping.value = false
  activeChatId.value = chatId
}

const renameChat = async ({ id, title }: { id: string; title: string }) => {
  try {
    await updateChatMutation.mutateAsync({ sessionId: id, payload: { title } })
    toast.success('Chat renamed')
  } catch (error: unknown) {
    toast.error(getApiErrorMessage(error, 'Failed to rename chat'))
  }
}

const toggleArchiveChat = async ({ id, archived }: { id: string; archived: boolean }) => {
  try {
    await updateChatMutation.mutateAsync({ sessionId: id, payload: { archived } })
    if (archived && activeChatId.value === id) {
      activeChatId.value = null
      localMessages.value = []
      isTyping.value = false
    }
    toast.success(archived ? 'Chat archived' : 'Chat restored to active chats')
  } catch (error: unknown) {
    toast.error(getApiErrorMessage(error, 'Failed to update chat'))
  }
}

const requestDeleteChat = (chat: Session) => {
  pendingDeleteChat.value = chat
  deleteDialogOpen.value = true
}

const confirmDeleteChat = async () => {
  const chat = pendingDeleteChat.value
  pendingDeleteChat.value = null
  if (!chat) return

  try {
    await deleteChatMutation.mutateAsync(chat.id)
    if (activeChatId.value === chat.id) {
      activeChatId.value = null
      localMessages.value = []
      isTyping.value = false
    }
    toast.success('Chat deleted')
  } catch (error: unknown) {
    toast.error(getApiErrorMessage(error, 'Failed to delete chat'))
  }
}

const exportActiveChat = () => {
  const chat = activeChat.value
  const msgs = displayMessages.value
  if (!chat || msgs.length === 0) {
    toast.error('No messages to export')
    return
  }

  const lines: string[] = [
    `# ${chat.title || 'Talk2Docs Chat'}`,
    '',
    `_Exported from Talk2Docs · ${new Date().toLocaleString()}_`,
    '',
    '---',
    '',
  ]

  for (const msg of msgs) {
    const roleLabel = msg.role === 'user' ? 'You' : 'Assistant'
    const timestamp = msg.created_at ? new Date(msg.created_at).toLocaleString() : ''
    lines.push(timestamp ? `## ${roleLabel} (${timestamp})` : `## ${roleLabel}`)
    lines.push('')
    lines.push(msg.content)
    lines.push('')

    if (msg.role === 'assistant' && msg.citations && msg.citations.length > 0) {
      lines.push('**Sources:**')
      for (const citation of msg.citations) {
        const cleanedExcerpt = citation.chunk_text.replace(/\s+/g, ' ').trim()
        lines.push(`- **${citation.source_name}**: ${cleanedExcerpt}`)
      }
      lines.push('')
    }

    lines.push('---')
    lines.push('')
  }

  const markdown = lines.join('\n')
  const slug = (chat.title || 'talk2docs-chat')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 60)
  const filename = `${slug || 'talk2docs-chat'}.md`

  const blob = new Blob([markdown], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
  toast.success(`Exported "${filename}"`)
}

// ── Lifecycle ─────────────────────────────────────────────────────────────────
const wantsNewChat = () => route.query.new === '1' || route.query.new === 'true'

watch(
  () => route.query.new,
  (val) => {
    if (val === '1' || val === 'true') {
      createNewChat()
      router.replace({ path: '/secure/chat' })
    }
  }
)

onMounted(() => {
  createNewChat()
  if (wantsNewChat()) {
    router.replace({ path: '/secure/chat' })
  }
})
</script>
