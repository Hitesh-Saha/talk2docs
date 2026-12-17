<script setup lang="ts">
import { AlertTriangle, Trash2, Loader2 } from 'lucide-vue-next'
import { Button } from '@/components/ui/button'
import SectionCard from '@/components/common/SectionCard.vue'

defineProps<{
  isPending: boolean
}>()

const emit = defineEmits<{
  (e: 'delete-account'): void
}>()
</script>

<template>
  <SectionCard
    title="Danger Zone"
    subtitle="Irreversible account actions"
    :icon="AlertTriangle"
    tone="red"
    card-class="border-red-200/50 dark:border-red-950/40 hover:border-red-300 dark:hover:border-red-900/60"
    header-class="border-red-50/50 dark:border-red-950/20"
  >
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div class="space-y-1">
        <h4 class="text-xs font-bold text-slate-800 dark:text-slate-100">Delete Account</h4>
        <p class="text-[11px] text-slate-500 dark:text-slate-400 leading-relaxed max-w-md">
          Permanently deletes your account, personal configurations, and all associated document indexing data. This action is irreversible.
        </p>
      </div>

      <Button
        type="button"
        class="font-semibold transition-all duration-300 bg-red-600 hover:bg-red-700 hover:opacity-95 text-white shadow-md shadow-red-500/20 whitespace-nowrap h-9 shrink-0"
        :disabled="isPending"
        @click="emit('delete-account')"
      >
        <Loader2 v-if="isPending" class="mr-2 h-4 w-4 animate-spin" />
        <Trash2 v-else class="mr-2 h-4 w-4" />
        {{ isPending ? 'Deleting…' : 'Delete Account' }}
      </Button>
    </div>
  </SectionCard>
</template>
