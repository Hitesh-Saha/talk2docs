<script setup lang="ts">
import { nextTick, ref } from 'vue'
import {
  Archive,
  ArchiveRestore,
  MessageSquare,
  MoreVertical,
  Pencil,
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
import { formatDate } from '@/lib/utils'
import type { Session } from '@/types'

const props = defineProps<{
  chat: Session
  isActive: boolean
}>()

const emit = defineEmits<{
  (e: 'select', id: string): void
  (e: 'rename', payload: { id: string; title: string }): void
  (e: 'toggle-archive', payload: { id: string; archived: boolean }): void
  (e: 'delete', chat: Session): void
}>()

const isEditing = ref(false)
const draftTitle = ref('')
const renameInputRef = ref<HTMLInputElement | null>(null)
const pendingFocusRename = ref(false)

const startRename = () => {
  draftTitle.value = props.chat.title
  isEditing.value = true
  pendingFocusRename.value = true
  nextTick(() => {
    renameInputRef.value?.focus()
    renameInputRef.value?.select()
  })
}

const cancelRename = () => {
  isEditing.value = false
  draftTitle.value = ''
}

const commitRename = () => {
  if (!isEditing.value) return
  const trimmed = draftTitle.value.trim()
  isEditing.value = false
  if (trimmed && trimmed !== props.chat.title) {
    emit('rename', { id: props.chat.id, title: trimmed })
  }
}

const handleMenuCloseAutoFocus = (event: Event) => {
  if (pendingFocusRename.value) {
    event.preventDefault()
    pendingFocusRename.value = false
    nextTick(() => {
      renameInputRef.value?.focus()
      renameInputRef.value?.select()
    })
  }
}
</script>

<template>
  <div
    @click="!isEditing && emit('select', chat.id)"
    class="flex items-center gap-2.5 p-2 rounded-lg border text-left transition-all duration-200 group cursor-pointer select-none"
    :class="
      isActive
        ? 'bg-indigo-500/10 dark:bg-indigo-500/15 border-indigo-500/20 text-indigo-600 dark:text-indigo-400'
        : 'border-transparent text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/40 hover:text-slate-800 dark:hover:text-slate-200'
    "
  >
    <div
      class="w-7 h-7 rounded-md flex items-center justify-center shrink-0 transition-colors"
      :class="
        isActive
          ? 'bg-indigo-500/10 text-indigo-600 dark:text-indigo-400'
          : 'bg-slate-100 dark:bg-slate-800/70 text-slate-500'
      "
    >
      <Archive v-if="chat.archived" class="w-3.5 h-3.5" />
      <MessageSquare v-else class="w-3.5 h-3.5" />
    </div>

    <div class="flex-1 min-w-0">
      <input
        v-if="isEditing"
        ref="renameInputRef"
        v-model="draftTitle"
        type="text"
        aria-label="Rename chat title"
        @click.stop
        @keydown.enter.prevent="commitRename"
        @keydown.esc.prevent="cancelRename"
        @blur="commitRename"
        class="w-full rounded px-1.5 py-0.5 text-xs font-semibold bg-white dark:bg-slate-900 border border-indigo-500 text-slate-800 dark:text-slate-100 focus:outline-none"
      />
      <template v-else>
        <p
          class="text-xs font-semibold truncate transition-colors"
          :class="
            isActive
              ? 'text-indigo-600 dark:text-indigo-400'
              : 'text-slate-800 dark:text-slate-200'
          "
          :title="chat.title"
        >
          {{ chat.title }}
        </p>
        <p class="text-[10px] text-slate-400 dark:text-slate-500 mt-0.5">
          {{ formatDate(chat.created_at) }}
        </p>
      </template>
    </div>

    <DropdownMenu v-if="!isEditing">
      <DropdownMenuTrigger as-child>
        <Button
          size="icon-sm"
          variant="ghost"
          :aria-label="`Actions for ${chat.title}`"
          @click.stop
          class="h-7 w-7 opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 data-[state=open]:opacity-100 transition-opacity text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-200/60 dark:hover:bg-slate-800 shrink-0"
        >
          <MoreVertical class="w-3.5 h-3.5" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent
        align="end"
        @close-auto-focus="handleMenuCloseAutoFocus"
        class="w-40 p-1 border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] text-slate-700 dark:text-slate-300 rounded-lg shadow-lg"
      >
        <DropdownMenuItem
          @select="startRename"
          class="flex items-center gap-2 px-2 py-1.5 text-xs rounded cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 focus:bg-slate-100 dark:focus:bg-slate-800 outline-none"
        >
          <Pencil class="w-3.5 h-3.5 text-slate-500" />
          <span>Rename</span>
        </DropdownMenuItem>

        <DropdownMenuItem
          @select="emit('toggle-archive', { id: chat.id, archived: !chat.archived })"
          class="flex items-center gap-2 px-2 py-1.5 text-xs rounded cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 focus:bg-slate-100 dark:focus:bg-slate-800 outline-none"
        >
          <ArchiveRestore v-if="chat.archived" class="w-3.5 h-3.5 text-indigo-500" />
          <Archive v-else class="w-3.5 h-3.5 text-slate-500" />
          <span>{{ chat.archived ? 'Unarchive' : 'Archive' }}</span>
        </DropdownMenuItem>

        <DropdownMenuSeparator class="h-px bg-slate-200 dark:bg-slate-800 my-1" />

        <DropdownMenuItem
          @select="emit('delete', chat)"
          class="flex items-center gap-2 px-2 py-1.5 text-xs rounded cursor-pointer text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-950/30 focus:bg-rose-50 dark:focus:bg-rose-950/30 outline-none"
        >
          <Trash2 class="w-3.5 h-3.5" />
          <span>Delete</span>
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  </div>
</template>
