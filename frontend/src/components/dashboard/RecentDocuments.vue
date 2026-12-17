<script setup lang="ts">
import { FileText } from 'lucide-vue-next'
import SectionCard from '@/components/common/SectionCard.vue'
import StatusBadge from '@/components/common/StatusBadge.vue'
import EmptyState from '@/components/common/EmptyState.vue'

defineProps<{
  documents: Array<{
    id: string
    name: string
    uploadedAt: string
    status: 'completed' | 'processing' | 'failed'
  }>
}>()
</script>

<template>
  <SectionCard title="Recent Documents">
    <template #header-actions>
      <router-link
        to="/secure/embeddings"
        class="text-xs text-indigo-600 dark:text-indigo-400 hover:underline font-medium"
      >
        View all
      </router-link>
    </template>

    <EmptyState
      v-if="documents.length === 0"
      :icon="FileText"
      title="No documents uploaded yet"
    />

    <div v-else class="flex flex-col gap-3">
      <div
        v-for="doc in documents"
        :key="doc.id"
        class="flex items-center gap-3 p-2.5 rounded-lg border border-slate-100 dark:border-slate-800/60 bg-slate-50/50 dark:bg-slate-900/40 hover:border-slate-200 dark:hover:border-slate-800 transition-colors"
      >
        <div class="w-8 h-8 rounded-lg bg-indigo-500/10 dark:bg-indigo-500/15 flex items-center justify-center text-indigo-600 dark:text-indigo-400 shrink-0">
          <FileText class="w-4 h-4" />
        </div>
        <div class="flex-1 min-w-0">
          <p class="text-xs font-semibold text-slate-800 dark:text-slate-200 truncate" :title="doc.name">
            {{ doc.name }}
          </p>
          <p class="text-[10px] text-slate-500 dark:text-slate-400 mt-0.5">
            {{ doc.uploadedAt }}
          </p>
        </div>
        <StatusBadge :status="doc.status" size="sm" />
      </div>
    </div>
  </SectionCard>
</template>
