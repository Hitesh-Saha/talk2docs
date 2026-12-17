<script setup lang="ts">
import type { Component } from 'vue'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { cn } from '@/lib/utils'

withDefaults(
  defineProps<{
    title: string
    subtitle?: string
    icon?: Component
    tone?: 'indigo' | 'purple' | 'emerald' | 'red'
    cardClass?: string
    headerClass?: string
    contentClass?: string
  }>(),
  {
    tone: 'indigo',
  }
)

const toneClasses: Record<string, string> = {
  indigo: 'bg-indigo-500/10 dark:bg-indigo-500/15 border-indigo-500/20 text-indigo-600 dark:text-indigo-400',
  purple: 'bg-purple-500/10 dark:bg-purple-500/15 border-purple-500/20 text-purple-600 dark:text-purple-400',
  emerald: 'bg-emerald-500/10 dark:bg-emerald-500/15 border-emerald-500/20 text-emerald-600 dark:text-emerald-400',
  red: 'bg-red-500/10 dark:bg-red-500/15 border-red-500/20 text-red-600 dark:text-red-400',
}
</script>

<template>
  <Card
    :class="
      cn(
        'border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] shadow-sm transition-all duration-300 overflow-hidden',
        cardClass
      )
    "
  >
    <CardHeader
      :class="
        cn(
          'flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-5 pb-3 border-b border-slate-100 dark:border-slate-800/80 space-y-0',
          headerClass
        )
      "
    >
      <div class="flex items-center gap-3 min-w-0">
        <div
          v-if="icon"
          class="flex h-8 w-8 items-center justify-center rounded-lg border shrink-0"
          :class="toneClasses[tone]"
        >
          <component :is="icon" class="h-4 w-4" aria-hidden="true" />
        </div>
        <div class="min-w-0">
          <CardTitle
            class="text-sm font-semibold"
            :class="tone === 'red' ? 'text-red-600 dark:text-red-400' : 'text-slate-800 dark:text-slate-100'"
          >
            {{ title }}
          </CardTitle>
          <CardDescription v-if="subtitle" class="text-xs text-slate-500 dark:text-slate-400">
            {{ subtitle }}
          </CardDescription>
        </div>
      </div>

      <div v-if="$slots['header-actions']" class="flex items-center gap-3 flex-wrap shrink-0">
        <slot name="header-actions" />
      </div>
    </CardHeader>

    <CardContent :class="cn('p-5 pt-4', contentClass)">
      <slot />
    </CardContent>
  </Card>
</template>
