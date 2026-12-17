<script setup lang="ts">
import { Upload, MessageCircle, Database, ChevronRight } from 'lucide-vue-next'
import SectionCard from '@/components/common/SectionCard.vue'

const actions = [
  {
    to: '/secure/ingest',
    title: 'Upload Document',
    desc: 'Add PDFs, URLs or GitHub repos',
    icon: Upload,
    bg: 'rgba(99,102,241,0.15)',
    color: '#a5b4fc',
  },
  {
    to: '/secure/chat?new=1',
    title: 'Start a Chat',
    desc: 'Ask questions about your docs',
    icon: MessageCircle,
    bg: 'rgba(34,197,94,0.12)',
    color: '#4ade80',
  },
  {
    to: '/secure/embeddings',
    title: 'View Embeddings',
    desc: 'Manage processed documents',
    icon: Database,
    bg: 'rgba(168,85,247,0.12)',
    color: '#c084fc',
  },
]
</script>

<template>
  <SectionCard title="Quick Actions">
    <div class="flex flex-col gap-3">
      <router-link
        v-for="act in actions"
        :key="act.title"
        :to="act.to"
        class="flex items-center gap-3 p-3 rounded-lg border border-slate-100 dark:border-slate-800/60 bg-slate-50/50 dark:bg-slate-900/40 hover:border-slate-200 dark:hover:border-slate-800 transition-all duration-300 hover:translate-x-1 select-none group"
      >
        <div
          class="w-10 h-10 rounded-lg flex items-center justify-center shrink-0"
          :style="{ background: act.bg }"
        >
          <component :is="act.icon" class="w-5 h-5" :style="{ color: act.color }" />
        </div>
        <div class="flex-1 min-w-0">
          <p class="text-xs font-semibold text-slate-800 dark:text-slate-200">
            {{ act.title }}
          </p>
          <p class="text-[10px] text-slate-500 dark:text-slate-400 mt-0.5">
            {{ act.desc }}
          </p>
        </div>
        <ChevronRight class="w-4 h-4 text-slate-400 group-hover:text-slate-600 dark:group-hover:text-slate-200 transition-transform group-hover:translate-x-0.5 shrink-0" />
      </router-link>
    </div>
  </SectionCard>
</template>
