<script setup lang="ts">
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import BrandLogo from '@/components/common/BrandLogo.vue'

defineProps<{
  title: string
  description: string
  footerPrompt: string
  footerActionLabel: string
}>()

const emit = defineEmits<{
  (e: 'toggle-mode'): void
}>()
</script>

<template>
  <Card class="w-full max-w-md border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] shadow-xl">
    <CardHeader class="space-y-1">
      <div class="mb-2">
        <BrandLogo />
      </div>
      <CardTitle class="text-2xl font-bold tracking-tight text-slate-800 dark:text-slate-100">
        {{ title }}
      </CardTitle>
      <CardDescription class="text-slate-500 dark:text-slate-400">
        {{ description }}
      </CardDescription>
    </CardHeader>

    <CardContent class="grid gap-4">
      <slot />
    </CardContent>

    <CardFooter class="flex flex-col gap-2">
      <p class="text-xs text-center text-slate-500 dark:text-slate-400">
        {{ footerPrompt }}
        <button
          type="button"
          @click="emit('toggle-mode')"
          class="text-indigo-600 dark:text-indigo-400 hover:underline font-semibold bg-transparent border-0 cursor-pointer p-0 ml-1"
        >
          {{ footerActionLabel }}
        </button>
      </p>
    </CardFooter>
  </Card>
</template>
