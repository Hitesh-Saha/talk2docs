<script setup lang="ts">
import { Search } from 'lucide-vue-next'
import { Input } from '@/components/ui/input'
import SelectField, { type SelectOption } from '@/components/common/SelectField.vue'

const searchQuery = defineModel<string>('searchQuery', { default: '' })
const statusFilter = defineModel<string>('statusFilter', { default: 'all' })
const typeFilter = defineModel<string>('typeFilter', { default: 'all' })

const statusOptions: SelectOption[] = [
  { value: 'all', label: 'All Statuses' },
  { value: 'completed', label: 'Processed' },
  { value: 'processing', label: 'Processing' },
  { value: 'failed', label: 'Failed' },
]

const typeOptions: SelectOption[] = [
  { value: 'all', label: 'All Types' },
  { value: 'pdf', label: 'PDF' },
  { value: 'docx', label: 'DOCX' },
  { value: 'txt', label: 'TXT' },
  { value: 'md', label: 'MD' },
  { value: 'website', label: 'Web' },
  { value: 'github', label: 'GitHub' },
]
</script>

<template>
  <div class="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 w-full">
    <div class="relative flex-1">
      <Search class="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400 dark:text-slate-500 pointer-events-none" />
      <Input
        v-model="searchQuery"
        type="text"
        aria-label="Search documents by name"
        placeholder="Search documents by name…"
        class="pl-10 h-10 w-full bg-white dark:bg-[#151b29]/50 border-slate-200 dark:border-slate-800 focus-visible:ring-indigo-500"
      />
    </div>

    <div class="flex gap-2 shrink-0">
      <SelectField
        v-model="statusFilter"
        aria-label="Filter by status"
        :options="statusOptions"
        select-class="min-w-[125px] text-xs font-semibold text-slate-700 dark:text-slate-300"
      />
      <SelectField
        v-model="typeFilter"
        aria-label="Filter by document type"
        :options="typeOptions"
        select-class="min-w-[125px] text-xs font-semibold text-slate-700 dark:text-slate-300"
      />
    </div>
  </div>
</template>
