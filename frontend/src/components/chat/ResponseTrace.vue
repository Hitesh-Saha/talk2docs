<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { Activity, ChevronRight, Cpu, Loader2 } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    live?: boolean
    statusMessage?: string
    latencyMs?: number | null
    promptTokens?: number | null
    completionTokens?: number | null
    totalTokens?: number | null
    model?: string | null
  }>(),
  {
    live: false,
    statusMessage: '',
  }
)

const elapsedMs = ref(0)
let startedAt = 0
let timerId: number | null = null

const stopTimer = () => {
  if (timerId !== null) {
    window.clearInterval(timerId)
    timerId = null
  }
}

watch(
  () => props.live,
  (isLive) => {
    stopTimer()
    if (isLive) {
      startedAt = performance.now()
      elapsedMs.value = 0
      timerId = window.setInterval(() => {
        elapsedMs.value = Math.round(performance.now() - startedAt)
      }, 100)
    }
  },
  { immediate: true }
)

onBeforeUnmount(stopTimer)

const formatDuration = (ms: number | null | undefined): string => {
  if (typeof ms !== 'number' || Number.isNaN(ms)) return ''
  if (ms >= 1000) return `${(ms / 1000).toFixed(1)}s`
  return `${Math.round(ms)}ms`
}

const resolvedTotalTokens = computed(() => {
  if (typeof props.totalTokens === 'number') return props.totalTokens
  if (typeof props.promptTokens === 'number' || typeof props.completionTokens === 'number') {
    return (props.promptTokens || 0) + (props.completionTokens || 0)
  }
  return null
})

const hasCompletedMetrics = computed(
  () => typeof props.latencyMs === 'number' || resolvedTotalTokens.value !== null
)

const summaryText = computed(() => {
  const parts: string[] = []
  if (typeof props.latencyMs === 'number') {
    parts.push(formatDuration(props.latencyMs))
  }
  if (resolvedTotalTokens.value !== null) {
    parts.push(`${resolvedTotalTokens.value.toLocaleString()} tok`)
  }
  return parts.join(' · ')
})
</script>

<template>
  <!-- Single Live Status Indicator -->
  <div v-if="live" class="flex items-center gap-2.5 py-0.5 text-xs text-slate-600 dark:text-slate-300">
    <Loader2 class="w-3.5 h-3.5 text-indigo-500 animate-spin shrink-0" />
    <span class="font-medium">{{ statusMessage || 'Thinking…' }}</span>
    <span class="font-mono text-[11px] text-slate-400 dark:text-slate-500 tabular-nums">
      {{ formatDuration(elapsedMs) }}
    </span>
  </div>

  <!-- Completed Assistant Message Compact Metrics -->
  <details v-else-if="hasCompletedMetrics" class="trace-disclosure">
    <summary
      class="inline-flex items-center gap-1.5 rounded-md px-2 py-1 text-[11px] font-medium text-slate-400 hover:text-slate-700 dark:text-slate-500 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/70 transition-colors cursor-pointer select-none list-none"
    >
      <ChevronRight class="trace-chevron w-3 h-3 shrink-0" />
      <Activity class="w-3 h-3 text-indigo-500 shrink-0" />
      <span class="tabular-nums">{{ summaryText }}</span>
    </summary>

    <div class="mt-1.5 inline-flex flex-wrap items-center gap-2.5 rounded-lg border border-slate-200/80 dark:border-slate-800/80 bg-slate-50/70 dark:bg-slate-900/45 px-2.5 py-1.5 text-[10px] text-slate-500 dark:text-slate-400">
      <span
        v-if="model"
        class="inline-flex items-center gap-1 font-mono text-slate-700 dark:text-slate-300"
      >
        <Cpu class="w-2.5 h-2.5 text-indigo-500" />
        {{ model }}
      </span>
      <span v-if="typeof latencyMs === 'number'" class="tabular-nums">
        Latency: <strong>{{ formatDuration(latencyMs) }}</strong>
      </span>
      <span v-if="typeof promptTokens === 'number'" class="tabular-nums">
        Prompt: <strong>{{ promptTokens.toLocaleString() }}</strong>
      </span>
      <span v-if="typeof completionTokens === 'number'" class="tabular-nums">
        Completion: <strong>{{ completionTokens.toLocaleString() }}</strong>
      </span>
    </div>
  </details>
</template>

<style scoped>
.trace-disclosure > summary::-webkit-details-marker {
  display: none;
}

.trace-disclosure[open] > summary .trace-chevron {
  transform: rotate(90deg);
}

@media (prefers-reduced-motion: no-preference) {
  .trace-disclosure > summary .trace-chevron {
    transition: transform 0.2s ease;
  }
}
</style>
