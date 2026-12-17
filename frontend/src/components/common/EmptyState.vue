<script setup lang="ts">
import type { Component } from 'vue'
import { cn } from '@/lib/utils'

withDefaults(
  defineProps<{
    icon: Component
    title: string
    description?: string
    dashed?: boolean
    className?: string
  }>(),
  {
    dashed: false,
  }
)
</script>

<template>
  <div
    :class="
      cn(
        'flex flex-col items-center justify-center text-center',
        dashed
          ? 'p-12 border border-dashed border-slate-200 dark:border-slate-800/80 rounded-xl bg-white dark:bg-[#151b29]/50 shadow-sm max-w-xl mx-auto my-12 animate-fade-in'
          : 'p-8 text-slate-400 dark:text-slate-500',
        className
      )
    "
  >
    <div
      v-if="dashed"
      class="w-14 h-14 rounded-2xl bg-indigo-500/10 dark:bg-indigo-500/15 border border-indigo-500/20 flex items-center justify-center text-indigo-600 dark:text-indigo-400 shadow-sm mb-4"
    >
      <component :is="icon" class="w-6 h-6" aria-hidden="true" />
    </div>
    <component
      v-else
      :is="icon"
      class="w-8 h-8 opacity-60 mb-2"
      aria-hidden="true"
    />

    <h3
      :class="
        dashed
          ? 'text-sm font-bold text-slate-800 dark:text-slate-200'
          : 'text-sm font-medium'
      "
    >
      {{ title }}
    </h3>

    <p
      v-if="description"
      class="text-xs text-slate-500 dark:text-slate-400 max-w-sm mt-1 leading-relaxed"
    >
      {{ description }}
    </p>

    <div v-if="$slots.action" class="mt-4">
      <slot name="action" />
    </div>
  </div>
</template>
