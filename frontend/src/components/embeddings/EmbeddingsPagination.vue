<script setup lang="ts">
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'
import { Button } from '@/components/ui/button'

const props = defineProps<{
  currentPage: number
  totalPages: number
}>()

const emit = defineEmits<{
  (e: 'change-page', page: number): void
}>()

const prevPage = () => {
  if (props.currentPage > 1) {
    emit('change-page', props.currentPage - 1)
  }
}

const nextPage = () => {
  if (props.currentPage < props.totalPages) {
    emit('change-page', props.currentPage + 1)
  }
}
</script>

<template>
  <div class="flex items-center justify-center gap-4 py-2 select-none animate-fade-in">
    <!-- Prev button -->
    <Button
      variant="outline"
      size="sm"
      class="h-8 border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 font-semibold gap-1 text-xs"
      :disabled="currentPage === 1"
      @click="prevPage"
    >
      <ChevronLeft class="h-3.5 w-3.5" />
      Prev
    </Button>

    <!-- Page indicator -->
    <span class="text-xs font-semibold text-slate-500 dark:text-slate-400">
      Page {{ currentPage }} of {{ totalPages }}
    </span>

    <!-- Next button -->
    <Button
      variant="outline"
      size="sm"
      class="h-8 border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 font-semibold gap-1 text-xs"
      :disabled="currentPage === totalPages"
      @click="nextPage"
    >
      Next
      <ChevronRight class="h-3.5 w-3.5" />
    </Button>
  </div>
</template>
