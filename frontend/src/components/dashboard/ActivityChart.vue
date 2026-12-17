<script setup lang="ts">
import { computed, ref } from 'vue'
import { BarChart3 } from 'lucide-vue-next'
import SectionCard from '@/components/common/SectionCard.vue'
import type { Document, Session } from '@/types'

const props = defineProps<{
  documents: Document[]
  chats: Session[]
}>()

type RangeOption = 7 | 14 | 30
const selectedRange = ref<RangeOption>(7)
const hoveredIndex = ref<number | null>(null)

const rangeOptions: Array<{ label: string; value: RangeOption }> = [
  { label: '7D', value: 7 },
  { label: '14D', value: 14 },
  { label: '30D', value: 30 },
]

const dayKey = (date: Date): string => {
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

const shortDateFormatter = new Intl.DateTimeFormat(undefined, {
  month: 'short',
  day: 'numeric',
})

const fullDateFormatter = new Intl.DateTimeFormat(undefined, {
  weekday: 'short',
  month: 'short',
  day: 'numeric',
})

const buckets = computed(() => {
  const days = selectedRange.value
  const today = new Date()
  today.setHours(0, 0, 0, 0)

  const docCounts = new Map<string, number>()
  for (const doc of props.documents) {
    const dt = new Date(doc.created_at)
    if (!Number.isNaN(dt.getTime())) {
      const key = dayKey(dt)
      docCounts.set(key, (docCounts.get(key) || 0) + 1)
    }
  }

  const chatCounts = new Map<string, number>()
  for (const chat of props.chats) {
    const dt = new Date(chat.created_at)
    if (!Number.isNaN(dt.getTime())) {
      const key = dayKey(dt)
      chatCounts.set(key, (chatCounts.get(key) || 0) + 1)
    }
  }

  const result: Array<{
    key: string
    shortLabel: string
    fullLabel: string
    docs: number
    chats: number
  }> = []

  for (let i = days - 1; i >= 0; i--) {
    const dt = new Date(today)
    dt.setDate(today.getDate() - i)
    const key = dayKey(dt)
    result.push({
      key,
      shortLabel: shortDateFormatter.format(dt),
      fullLabel: fullDateFormatter.format(dt),
      docs: docCounts.get(key) || 0,
      chats: chatCounts.get(key) || 0,
    })
  }

  return result
})

const totalDocsInRange = computed(() =>
  buckets.value.reduce((acc, b) => acc + b.docs, 0)
)
const totalChatsInRange = computed(() =>
  buckets.value.reduce((acc, b) => acc + b.chats, 0)
)

const svgWidth = 640
const svgHeight = 220
const pad = { top: 16, right: 16, bottom: 30, left: 34 }
const plotWidth = svgWidth - pad.left - pad.right
const plotHeight = svgHeight - pad.top - pad.bottom

const maxValue = computed(() => {
  const peak = buckets.value.reduce(
    (m, b) => Math.max(m, b.docs, b.chats),
    0
  )
  return Math.max(4, Math.ceil(peak / 2) * 2)
})

const yTicks = computed(() => {
  const max = maxValue.value
  const steps = 4
  return Array.from({ length: steps + 1 }, (_, i) => {
    const value = Math.round((max / steps) * i)
    const y = pad.top + plotHeight - (value / max) * plotHeight
    return { value, y }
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
  const pairWidth = Math.min(26, slotWidth * 0.68)
  const gap = Math.max(2, pairWidth * 0.14)
  const barWidth = Math.max(3, (pairWidth - gap) / 2)

  return buckets.value.map((bucket, idx) => {
    const slotX = pad.left + idx * slotWidth
    const centerX = slotX + slotWidth / 2
    const docHeight = (bucket.docs / maxValue.value) * plotHeight
    const chatHeight = (bucket.chats / maxValue.value) * plotHeight

    return {
      ...bucket,
      idx,
      slotX,
      slotWidth,
      centerX,
      docX: centerX - gap / 2 - barWidth,
      docY: pad.top + plotHeight - docHeight,
      docHeight,
      chatX: centerX + gap / 2,
      chatY: pad.top + plotHeight - chatHeight,
      chatHeight,
      barWidth,
      showLabel:
        idx % labelStride.value === 0 || idx === count - 1,
    }
  })
})

const activeBucket = computed(() =>
  hoveredIndex.value !== null ? barColumns.value[hoveredIndex.value] ?? null : null
)
</script>

<template>
  <SectionCard
    title="Workspace Activity"
    subtitle="Documents ingested & chat sessions created"
    :icon="BarChart3"
    tone="indigo"
  >
    <template #header-actions>
      <div class="flex items-center gap-3 text-xs text-slate-600 dark:text-slate-300">
        <span class="inline-flex items-center gap-1.5">
          <span class="w-2.5 h-2.5 rounded-sm bg-indigo-500" aria-hidden="true" />
          Docs ({{ totalDocsInRange }})
        </span>
        <span class="inline-flex items-center gap-1.5">
          <span class="w-2.5 h-2.5 rounded-sm bg-purple-500" aria-hidden="true" />
          Chats ({{ totalChatsInRange }})
        </span>
      </div>

      <div
        class="inline-flex items-center rounded-lg p-0.5 bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800"
        role="group"
        aria-label="Activity time range"
      >
        <button
          v-for="opt in rangeOptions"
          :key="opt.value"
          type="button"
          :aria-pressed="selectedRange === opt.value"
          @click="selectedRange = opt.value"
          class="min-h-[26px] min-w-[34px] px-2.5 py-1 text-xs font-semibold rounded-md transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 cursor-pointer"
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

    <figure class="relative">
        <svg
          :viewBox="`0 0 ${svgWidth} ${svgHeight}`"
          class="w-full h-56 overflow-visible"
          role="img"
          :aria-label="`Workspace activity chart over the last ${selectedRange} days: ${totalDocsInRange} documents and ${totalChatsInRange} chat sessions.`"
        >
          <!-- Horizontal gridlines & Y-axis labels -->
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
              {{ tick.value }}
            </text>
          </g>

          <!-- Day columns -->
          <g
            v-for="col in barColumns"
            :key="col.key"
            tabindex="0"
            role="button"
            :aria-label="`${col.fullLabel}: ${col.docs} documents, ${col.chats} chat sessions`"
            @mouseenter="hoveredIndex = col.idx"
            @mouseleave="hoveredIndex = null"
            @focus="hoveredIndex = col.idx"
            @blur="hoveredIndex = null"
            class="outline-none cursor-pointer"
          >
            <!-- Hover highlight band -->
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

            <!-- Documents bar -->
            <rect
              :x="col.docX"
              :y="col.docHeight > 0 ? col.docY : pad.top + plotHeight - 2"
              :width="col.barWidth"
              :height="col.docHeight > 0 ? col.docHeight : 2"
              rx="3"
              :class="
                col.docs > 0
                  ? 'fill-indigo-500 dark:fill-indigo-400 transition-all duration-300'
                  : 'fill-slate-200 dark:fill-slate-800'
              "
            />

            <!-- Chats bar -->
            <rect
              :x="col.chatX"
              :y="col.chatHeight > 0 ? col.chatY : pad.top + plotHeight - 2"
              :width="col.barWidth"
              :height="col.chatHeight > 0 ? col.chatHeight : 2"
              rx="3"
              :class="
                col.chats > 0
                  ? 'fill-purple-500 dark:fill-purple-400 transition-all duration-300'
                  : 'fill-slate-200 dark:fill-slate-800'
              "
            />

            <!-- X-axis date label -->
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

        <!-- Interactive Tooltip -->
        <div
          v-if="activeBucket"
          class="pointer-events-none absolute top-1 right-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white/95 dark:bg-slate-900/95 px-3 py-2 shadow-md backdrop-blur-sm text-xs"
        >
          <p class="font-semibold text-slate-800 dark:text-slate-100 mb-1">
            {{ activeBucket.fullLabel }}
          </p>
          <div class="flex items-center gap-3 tabular-nums">
            <span class="inline-flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
              <span class="w-2 h-2 rounded-full bg-indigo-500" />
              {{ activeBucket.docs }} {{ activeBucket.docs === 1 ? 'doc' : 'docs' }}
            </span>
            <span class="inline-flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
              <span class="w-2 h-2 rounded-full bg-purple-500" />
              {{ activeBucket.chats }} {{ activeBucket.chats === 1 ? 'chat' : 'chats' }}
            </span>
          </div>
        </div>

        <figcaption class="sr-only">
          Daily workspace activity over the last {{ selectedRange }} days showing {{ totalDocsInRange }} documents ingested and {{ totalChatsInRange }} chat sessions created.
        </figcaption>
      </figure>
  </SectionCard>
</template>
