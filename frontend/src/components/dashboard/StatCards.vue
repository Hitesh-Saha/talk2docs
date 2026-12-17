<script setup lang="ts">
import { computed } from 'vue'
import { FileText, CheckCircle, MessageCircle } from 'lucide-vue-next'
import { Card, CardContent } from '@/components/ui/card'

const props = defineProps<{
  totalDocuments: number
  processedDocuments: number
  totalQueries: number
}>()

const statsCards = computed(() => [
  {
    label: 'Total Documents',
    value: props.totalDocuments,
    icon: FileText,
    bg: 'rgba(99,102,241,0.15)',
    color: '#a5b4fc',
    glow: '0 0 14px rgba(99,102,241,0.25)',
    trend: '+' + props.totalDocuments,
  },
  {
    label: 'Processed',
    value: props.processedDocuments,
    icon: CheckCircle,
    bg: 'rgba(34,197,94,0.12)',
    color: '#4ade80',
    glow: '0 0 14px rgba(34,197,94,0.2)',
    trend: `${props.totalDocuments ? Math.round(props.processedDocuments / props.totalDocuments * 100) : 0}%`,
  },
  {
    label: 'Active Chats',
    value: props.totalQueries,
    icon: MessageCircle,
    bg: 'rgba(168,85,247,0.12)',
    color: '#c084fc',
    glow: '0 0 14px rgba(168,85,247,0.2)',
    trend: '+' + props.totalQueries,
  },
])
</script>

<template>
  <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
    <Card
      v-for="stat in statsCards"
      :key="stat.label"
      class="border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] hover:border-slate-300 dark:hover:border-slate-700 shadow-sm hover:shadow-md transition-all duration-300"
    >
      <CardContent class="flex items-center gap-4 p-5">
        <div
          class="w-11 h-11 rounded-xl flex items-center justify-center shrink-0"
          :style="{ background: stat.bg, boxShadow: stat.glow }"
        >
          <component :is="stat.icon" class="w-5 h-5" :style="{ color: stat.color }" />
        </div>
        <div class="flex-1 min-w-0">
          <p class="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
            {{ stat.label }}
          </p>
          <p class="text-2xl font-bold tracking-tight text-slate-800 dark:text-slate-100 mt-1">
            {{ stat.value }}
          </p>
        </div>
        <div class="text-xs font-semibold px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800" :style="{ color: stat.color }">
          {{ stat.trend }}
        </div>
      </CardContent>
    </Card>
  </div>
</template>
