<template>
  <div class="space-y-1.5 animate-fade-in select-none">
    <h1 class="text-3xl font-extrabold tracking-tight text-slate-800 dark:text-slate-100">
      {{ title }}
    </h1>
    <p v-if="subtitle" class="text-sm text-slate-500 dark:text-slate-400">
      {{ subtitle }}
    </p>
  </div>
</template>

<script setup lang="ts">
defineProps<{ title: string; subtitle?: string }>()
</script>