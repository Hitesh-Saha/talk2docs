<script setup lang="ts">
import { computed } from 'vue'
import { Badge } from '@/components/ui/badge'

const props = withDefaults(
  defineProps<{
    status: 'completed' | 'processing' | 'failed'
    completedLabel?: string
    size?: 'sm' | 'md'
  }>(),
  {
    completedLabel: 'completed',
    size: 'md',
  }
)

const label = computed(() => {
  if (props.status === 'completed') return props.completedLabel
  return props.status
})

const badgeClasses = computed(() => {
  if (props.status === 'completed') {
    return 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20'
  }
  if (props.status === 'processing') {
    return 'bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border-indigo-500/20 animate-pulse'
  }
  return 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20'
})
</script>

<template>
  <Badge
    class="capitalize border shadow-none pointer-events-none select-none"
    :class="[
      badgeClasses,
      size === 'sm' ? 'text-[10px] font-bold px-2 py-0' : 'text-[11px] font-semibold px-2.5 py-0.5',
    ]"
  >
    {{ label }}
  </Badge>
</template>
