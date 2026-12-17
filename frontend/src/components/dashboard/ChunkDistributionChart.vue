<script setup lang="ts">
import { computed } from 'vue'
import { Layers, FileText, Github, Globe } from 'lucide-vue-next'
import SectionCard from '@/components/common/SectionCard.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import type { Document } from '@/types'

const props = defineProps<{
  documents: Document[]
}>()

const topDocuments = computed(() => {
  const sorted = [...props.documents]
    .filter((d) => (d.chunk_count || 0) > 0)
    .sort((a, b) => (b.chunk_count || 0) - (a.chunk_count || 0))
    .slice(0, 5)

  const maxChunks = sorted[0]?.chunk_count || 1
  return sorted.map((doc) => ({
    ...doc,
    pct: Math.max(6, Math.round(((doc.chunk_count || 0) / maxChunks) * 100)),
  }))
})

const totalChunks = computed(() =>
  props.documents.reduce((acc, doc) => acc + (doc.chunk_count || 0), 0)
)

const sourceStyle = (type: Document['source_type']) => {
  if (type === 'github') {
    return {
      icon: Github,
      barClass: 'bg-gradient-to-r from-emerald-500 to-teal-400',
      badgeClass: 'text-emerald-600 dark:text-emerald-400',
    }
  }
  if (type === 'website') {
    return {
      icon: Globe,
      barClass: 'bg-gradient-to-r from-amber-500 to-orange-400',
      badgeClass: 'text-amber-600 dark:text-amber-400',
    }
  }
  return {
    icon: FileText,
    barClass: 'bg-gradient-to-r from-indigo-500 to-purple-500',
    badgeClass: 'text-indigo-600 dark:text-indigo-400',
  }
}
</script>

<template>
  <SectionCard
    title="Chunks by Document"
    :subtitle="`Top indexed sources (${totalChunks.toLocaleString()} chunks)`"
    :icon="Layers"
    tone="emerald"
  >
    <template #header-actions>
      <router-link
        to="/secure/embeddings"
        class="text-xs text-indigo-600 dark:text-indigo-400 hover:underline font-medium shrink-0"
      >
        Explore
      </router-link>
    </template>

    <EmptyState
      v-if="topDocuments.length === 0"
      :icon="Layers"
      title="No indexed chunks yet"
    >
      <template #action>
        <router-link
          to="/secure/ingest"
          class="text-xs text-indigo-600 dark:text-indigo-400 hover:underline"
        >
          Ingest a document to populate stats
        </router-link>
      </template>
    </EmptyState>

    <figure v-else class="space-y-3">
        <div
          v-for="doc in topDocuments"
          :key="doc.id"
          class="space-y-1.5"
        >
          <div class="flex items-center justify-between gap-2 text-xs">
            <div class="flex items-center gap-1.5 min-w-0">
              <component
                :is="sourceStyle(doc.source_type).icon"
                class="w-3.5 h-3.5 shrink-0"
                :class="sourceStyle(doc.source_type).badgeClass"
              />
              <span
                class="font-medium text-slate-700 dark:text-slate-200 truncate"
                :title="doc.source_name"
              >
                {{ doc.source_name }}
              </span>
            </div>
            <span class="text-[11px] font-semibold text-slate-600 dark:text-slate-300 tabular-nums shrink-0">
              {{ doc.chunk_count.toLocaleString() }}
            </span>
          </div>
          <div
            class="h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800/90 overflow-hidden"
            role="progressbar"
            :aria-valuenow="doc.chunk_count"
            :aria-valuemax="topDocuments[0]?.chunk_count || doc.chunk_count"
            :aria-label="`${doc.source_name}: ${doc.chunk_count} chunks`"
          >
            <div
              class="h-full rounded-full transition-all duration-500"
              :class="sourceStyle(doc.source_type).barClass"
              :style="{ width: `${doc.pct}%` }"
            />
          </div>
        </div>

        <figcaption class="sr-only">
          Horizontal bar chart showing the top {{ topDocuments.length }} documents ranked by indexed chunk count.
        </figcaption>
      </figure>
  </SectionCard>
</template>
