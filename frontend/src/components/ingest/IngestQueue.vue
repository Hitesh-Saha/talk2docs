<script setup lang="ts">
import { computed } from 'vue'
import { Loader2, CheckCircle, AlertCircle, Trash2 } from 'lucide-vue-next'
import { Button } from '@/components/ui/button'
import StatusBadge from '@/components/common/StatusBadge.vue'
import { formatDate } from '@/lib/utils'
import type { Document } from '@/types'

type ProcessingItem = {
  id: string | number
  name: string
  status: 'processing' | 'completed' | 'failed'
  progress: number
}

const props = defineProps<{
  processingQueue: ProcessingItem[]
  documents: Document[] | undefined
  isDeleting: boolean
}>()

const emit = defineEmits<{
  (e: 'delete-document', docId: string): void
}>()

const sortedDocuments = computed(() =>
  [...(props.documents || [])].sort(
    (a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
  )
)

const dateFormatOptions: Intl.DateTimeFormatOptions = {
  year: 'numeric',
  month: 'short',
  day: 'numeric',
}
</script>

<template>
  <div v-if="processingQueue.length > 0 || (documents && documents.length > 0)" class="space-y-4">
    <div class="flex items-center justify-between">
      <h2 class="text-sm font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
        {{ processingQueue.length > 0 ? 'Queue & Ingested Documents' : 'Ingested Documents' }}
      </h2>
      <span class="text-xs text-slate-400 dark:text-slate-500 tabular-nums">
        {{ (documents?.length || 0) + processingQueue.length }} total
      </span>
    </div>

    <div class="grid gap-2">
      <!-- Active Local Processing Queue Items -->
      <div
        v-for="item in processingQueue"
        :key="item.id"
        class="flex items-center gap-4 rounded-xl border border-indigo-100 dark:border-indigo-950/40 bg-indigo-50/10 dark:bg-[#151b29]/30 p-3.5 shadow-sm transition-all duration-300"
      >
        <div class="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500/10 dark:bg-indigo-500/15 text-indigo-500 shrink-0">
          <Loader2 class="h-4.5 w-4.5 animate-spin" />
        </div>
        <div class="flex-1 min-w-0">
          <p class="text-xs font-bold text-slate-800 dark:text-slate-200 truncate">
            {{ item.name }}
          </p>
          <div class="mt-1.5 h-1.5 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
            <div
              class="h-full bg-gradient-to-r from-indigo-500 to-purple-600 rounded-full transition-all duration-300"
              :style="{ width: item.progress + '%' }"
            />
          </div>
        </div>
        <StatusBadge :status="item.status" />
      </div>

      <!-- Ingested Documents List -->
      <div
        v-for="doc in sortedDocuments"
        :key="doc.id"
        class="group flex items-center gap-3.5 rounded-xl border border-slate-100 dark:border-slate-800/80 bg-white dark:bg-[#151b29]/50 p-3.5 shadow-sm hover:border-slate-200 dark:hover:border-slate-800 transition-all duration-200"
      >
        <div
          class="flex h-9 w-9 items-center justify-center rounded-xl shrink-0 transition-transform duration-200 group-hover:scale-[1.03]"
          :class="[
            doc.status === 'completed'
              ? 'bg-emerald-500/10 dark:bg-emerald-500/15 text-emerald-600 dark:text-emerald-400'
              : doc.status === 'failed'
              ? 'bg-rose-500/10 dark:bg-rose-500/15 text-rose-600 dark:text-rose-400'
              : 'bg-indigo-500/10 dark:bg-indigo-500/15 text-indigo-600 dark:text-indigo-400',
          ]"
        >
          <CheckCircle v-if="doc.status === 'completed'" class="h-4.5 w-4.5" />
          <AlertCircle v-else-if="doc.status === 'failed'" class="h-4.5 w-4.5" />
          <Loader2 v-else class="h-4.5 w-4.5 animate-spin" />
        </div>

        <div class="flex-1 min-w-0">
          <p class="text-xs font-bold text-slate-800 dark:text-slate-200 truncate">
            {{ doc.source_name }}
          </p>
          <p class="text-[10px] text-slate-500 dark:text-slate-400 mt-1 flex items-center gap-1.5 flex-wrap">
            <span class="font-semibold uppercase tracking-wider bg-slate-100 dark:bg-slate-900/60 px-1.5 py-0.5 rounded border border-slate-200/20">
              {{ doc.source_type }}
            </span>
            <span class="w-1 h-1 rounded-full bg-slate-300 dark:bg-slate-700" />
            <span>{{ doc.chunk_count }} chunks</span>
            <span class="w-1 h-1 rounded-full bg-slate-300 dark:bg-slate-700" />
            <span>{{ formatDate(doc.created_at, dateFormatOptions) }}</span>
          </p>
        </div>

        <StatusBadge :status="doc.status" />

        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label="Delete document"
          class="h-8 w-8 text-slate-400 hover:text-red-500 hover:bg-red-50/60 dark:hover:bg-red-950/20 shrink-0 opacity-0 group-hover:opacity-100 focus-visible:opacity-100 transition-opacity duration-200"
          :disabled="isDeleting"
          @click.stop="emit('delete-document', doc.id)"
        >
          <Loader2 v-if="isDeleting" class="h-4.5 w-4.5 animate-spin" />
          <Trash2 v-else class="h-4.5 w-4.5" />
        </Button>
      </div>
    </div>
  </div>
</template>
