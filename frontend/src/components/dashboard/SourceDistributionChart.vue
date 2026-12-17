<script setup lang="ts">
import { computed, ref } from 'vue'
import { PieChart } from 'lucide-vue-next'
import SectionCard from '@/components/common/SectionCard.vue'
import type { Document } from '@/types'

const props = defineProps<{
  documents: Document[]
}>()

const activeSource = ref<Document['source_type'] | null>(null)

const sourceMeta: Array<{
  type: Document['source_type']
  label: string
  strokeClass: string
  dotClass: string
}> = [
  {
    type: 'file',
    label: 'PDF Files',
    strokeClass: 'stroke-indigo-500 dark:stroke-indigo-400',
    dotClass: 'bg-indigo-500 dark:bg-indigo-400',
  },
  {
    type: 'github',
    label: 'GitHub Repos',
    strokeClass: 'stroke-emerald-500 dark:stroke-emerald-400',
    dotClass: 'bg-emerald-500 dark:bg-emerald-400',
  },
  {
    type: 'website',
    label: 'Websites',
    strokeClass: 'stroke-amber-500 dark:stroke-amber-400',
    dotClass: 'bg-amber-500 dark:bg-amber-400',
  },
]

const totalDocs = computed(() => props.documents.length)
const totalChunks = computed(() =>
  props.documents.reduce((sum, d) => sum + (d.chunk_count || 0), 0)
)

const radius = 46
const circumference = 2 * Math.PI * radius

const segments = computed(() => {
  let cumulativeFraction = 0
  return sourceMeta.map((meta) => {
    const matching = props.documents.filter((d) => d.source_type === meta.type)
    const count = matching.length
    const chunks = matching.reduce((sum, d) => sum + (d.chunk_count || 0), 0)
    const fraction = totalDocs.value > 0 ? count / totalDocs.value : 0
    const percentage = Math.round(fraction * 100)
    const dashLength = fraction * circumference
    const dashOffset = -cumulativeFraction * circumference
    cumulativeFraction += fraction

    return {
      ...meta,
      count,
      chunks,
      percentage,
      dashLength,
      dashOffset,
    }
  })
})

const activeSegment = computed(() =>
  activeSource.value
    ? segments.value.find((s) => s.type === activeSource.value) ?? null
    : null
)

const statusBreakdown = computed(() => {
  const total = totalDocs.value
  const completed = props.documents.filter((d) => d.status === 'completed').length
  const processing = props.documents.filter((d) => d.status === 'processing').length
  const failed = props.documents.filter((d) => d.status === 'failed').length

  return [
    {
      label: 'Completed',
      count: completed,
      pct: total ? (completed / total) * 100 : 0,
      barClass: 'bg-emerald-500 dark:bg-emerald-400',
      dotClass: 'bg-emerald-500 dark:bg-emerald-400',
    },
    {
      label: 'Processing',
      count: processing,
      pct: total ? (processing / total) * 100 : 0,
      barClass: 'bg-indigo-500 dark:bg-indigo-400',
      dotClass: 'bg-indigo-500 dark:bg-indigo-400',
    },
    {
      label: 'Failed',
      count: failed,
      pct: total ? (failed / total) * 100 : 0,
      barClass: 'bg-rose-500 dark:bg-rose-400',
      dotClass: 'bg-rose-500 dark:bg-rose-400',
    },
  ]
})
</script>

<template>
  <SectionCard
    title="Source Breakdown"
    :subtitle="`${totalChunks.toLocaleString()} total chunks indexed`"
    :icon="PieChart"
    tone="purple"
    card-class="flex flex-col"
    content-class="flex-1 flex flex-col justify-between gap-4"
  >
    <figure class="flex items-center gap-4">
        <div class="relative w-28 h-28 shrink-0">
          <svg
            viewBox="0 0 120 120"
            class="w-full h-full -rotate-90"
            role="img"
            :aria-label="`Documents by source type: ${segments.map((s) => `${s.label} ${s.count}`).join(', ')}`"
          >
            <!-- Track ring -->
            <circle
              cx="60"
              cy="60"
              :r="radius"
              fill="none"
              stroke-width="14"
              class="stroke-slate-100 dark:stroke-slate-800"
            />

            <!-- Donut arcs -->
            <circle
              v-for="seg in segments"
              v-show="seg.count > 0"
              :key="seg.type"
              cx="60"
              cy="60"
              :r="radius"
              fill="none"
              :stroke-width="activeSource === seg.type ? 17 : 14"
              stroke-linecap="butt"
              :stroke-dasharray="`${seg.dashLength} ${circumference}`"
              :stroke-dashoffset="seg.dashOffset"
              :class="[
                seg.strokeClass,
                'transition-all duration-300 cursor-pointer',
                activeSource && activeSource !== seg.type ? 'opacity-40' : 'opacity-100',
              ]"
              @mouseenter="activeSource = seg.type"
              @mouseleave="activeSource = null"
            />
          </svg>

          <!-- Center readout -->
          <div class="absolute inset-0 flex flex-col items-center justify-center text-center pointer-events-none px-2">
            <span class="text-xl font-bold tracking-tight text-slate-800 dark:text-slate-100 tabular-nums">
              {{ activeSegment ? activeSegment.count : totalDocs }}
            </span>
            <span class="text-[10px] font-medium text-slate-500 dark:text-slate-400 truncate max-w-[76px]">
              {{ activeSegment ? activeSegment.label : 'Documents' }}
            </span>
          </div>
        </div>

        <!-- Interactive Legend -->
        <div class="flex-1 min-w-0 flex flex-col gap-1.5">
          <button
            v-for="seg in segments"
            :key="seg.type"
            type="button"
            @mouseenter="activeSource = seg.type"
            @mouseleave="activeSource = null"
            @focus="activeSource = seg.type"
            @blur="activeSource = null"
            class="flex items-center justify-between gap-2 px-2 py-1.5 rounded-md text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 cursor-pointer"
            :class="
              activeSource === seg.type
                ? 'bg-slate-100 dark:bg-slate-800/80'
                : 'hover:bg-slate-50 dark:hover:bg-slate-800/40'
            "
          >
            <div class="flex items-center gap-2 min-w-0">
              <span class="w-2.5 h-2.5 rounded-full shrink-0" :class="seg.dotClass" aria-hidden="true" />
              <span class="text-xs font-medium text-slate-700 dark:text-slate-200 truncate">
                {{ seg.label }}
              </span>
            </div>
            <div class="flex items-center gap-1.5 shrink-0 tabular-nums">
              <span class="text-xs font-semibold text-slate-800 dark:text-slate-100">
                {{ seg.count }}
              </span>
              <span class="text-[10px] text-slate-500 dark:text-slate-400">
                ({{ seg.percentage }}%)
              </span>
            </div>
          </button>
        </div>

        <figcaption class="sr-only">
          Breakdown of {{ totalDocs }} documents across PDF files, GitHub repositories, and websites.
        </figcaption>
      </figure>

      <!-- Ingestion Status Segmented Bar -->
      <div class="pt-3 border-t border-slate-100 dark:border-slate-800/80 space-y-2">
        <div class="flex items-center justify-between text-[11px]">
          <span class="font-semibold text-slate-600 dark:text-slate-300">Ingestion Status</span>
          <span class="text-slate-500 dark:text-slate-400 tabular-nums">
            {{ totalDocs }} total
          </span>
        </div>

        <div
          class="h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden flex"
          role="img"
          :aria-label="`Status breakdown: ${statusBreakdown.map((s) => `${s.label} ${s.count}`).join(', ')}`"
        >
          <div
            v-for="item in statusBreakdown"
            v-show="item.count > 0"
            :key="item.label"
            :class="item.barClass"
            :style="{ width: `${item.pct}%` }"
            class="h-full transition-all duration-500"
          />
        </div>

        <div class="flex items-center justify-between gap-2 flex-wrap">
          <span
            v-for="item in statusBreakdown"
            :key="item.label"
            class="inline-flex items-center gap-1.5 text-[11px] text-slate-600 dark:text-slate-400 tabular-nums"
          >
            <span class="w-2 h-2 rounded-full" :class="item.dotClass" aria-hidden="true" />
            {{ item.label }}: <strong class="text-slate-800 dark:text-slate-200">{{ item.count }}</strong>
          </span>
        </div>
      </div>
  </SectionCard>
</template>
