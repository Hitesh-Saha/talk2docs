<script setup lang="ts">
import Header from '@/components/common/Header.vue'

withDefaults(
  defineProps<{
    title: string
    subtitle?: string
    maxWidth?: '4xl' | '6xl'
    spaced?: boolean
  }>(),
  {
    maxWidth: '6xl',
    spaced: false,
  }
)
</script>

<template>
  <div class="flex-1 w-full h-screen overflow-y-auto bg-slate-50/50 dark:bg-[#121620]">
    <div
      class="mx-auto w-full px-6 animate-fade-in-up"
      :class="[
        maxWidth === '4xl' ? 'max-w-4xl py-10 space-y-6' : 'max-w-6xl p-6 space-y-6',
        spaced ? 'space-y-8' : '',
      ]"
    >
      <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <Header :title="title" :subtitle="subtitle" />
        <slot name="actions" />
      </div>

      <slot />
    </div>
  </div>
</template>
