<script setup lang="ts">
import { FileText, Plus, MessageSquare, Trash2, Loader2 } from 'lucide-vue-next'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import StatusBadge from '@/components/common/StatusBadge.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { getIconType } from '@/lib/utils'

export interface DocumentItem {
  id: string
  name: string
  type: string
  status: 'completed' | 'processing' | 'failed'
  uploadedAt: string
  chunks: number
  progress: number
}

defineProps<{
  documents: DocumentItem[]
  isDeleting: boolean
}>()

const emit = defineEmits<{
  (e: 'chat-document', doc: DocumentItem): void
  (e: 'delete-document', doc: DocumentItem): void
}>()
</script>

<template>
  <div>
    <EmptyState
      v-if="documents.length === 0"
      dashed
      :icon="FileText"
      title="No documents found"
      description="Upload or ingest some documents to get started with building vector embeddings."
    >
      <template #action>
        <router-link to="/secure/ingest">
          <Button class="font-semibold bg-gradient-to-r from-indigo-500 to-purple-600 hover:opacity-95 text-white shadow-md shadow-indigo-500/25">
            <Plus class="w-4 h-4 mr-1.5" />
            Upload Documents
          </Button>
        </router-link>
      </template>
    </EmptyState>

    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 animate-fade-in">
      <Card
        v-for="doc in documents"
        :key="doc.id"
        class="group relative border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] hover:shadow-md dark:hover:shadow-slate-900/50 hover:border-slate-300 dark:hover:border-slate-700 transition-all duration-300 overflow-hidden flex flex-col justify-between"
      >
        <div
          class="absolute bottom-0 left-0 right-0 h-1 transition-colors duration-300"
          :class="[
            doc.status === 'completed'
              ? 'bg-emerald-500 dark:bg-emerald-600'
              : doc.status === 'failed'
              ? 'bg-rose-500 dark:bg-rose-600'
              : 'bg-indigo-500 dark:bg-indigo-600 animate-pulse',
          ]"
        />

        <CardContent class="p-5 space-y-4">
          <div class="flex items-start gap-3">
            <div class="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-500/10 dark:bg-indigo-500/15 border border-indigo-500/20 text-indigo-600 dark:text-indigo-400 shrink-0">
              <component :is="getIconType(doc.type)" class="h-5 w-5" />
            </div>
            <div class="flex-1 min-w-0">
              <h3 class="text-xs font-bold text-slate-800 dark:text-slate-200 truncate" :title="doc.name">
                {{ doc.name }}
              </h3>
              <span class="text-[9px] font-extrabold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                {{ doc.type }}
              </span>
            </div>
            <StatusBadge :status="doc.status" completed-label="processed" size="sm" />
          </div>

          <div class="h-px bg-slate-100 dark:bg-slate-800/80" />

          <div class="space-y-1.5 text-[10px]">
            <div class="flex justify-between items-center">
              <span class="font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Uploaded</span>
              <span class="font-bold text-slate-700 dark:text-slate-300">{{ doc.uploadedAt }}</span>
            </div>
            <div class="flex justify-between items-center">
              <span class="font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Chunks</span>
              <span class="font-bold text-slate-700 dark:text-slate-300 tabular-nums">{{ doc.chunks }}</span>
            </div>
          </div>

          <div v-if="doc.status === 'processing'" class="space-y-1 animate-fade-in">
            <Progress :model-value="doc.progress" class="h-1 bg-slate-100 dark:bg-slate-800" />
            <div class="flex justify-between text-[9px] font-semibold text-indigo-500">
              <span>Ingesting data...</span>
              <span>{{ doc.progress }}%</span>
            </div>
          </div>

          <div class="flex gap-2 pt-1">
            <Button
              v-if="doc.status === 'completed'"
              variant="outline"
              size="sm"
              class="flex-1 text-xs font-semibold border-indigo-100 dark:border-indigo-950 bg-indigo-500/10 hover:bg-indigo-500/15 dark:bg-indigo-500/15 dark:hover:bg-indigo-500/20 text-indigo-600 dark:text-indigo-400 h-8"
              @click.stop="emit('chat-document', doc)"
            >
              <MessageSquare class="h-3.5 w-3.5 mr-1" />
              Chat
            </Button>
            <Button
              variant="outline"
              size="sm"
              class="flex-1 text-xs font-semibold border-red-100 dark:border-red-950/40 bg-red-500/5 hover:bg-red-500/10 dark:bg-red-500/10 dark:hover:bg-red-500/15 text-red-600 dark:text-red-400 h-8"
              :disabled="isDeleting"
              @click.stop="emit('delete-document', doc)"
            >
              <Loader2 v-if="isDeleting" class="h-3.5 w-3.5 mr-1 animate-spin" />
              <Trash2 v-else class="h-3.5 w-3.5 mr-1" />
              Delete
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  </div>
</template>
