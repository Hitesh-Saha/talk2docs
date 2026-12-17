<script setup lang="ts">
import { ref } from 'vue'
import { Globe, Loader2 } from 'lucide-vue-next'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Button } from '@/components/ui/button'
import SelectField, { type SelectOption } from '@/components/common/SelectField.vue'

defineProps<{
  isUploading: boolean
}>()

const emit = defineEmits<{
  (e: 'ingest-url', payload: { url: string; type: string }): void
}>()

const urlInput = ref('')
const urlType = ref('pdf')

const urlTypeOptions: SelectOption[] = [
  { value: 'pdf', label: 'PDF Document' },
  { value: 'txt', label: 'Text Document' },
  { value: 'docx', label: 'Word Document' },
  { value: 'md', label: 'Markdown Document' },
  { value: 'webpage', label: 'Web Page' },
]

const handleSubmit = () => {
  if (!urlInput.value.trim()) return
  emit('ingest-url', { url: urlInput.value.trim(), type: urlType.value })
  urlInput.value = ''
}
</script>

<template>
  <form @submit.prevent="handleSubmit" class="space-y-4">
    <div class="space-y-1.5">
      <Label for="web-url" class="text-xs font-bold text-slate-500 dark:text-slate-400">
        Web URL
      </Label>
      <Input
        id="web-url"
        v-model="urlInput"
        type="url"
        placeholder="https://example.com/document.pdf"
        required
        class="bg-white dark:bg-[#151b29]/50 border-slate-200 dark:border-slate-800 focus-visible:ring-indigo-500 h-10"
      />
    </div>

    <SelectField
      id="url-type"
      v-model="urlType"
      label="URL Type"
      :options="urlTypeOptions"
    />

    <Button
      type="submit"
      class="w-full font-semibold transition-all duration-300 bg-gradient-to-r from-indigo-500 to-purple-600 hover:opacity-95 text-white shadow-md shadow-indigo-500/25 hover:shadow-lg hover:shadow-indigo-500/35"
      :disabled="!urlInput.trim() || isUploading"
    >
      <Loader2 v-if="isUploading" class="mr-2 h-4 w-4 animate-spin" />
      <Globe v-else class="mr-2 h-4 w-4" />
      {{ isUploading ? 'Processing…' : 'Ingest from URL' }}
    </Button>
  </form>
</template>
