<script setup lang="ts">
import { nextTick, ref } from 'vue'
import {
  Archive,
  ArchiveRestore,
  Download,
  MessageSquarePlus,
  MessagesSquare,
  MoreVertical,
  Pencil,
  Plus,
  Settings,
  SquarePen,
  Trash2,
} from 'lucide-vue-next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { Session } from '@/types'

const props = defineProps<{
  activeChat: Session | null
  /** Whether the Socket.IO connection is live */
  connected: boolean
  sidebarCollapsed?: boolean
  canExport?: boolean
}>()

const emit = defineEmits<{
  (e: 'new-chat'): void
  (e: 'rename-chat', payload: { id: string; title: string }): void
  (e: 'toggle-archive', payload: { id: string; archived: boolean }): void
  (e: 'export-chat'): void
  (e: 'delete-chat', chat: Session): void
}>()

const isEditingTitle = ref(false)
const draftTitle = ref('')
const titleInputRef = ref<HTMLInputElement | null>(null)
const pendingFocusRename = ref(false)

const startRename = () => {
  if (!props.activeChat) return
  draftTitle.value = props.activeChat.title
  isEditingTitle.value = true
  pendingFocusRename.value = true
  nextTick(() => {
    titleInputRef.value?.focus()
    titleInputRef.value?.select()
  })
}

const cancelRename = () => {
  isEditingTitle.value = false
  draftTitle.value = ''
}

const handleTitleKeyDown = (event: KeyboardEvent) => {
  if (event.key === 'Enter') {
    if (event.isComposing || event.keyCode === 229) return
    event.preventDefault()
    commitRename()
  } else if (event.key === 'Escape') {
    event.preventDefault()
    cancelRename()
  }
}

const commitRename = () => {
  if (!isEditingTitle.value || !props.activeChat) return
  const trimmed = draftTitle.value.trim()
  isEditingTitle.value = false
  if (trimmed && trimmed !== props.activeChat.title) {
    emit('rename-chat', { id: props.activeChat.id, title: trimmed })
  }
}

const handleMenuCloseAutoFocus = (event: Event) => {
  if (pendingFocusRename.value) {
    event.preventDefault()
    pendingFocusRename.value = false
    nextTick(() => {
      titleInputRef.value?.focus()
      titleInputRef.value?.select()
    })
  }
}
</script>

<template>
  <header
    class="flex items-center justify-between border-b border-slate-200/80 dark:border-slate-800/80 bg-white/85 dark:bg-[#151b29]/85 backdrop-blur-md select-none shrink-0 h-16 transition-[padding] duration-300 ease-in-out z-20"
    :class="sidebarCollapsed ? 'pl-12 pr-5' : 'px-6'"
  >
    <!-- Left: Contextual Chat State Icon + Conversation Identity -->
    <div class="flex items-center gap-3 min-w-0 flex-1 pr-4">
      <div
        class="flex h-9 w-9 items-center justify-center rounded-xl border shrink-0 transition-colors"
        :class="
          activeChat?.archived
            ? 'bg-amber-500/10 border-amber-500/20 text-amber-600 dark:text-amber-400'
            : activeChat
            ? 'bg-indigo-500/10 border-indigo-500/20 text-indigo-600 dark:text-indigo-400'
            : 'bg-slate-100 dark:bg-slate-800/80 border-slate-200/80 dark:border-slate-700/80 text-indigo-600 dark:text-indigo-400'
        "
        aria-hidden="true"
      >
        <Archive v-if="activeChat?.archived" class="w-4 h-4" />
        <MessagesSquare v-else-if="activeChat" class="w-4 h-4" />
        <MessageSquarePlus v-else class="w-4 h-4" />
      </div>

      <div class="min-w-0 flex-1">
        <input
          v-if="isEditingTitle"
          ref="titleInputRef"
          v-model="draftTitle"
          type="text"
          aria-label="Rename active chat"
          @keydown="handleTitleKeyDown"
          @blur="commitRename"
          class="w-full max-w-sm rounded-lg px-2.5 py-1 text-sm font-semibold bg-slate-50 dark:bg-slate-900 border border-indigo-500 text-slate-800 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
        />
        <template v-else>
          <div class="flex items-center gap-2 min-w-0">
            <h1 class="text-sm font-bold tracking-tight text-slate-800 dark:text-slate-100 truncate">
              {{ activeChat?.title || 'New Chat' }}
            </h1>
            <span
              v-if="activeChat?.archived"
              class="inline-flex items-center gap-1 rounded-full bg-amber-500/10 border border-amber-500/20 px-2 py-0.5 text-[10px] font-semibold text-amber-600 dark:text-amber-400 shrink-0"
            >
              Archived
            </span>
          </div>
          <p class="text-[11px] text-slate-500 dark:text-slate-400 truncate">
            {{
              activeChat
                ? 'Source-cited conversation with your knowledge base'
                : 'Ask questions across your PDFs, websites & GitHub repos'
            }}
          </p>
        </template>
      </div>
    </div>

    <!-- Right: Connection Status, New Chat, Options -->
    <div class="flex items-center gap-2 shrink-0">

      <!-- Connection status pill -->
      <div
        class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider transition-colors"
        :class="
          connected
            ? 'border-emerald-500/20 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400'
            : 'border-slate-200 dark:border-slate-800 bg-slate-100/70 dark:bg-slate-900/60 text-slate-400 dark:text-slate-500'
        "
        :title="connected ? 'Real-time connection active' : 'Connecting…'"
      >
        <span
          class="inline-block w-1.5 h-1.5 rounded-full"
          :class="
            connected
              ? 'bg-emerald-500 shadow-[0_0_6px_rgba(16,185,129,0.7)]'
              : 'bg-slate-300 dark:bg-slate-600 animate-pulse'
          "
        />
        <span class="hidden sm:inline">{{ connected ? 'Live' : 'Connecting' }}</span>
      </div>

      <!-- Quick New Chat Action when inside an existing chat -->
      <Button
        v-if="activeChat"
        type="button"
        variant="outline"
        size="sm"
        @click="emit('new-chat')"
        class="hidden sm:inline-flex h-8 gap-1.5 rounded-lg border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer"
      >
        <SquarePen class="w-3.5 h-3.5 text-indigo-500" />
        <span>New Chat</span>
      </Button>

      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <Button
            size="icon-sm"
            variant="ghost"
            aria-label="Chat options"
            title="Chat options"
            class="h-8 w-8 rounded-lg text-slate-500 hover:text-slate-800 dark:hover:text-slate-100 hover:bg-slate-100 dark:hover:bg-slate-800/70 cursor-pointer"
          >
            <MoreVertical class="w-4 h-4" />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent
          align="end"
          @close-auto-focus="handleMenuCloseAutoFocus"
          class="w-48 p-1 border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] text-slate-700 dark:text-slate-300 rounded-xl shadow-lg"
        >
          <DropdownMenuItem
            @select="emit('new-chat')"
            class="flex items-center gap-2 px-2.5 py-1.5 text-xs rounded-lg cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 focus:bg-slate-100 dark:focus:bg-slate-800 outline-none"
          >
            <Plus class="w-3.5 h-3.5 text-indigo-500" />
            <span>New Chat</span>
          </DropdownMenuItem>

          <template v-if="activeChat">
            <DropdownMenuItem
              @select="startRename"
              class="flex items-center gap-2 px-2.5 py-1.5 text-xs rounded-lg cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 focus:bg-slate-100 dark:focus:bg-slate-800 outline-none"
            >
              <Pencil class="w-3.5 h-3.5 text-slate-500" />
              <span>Rename Chat</span>
            </DropdownMenuItem>

            <DropdownMenuItem
              @select="emit('toggle-archive', { id: activeChat.id, archived: !activeChat.archived })"
              class="flex items-center gap-2 px-2.5 py-1.5 text-xs rounded-lg cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 focus:bg-slate-100 dark:focus:bg-slate-800 outline-none"
            >
              <ArchiveRestore v-if="activeChat.archived" class="w-3.5 h-3.5 text-indigo-500" />
              <Archive v-else class="w-3.5 h-3.5 text-slate-500" />
              <span>{{ activeChat.archived ? 'Unarchive Chat' : 'Archive Chat' }}</span>
            </DropdownMenuItem>

            <DropdownMenuItem
              :disabled="canExport === false"
              @select="emit('export-chat')"
              class="flex items-center gap-2 px-2.5 py-1.5 text-xs rounded-lg cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 focus:bg-slate-100 dark:focus:bg-slate-800 outline-none disabled:opacity-50 disabled:pointer-events-none"
            >
              <Download class="w-3.5 h-3.5 text-slate-500" />
              <span>Export as Markdown</span>
            </DropdownMenuItem>
          </template>

          <DropdownMenuSeparator class="h-px bg-slate-200 dark:bg-slate-800 my-1" />

          <DropdownMenuItem as-child>
            <router-link
              to="/secure/settings"
              class="flex items-center gap-2 px-2.5 py-1.5 text-xs rounded-lg cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 focus:bg-slate-100 dark:focus:bg-slate-800 outline-none"
            >
              <Settings class="w-3.5 h-3.5 text-slate-500" />
              <span>Model &amp; API Settings</span>
            </router-link>
          </DropdownMenuItem>

          <template v-if="activeChat">
            <DropdownMenuSeparator class="h-px bg-slate-200 dark:bg-slate-800 my-1" />

            <DropdownMenuItem
              @select="emit('delete-chat', activeChat)"
              class="flex items-center gap-2 px-2.5 py-1.5 text-xs rounded-lg cursor-pointer text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-950/30 focus:bg-rose-50 dark:focus:bg-rose-950/30 outline-none"
            >
              <Trash2 class="w-3.5 h-3.5" />
              <span>Delete Chat</span>
            </DropdownMenuItem>
          </template>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  </header>
</template>
