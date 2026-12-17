<script setup lang="ts">
import { ChevronDown } from 'lucide-vue-next'
import { Label } from '@/components/ui/label'
import { cn } from '@/lib/utils'

export interface SelectOption {
  value: string
  label: string
}

const model = defineModel<string>({ default: '' })

withDefaults(
  defineProps<{
    id?: string
    label?: string
    ariaLabel?: string
    options?: SelectOption[]
    disabled?: boolean
    selectClass?: string
  }>(),
  {
    disabled: false,
  }
)
</script>

<template>
  <div class="space-y-1.5">
    <Label
      v-if="label"
      :for="id"
      class="text-xs font-bold text-slate-600 dark:text-slate-300"
    >
      {{ label }}
    </Label>
    <div class="relative">
      <select
        :id="id"
        v-model="model"
        :aria-label="label ? undefined : ariaLabel"
        :disabled="disabled"
        :class="
          cn(
            'flex h-10 w-full items-center justify-between rounded-md border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29]/50 px-3 py-2 pr-8 text-sm ring-offset-background placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 appearance-none text-slate-700 dark:text-slate-200 cursor-pointer',
            selectClass
          )
        "
      >
        <option
          v-for="opt in options"
          :key="opt.value"
          :value="opt.value"
        >
          {{ opt.label }}
        </option>
        <slot />
      </select>
      <ChevronDown
        class="pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 dark:text-slate-500"
        aria-hidden="true"
      />
    </div>
  </div>
</template>
