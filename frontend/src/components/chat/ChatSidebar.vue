<script setup lang="ts">
import { computed, ref, useId } from 'vue'
import { Archive, MessageSquare, Plus, Search, X } from 'lucide-vue-next'
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import EmptyState from '@/components/common/EmptyState.vue'
import ChatSidebarItem from '@/components/chat/ChatSidebarItem.vue'
import type { Session } from '@/types'

const props = defineProps<{
  chats: Session[]
  activeChatId: string | null
  isPending: boolean
  collapsed?: boolean
}>()

const emit = defineEmits<{
  (e: 'select-chat', id: string): void
  (e: 'create-chat'): void
  (e: 'rename-chat', payload: { id: string; title: string }): void
  (e: 'toggle-archive', payload: { id: string; archived: boolean }): void
  (e: 'delete-chat', chat: Session): void
}>()

const currentTab = ref<'active' | 'archived'>('active')
const searchQuery = ref('')
const searchInputId = useId()

const normalizedQuery = computed(() => searchQuery.value.trim().toLowerCase())

const matchesSearch = (chat: Session) => {
  if (!normalizedQuery.value) return true
  return chat.title.toLowerCase().includes(normalizedQuery.value)
}

const activeChats = computed(() => props.chats.filter((chat) => !chat.archived && matchesSearch(chat)))
const archivedChats = computed(() => props.chats.filter((chat) => chat.archived && matchesSearch(chat)))

const handleCreateChat = () => {
  currentTab.value = 'active'
  emit('create-chat')
}
</script>

<template>
  <aside
    :inert="collapsed"
    :aria-hidden="collapsed"
    class="flex flex-col h-screen bg-white dark:bg-[#151b29] select-none shrink-0 transition-all duration-300 ease-in-out overflow-hidden"
    :class="
      collapsed
        ? 'w-0 p-0 border-r-0 opacity-0'
        : 'w-64 p-3 border-r border-slate-200 dark:border-slate-800 opacity-100'
    "
  >
    <!-- Header -->
    <div class="flex items-center justify-between p-1.5 mb-2 shrink-0">
      <h2 class="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
        Chats
      </h2>
      <Button
        size="icon-sm"
        variant="ghost"
        @click="handleCreateChat"
        :disabled="isPending"
        title="New Chat"
        aria-label="New Chat"
        class="text-slate-500 hover:text-slate-800 dark:hover:text-slate-100"
      >
        <Plus class="w-4 h-4" />
      </Button>
    </div>

    <Separator class="bg-slate-200 dark:bg-slate-800 mb-3" />

    <!-- Search Conversations -->
    <div class="relative mb-3 shrink-0">
      <label :for="searchInputId" class="sr-only">Search conversations</label>
      <Search
        class="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400 dark:text-slate-500"
        aria-hidden="true"
      />
      <input
        :id="searchInputId"
        v-model="searchQuery"
        type="text"
        placeholder="Search chats…"
        @keydown.esc="searchQuery = ''"
        class="w-full h-8 rounded-lg border border-slate-200/90 dark:border-slate-800 bg-slate-50/80 dark:bg-slate-900/60 pl-8 pr-7 text-xs text-slate-800 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-all"
      />
      <button
        v-if="searchQuery"
        type="button"
        @click="searchQuery = ''"
        aria-label="Clear chat search"
        class="absolute right-1.5 top-1/2 -translate-y-1/2 p-1 rounded text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 transition-colors cursor-pointer"
      >
        <X class="w-3 h-3" />
      </button>
    </div>

    <!-- Top Tabs -->
    <Tabs v-model="currentTab" class="flex flex-col flex-1 min-h-0">
      <TabsList class="grid w-full grid-cols-2 mb-3 bg-slate-100 dark:bg-slate-900/60 p-1 rounded-lg h-auto shrink-0">
        <TabsTrigger
          value="active"
          class="flex items-center justify-center gap-1.5 py-1.5 text-xs font-semibold text-slate-500 dark:text-slate-400 data-[state=active]:bg-white dark:data-[state=active]:bg-[#151b29] data-[state=active]:text-indigo-600 dark:data-[state=active]:text-indigo-400 data-[state=active]:shadow-sm rounded-md transition-all cursor-pointer"
        >
          <span>Active</span>
          <span class="px-1.5 py-0 rounded-full bg-slate-200/70 dark:bg-slate-800 text-[10px] tabular-nums">
            {{ activeChats.length }}
          </span>
        </TabsTrigger>
        <TabsTrigger
          value="archived"
          class="flex items-center justify-center gap-1.5 py-1.5 text-xs font-semibold text-slate-500 dark:text-slate-400 data-[state=active]:bg-white dark:data-[state=active]:bg-[#151b29] data-[state=active]:text-indigo-600 dark:data-[state=active]:text-indigo-400 data-[state=active]:shadow-sm rounded-md transition-all cursor-pointer"
        >
          <span>Archived</span>
          <span class="px-1.5 py-0 rounded-full bg-slate-200/70 dark:bg-slate-800 text-[10px] tabular-nums">
            {{ archivedChats.length }}
          </span>
        </TabsTrigger>
      </TabsList>

      <TabsContent value="active" class="flex-1 min-h-0 overflow-y-auto pr-1 mt-0 focus-visible:outline-none">
        <EmptyState
          v-if="activeChats.length === 0"
          :icon="normalizedQuery ? Search : MessageSquare"
          :title="normalizedQuery ? 'No matching chats' : 'No active chats'"
        />
        <div v-else class="flex flex-col gap-1">
          <ChatSidebarItem
            v-for="chat in activeChats"
            :key="chat.id"
            :chat="chat"
            :is-active="chat.id === activeChatId"
            @select="emit('select-chat', $event)"
            @rename="emit('rename-chat', $event)"
            @toggle-archive="emit('toggle-archive', $event)"
            @delete="emit('delete-chat', $event)"
          />
        </div>
      </TabsContent>

      <TabsContent value="archived" class="flex-1 min-h-0 overflow-y-auto pr-1 mt-0 focus-visible:outline-none">
        <EmptyState
          v-if="archivedChats.length === 0"
          :icon="normalizedQuery ? Search : Archive"
          :title="normalizedQuery ? 'No matching chats' : 'No archived chats'"
        />
        <div v-else class="flex flex-col gap-1">
          <ChatSidebarItem
            v-for="chat in archivedChats"
            :key="chat.id"
            :chat="chat"
            :is-active="chat.id === activeChatId"
            @select="emit('select-chat', $event)"
            @rename="emit('rename-chat', $event)"
            @toggle-archive="emit('toggle-archive', $event)"
            @delete="emit('delete-chat', $event)"
          />
        </div>
      </TabsContent>
    </Tabs>
  </aside>
</template>
