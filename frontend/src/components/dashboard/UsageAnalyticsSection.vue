<script setup lang="ts">
import { computed, ref } from 'vue'
import { Activity, Clock, Cpu, Gauge, MessageSquare } from 'lucide-vue-next'
import SectionCard from '@/components/common/SectionCard.vue'
import type { UsageAnalytics } from '@/types'

const props = defineProps<{
  analytics?: UsageAnalytics
  isLoading?: boolean
}>()

type ChartMetric = 'tokens' | 'latency'
type RangeDays = 7 | 14 | 30

const selectedMetric = ref<ChartMetric>('tokens')
const selectedRange = ref<RangeDays>(14)
const hoveredIndex = ref<number | null>(null)

const rangeOptions: Array<{ label: string; value: RangeDays }> = [
  { label: '7D', value: 7 },
  { label: '14D', value: 14 },
  { label: '30D', value: 30 },
]

const formatNumber = (val: number): string => {
  if (val >= 1_000_000) return `${(val / 1_000_000).toFixed(2)}M`
  if (val >= 10_000) return `${(val / 1_000).toFixed(1)}k`
  return val.toLocaleString()
}

const formatLatency = (ms: number | null | undefined): string => {
  if (typeof ms !== 'number' || Number.isNaN(ms)) return '—'
  if (ms >= 1000) return `${(ms / 1000).toFixed(2)}s`
  return `${Math.round(ms)}ms`
}

const dayKey = (date: Date): string => {
  const y = date.getUTCFullYear()
  const m = String(date.getUTCMonth() + 1).padStart(2, '0')
  const d = String(date.getUTCDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

const shortDateFormatter = new Intl.DateTimeFormat(undefined, {
  month: 'short',
  day: 'numeric',
  timeZone: 'UTC',
})

const fullDateFormatter = new Intl.DateTimeFormat(undefined, {
  weekday: 'short',
  month: 'short',
  day: 'numeric',
  timeZone: 'UTC',
})

const summary = computed(() => props.analytics?.summary ?? {
  total_responses: 0,
  total_prompt_tokens: 0,
  total_completion_tokens: 0,
  total_tokens: 0,
  avg_latency_ms: null,
  p95_latency_ms: null,
})

const buckets = computed(() => {
  const dailyMap = new Map(
    (props.analytics?.daily || []).map((point) => [point.date, point])
  )
  const today = new Date()
  const baseUtc = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate()))

  const rows: Array<{
    date: string
    shortLabel: string
    fullLabel: string
    prompt_tokens: number
    completion_tokens: number
    total_tokens: number
    avg_latency_ms: number | null
    responses: number
  }> = []

  for (let i = selectedRange.value - 1; i >= 0; i--) {
    const dt = new Date(baseUtc)
    dt.setUTCDate(baseUtc.getUTCDate() - i)
    const key = dayKey(dt)
    const hit = dailyMap.get(key)
    rows.push({
      date: key,
      shortLabel: shortDateFormatter.format(dt),
      fullLabel: fullDateFormatter.format(dt),
      prompt_tokens: hit?.prompt_tokens ?? 0,
      completion_tokens: hit?.completion_tokens ?? 0,
      total_tokens: hit?.total_tokens ?? 0,
      avg_latency_ms: hit?.avg_latency_ms ?? null,
      responses: hit?.responses ?? 0,
    })
  }
  return rows
})

const svgWidth = 640
const svgHeight = 210
const pad = { top: 16, right: 16, bottom: 28, left: 46 }
const plotWidth = svgWidth - pad.left - pad.right
const plotHeight = svgHeight - pad.top - pad.bottom

const maxScaleValue = computed(() => {
  if (selectedMetric.value === 'tokens') {
    const peak = buckets.value.reduce((m, b) => Math.max(m, b.total_tokens), 0)
    return Math.max(100, Math.ceil(peak / 100) * 100)
  }
  const peakLatency = buckets.value.reduce((m, b) => Math.max(m, b.avg_latency_ms ?? 0), 0)
  return Math.max(500, Math.ceil(peakLatency / 500) * 500)
})

const yTicks = computed(() => {
  const max = maxScaleValue.value
  const steps = 4
  return Array.from({ length: steps + 1 }, (_, i) => {
    const value = Math.round((max / steps) * i)
    const y = pad.top + plotHeight - (value / max) * plotHeight
    const label =
      selectedMetric.value === 'tokens'
        ? formatNumber(value)
        : value >= 1000
        ? `${(value / 1000).toFixed(1)}s`
        : `${value}ms`
    return { value, label, y }
  })
})

const labelStride = computed(() => {
  if (selectedRange.value === 7) return 1
  if (selectedRange.value === 14) return 2
  return 5
})

const barColumns = computed(() => {
  const count = buckets.value.length
  const slotWidth = plotWidth / count
  const barWidth = Math.max(5, Math.min(22, slotWidth * 0.56))

  return buckets.value.map((bucket, idx) => {
    const slotX = pad.left + idx * slotWidth
    const centerX = slotX + slotWidth / 2
    const x = centerX - barWidth / 2

    const totalH = (bucket.total_tokens / maxScaleValue.value) * plotHeight
    const promptH = (bucket.prompt_tokens / maxScaleValue.value) * plotHeight
    const completionH = Math.max(0, totalH - promptH)
    const latencyH =
      bucket.avg_latency_ms !== null
        ? (bucket.avg_latency_ms / maxScaleValue.value) * plotHeight
        : 0

    return {
      ...bucket,
      idx,
      slotX,
      slotWidth,
      centerX,
      x,
      barWidth,
      promptY: pad.top + plotHeight - promptH,
      promptH,
      completionY: pad.top + plotHeight - totalH,
      completionH,
      latencyY: pad.top + plotHeight - latencyH,
      latencyH,
      showLabel: idx % labelStride.value === 0 || idx === count - 1,
    }
  })
})

const activeBucket = computed(() =>
  hoveredIndex.value !== null ? barColumns.value[hoveredIndex.value] ?? null : null
)

const sessions = computed(() => props.analytics?.sessions ?? [])
</script>

<template>
  <SectionCard
    title="Token Usage & Latency Analytics"
    subtitle="Prompt & completion tokens and response times recorded across sessions"
    :icon="Activity"
    tone="indigo"
  >
    <template #header-actions>
      <!-- Metric Toggle -->
      <div
        class="inline-flex items-center rounded-lg p-0.5 bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800"
        role="group"
        aria-label="Chart metric"
      >
        <button
          type="button"
          :aria-pressed="selectedMetric === 'tokens'"
          @click="selectedMetric = 'tokens'"
          class="px-2.5 py-1 text-xs font-semibold rounded-md transition-colors cursor-pointer"
          :class="
            selectedMetric === 'tokens'
              ? 'bg-white dark:bg-[#1e2638] text-indigo-600 dark:text-indigo-300 shadow-sm'
              : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
          "
        >
          Tokens
        </button>
        <button
          type="button"
          :aria-pressed="selectedMetric === 'latency'"
          @click="selectedMetric = 'latency'"
          class="px-2.5 py-1 text-xs font-semibold rounded-md transition-colors cursor-pointer"
          :class="
            selectedMetric === 'latency'
              ? 'bg-white dark:bg-[#1e2638] text-indigo-600 dark:text-indigo-300 shadow-sm'
              : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
          "
        >
          Latency
        </button>
      </div>

      <!-- Time Range -->
      <div
        class="inline-flex items-center rounded-lg p-0.5 bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800"
        role="group"
        aria-label="Usage time range"
      >
        <button
          v-for="opt in rangeOptions"
          :key="opt.value"
          type="button"
          :aria-pressed="selectedRange === opt.value"
          @click="selectedRange = opt.value"
          class="px-2.5 py-1 text-xs font-semibold rounded-md transition-colors cursor-pointer"
          :class="
            selectedRange === opt.value
              ? 'bg-white dark:bg-[#1e2638] text-indigo-600 dark:text-indigo-300 shadow-sm'
              : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
          "
        >
          {{ opt.label }}
        </button>
      </div>
    </template>

    <!-- Summary Strip -->
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-5">
      <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900/40 p-3.5">
        <div class="flex items-center justify-between text-[11px] font-semibold text-slate-500 dark:text-slate-400">
          <span>Total Tokens</span>
          <Cpu class="w-3.5 h-3.5 text-indigo-500" />
        </div>
        <p class="mt-1 text-xl font-bold text-slate-900 dark:text-white tabular-nums">
          {{ formatNumber(summary.total_tokens) }}
        </p>
        <p class="mt-1 text-[11px] text-slate-500 dark:text-slate-400 tabular-nums">
          {{ formatNumber(summary.total_prompt_tokens) }} prompt · {{ formatNumber(summary.total_completion_tokens) }} completion
        </p>
      </div>

      <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900/40 p-3.5">
        <div class="flex items-center justify-between text-[11px] font-semibold text-slate-500 dark:text-slate-400">
          <span>Avg Response Latency</span>
          <Clock class="w-3.5 h-3.5 text-emerald-500" />
        </div>
        <p class="mt-1 text-xl font-bold text-slate-900 dark:text-white tabular-nums">
          {{ formatLatency(summary.avg_latency_ms) }}
        </p>
        <p class="mt-1 text-[11px] text-slate-500 dark:text-slate-400 tabular-nums">
          P95 latency: {{ formatLatency(summary.p95_latency_ms) }}
        </p>
      </div>

      <div class="rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900/40 p-3.5">
        <div class="flex items-center justify-between text-[11px] font-semibold text-slate-500 dark:text-slate-400">
          <span>Assistant Turns</span>
          <Gauge class="w-3.5 h-3.5 text-purple-500" />
        </div>
        <p class="mt-1 text-xl font-bold text-slate-900 dark:text-white tabular-nums">
          {{ summary.total_responses.toLocaleString() }}
        </p>
        <p class="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
          Across {{ sessions.length }} active {{ sessions.length === 1 ? 'session' : 'sessions' }}
        </p>
      </div>
    </div>

    <!-- Legend -->
    <div class="flex flex-wrap items-center gap-4 text-xs text-slate-600 dark:text-slate-300 mb-3">
      <template v-if="selectedMetric === 'tokens'">
        <span class="inline-flex items-center gap-1.5">
          <span class="w-2.5 h-2.5 rounded-sm bg-indigo-500" aria-hidden="true" />
          Prompt tokens
        </span>
        <span class="inline-flex items-center gap-1.5">
          <span class="w-2.5 h-2.5 rounded-sm bg-purple-500" aria-hidden="true" />
          Completion tokens
        </span>
      </template>
      <template v-else>
        <span class="inline-flex items-center gap-1.5">
          <span class="w-2.5 h-2.5 rounded-sm bg-emerald-500" aria-hidden="true" />
          Daily average response latency
        </span>
      </template>
    </div>

    <!-- SVG Chart -->
    <figure class="relative">
      <svg
        :viewBox="`0 0 ${svgWidth} ${svgHeight}`"
        class="w-full h-52 overflow-visible"
        role="img"
        :aria-label="`${selectedMetric === 'tokens' ? 'Daily prompt and completion tokens' : 'Daily average response latency'} over the last ${selectedRange} days`"
      >
        <g v-for="tick in yTicks" :key="tick.value">
          <line
            :x1="pad.left"
            :x2="svgWidth - pad.right"
            :y1="tick.y"
            :y2="tick.y"
            class="stroke-slate-200 dark:stroke-slate-800"
            :stroke-dasharray="tick.value === 0 ? undefined : '3 3'"
            stroke-width="1"
          />
          <text
            :x="pad.left - 8"
            :y="tick.y + 4"
            text-anchor="end"
            class="fill-slate-500 dark:fill-slate-400 text-[10px] font-medium tabular-nums"
          >
            {{ tick.label }}
          </text>
        </g>

        <g
          v-for="col in barColumns"
          :key="col.date"
          tabindex="0"
          role="button"
          :aria-label="`${col.fullLabel}: ${col.total_tokens} tokens, average latency ${formatLatency(col.avg_latency_ms)}`"
          @mouseenter="hoveredIndex = col.idx"
          @mouseleave="hoveredIndex = null"
          @focus="hoveredIndex = col.idx"
          @blur="hoveredIndex = null"
          class="outline-none cursor-pointer"
        >
          <rect
            :x="col.slotX + 1"
            :y="pad.top"
            :width="Math.max(0, col.slotWidth - 2)"
            :height="plotHeight"
            rx="6"
            :class="
              hoveredIndex === col.idx
                ? 'fill-slate-100/80 dark:fill-slate-800/60'
                : 'fill-transparent'
            "
          />

          <template v-if="selectedMetric === 'tokens'">
            <rect
              v-if="col.total_tokens === 0"
              :x="col.x"
              :y="pad.top + plotHeight - 2"
              :width="col.barWidth"
              height="2"
              rx="2"
              class="fill-slate-200 dark:fill-slate-800"
            />
            <template v-else>
              <rect
                :x="col.x"
                :y="col.promptY"
                :width="col.barWidth"
                :height="col.promptH"
                rx="3"
                class="fill-indigo-500 dark:fill-indigo-400 transition-all duration-300"
              />
              <rect
                v-if="col.completionH > 0"
                :x="col.x"
                :y="col.completionY"
                :width="col.barWidth"
                :height="col.completionH"
                rx="3"
                class="fill-purple-500 dark:fill-purple-400 transition-all duration-300"
              />
            </template>
          </template>

          <template v-else>
            <rect
              :x="col.x"
              :y="col.latencyH > 0 ? col.latencyY : pad.top + plotHeight - 2"
              :width="col.barWidth"
              :height="col.latencyH > 0 ? col.latencyH : 2"
              rx="3"
              :class="
                col.latencyH > 0
                  ? 'fill-emerald-500 dark:fill-emerald-400 transition-all duration-300'
                  : 'fill-slate-200 dark:fill-slate-800'
              "
            />
          </template>

          <text
            v-if="col.showLabel"
            :x="col.centerX"
            :y="svgHeight - 8"
            text-anchor="middle"
            class="fill-slate-500 dark:fill-slate-400 text-[10px] font-medium"
          >
            {{ col.shortLabel }}
          </text>
        </g>
      </svg>

      <!-- Tooltip -->
      <div
        v-if="activeBucket"
        class="pointer-events-none absolute top-1 right-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white/95 dark:bg-slate-900/95 px-3 py-2 shadow-md backdrop-blur-sm text-xs"
      >
        <p class="font-semibold text-slate-800 dark:text-slate-100 mb-1">
          {{ activeBucket.fullLabel }}
        </p>
        <div class="space-y-0.5 tabular-nums text-[11px] text-slate-600 dark:text-slate-300">
          <p>Prompt: <span class="font-semibold">{{ formatNumber(activeBucket.prompt_tokens) }}</span></p>
          <p>Completion: <span class="font-semibold">{{ formatNumber(activeBucket.completion_tokens) }}</span></p>
          <p>Avg latency: <span class="font-semibold">{{ formatLatency(activeBucket.avg_latency_ms) }}</span></p>
        </div>
      </div>
    </figure>

    <!-- Per-Session Usage Breakdown -->
    <div class="mt-5 pt-4 border-t border-slate-200/80 dark:border-slate-800">
      <div class="flex items-center justify-between mb-3">
        <h3 class="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
          <MessageSquare class="w-3.5 h-3.5 text-indigo-500" />
          Session Usage Breakdown
        </h3>
        <span class="text-[11px] text-slate-400 dark:text-slate-500">
          Recent {{ sessions.length }} sessions
        </span>
      </div>

      <div v-if="isLoading" class="py-6 text-center text-xs text-slate-400">
        Loading usage metrics…
      </div>

      <div v-else-if="sessions.length === 0" class="py-6 text-center text-xs text-slate-400 dark:text-slate-500">
        No recorded responses yet. Start a chat to see prompt/completion tokens and response latency per session.
      </div>

      <div v-else class="overflow-x-auto rounded-xl border border-slate-200/80 dark:border-slate-800">
        <table class="w-full text-left border-collapse text-xs">
          <thead class="bg-slate-50 dark:bg-slate-900/60 text-[10px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            <tr>
              <th class="py-2.5 px-3">Session</th>
              <th class="py-2.5 px-3">Model</th>
              <th class="py-2.5 px-3 text-right">Replies</th>
              <th class="py-2.5 px-3 text-right">Prompt</th>
              <th class="py-2.5 px-3 text-right">Completion</th>
              <th class="py-2.5 px-3 text-right">Total</th>
              <th class="py-2.5 px-3 text-right">Avg Latency</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-200/70 dark:divide-slate-800/80">
            <tr
              v-for="row in sessions"
              :key="row.session_id"
              class="hover:bg-slate-50/70 dark:hover:bg-slate-900/40 transition-colors"
            >
              <td class="py-2.5 px-3 font-medium text-slate-800 dark:text-slate-100 max-w-[200px] truncate">
                {{ row.title }}
              </td>
              <td class="py-2.5 px-3 text-slate-500 dark:text-slate-400 font-mono text-[11px] max-w-[140px] truncate">
                {{ row.model || '—' }}
              </td>
              <td class="py-2.5 px-3 text-right tabular-nums text-slate-600 dark:text-slate-300">
                {{ row.responses }}
              </td>
              <td class="py-2.5 px-3 text-right tabular-nums text-slate-600 dark:text-slate-300">
                {{ formatNumber(row.prompt_tokens) }}
              </td>
              <td class="py-2.5 px-3 text-right tabular-nums text-slate-600 dark:text-slate-300">
                {{ formatNumber(row.completion_tokens) }}
              </td>
              <td class="py-2.5 px-3 text-right tabular-nums font-semibold text-indigo-600 dark:text-indigo-400">
                {{ formatNumber(row.total_tokens) }}
              </td>
              <td class="py-2.5 px-3 text-right tabular-nums text-emerald-600 dark:text-emerald-400 font-medium">
                {{ formatLatency(row.avg_latency_ms) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </SectionCard>
</template>
