<script setup lang="ts">
import { ref } from 'vue'
import { Upload, FileText, X, Loader2 } from 'lucide-vue-next'
import { toast } from 'vue-sonner'
import { Button } from '@/components/ui/button'

defineProps<{
  isUploading: boolean
}>()

const emit = defineEmits<{
  (e: 'upload-files', files: File[]): void
}>()

const ALLOWED_EXTENSIONS = new Set(['.pdf', '.csv', '.txt', '.md', '.docx'])

const isDragOver = ref(false)
const selectedFiles = ref<File[]>([])
const fileInput = ref<HTMLInputElement | null>(null)

const isSupportedFile = (file: File): boolean => {
  const dotIdx = file.name.lastIndexOf('.')
  if (dotIdx === -1) return false
  return ALLOWED_EXTENSIONS.has(file.name.slice(dotIdx).toLowerCase())
}

const appendFiles = (incoming: FileList | File[]) => {
  const files = Array.from(incoming)
  const accepted: File[] = []
  const rejected: string[] = []

  for (const file of files) {
    if (isSupportedFile(file)) {
      accepted.push(file)
    } else {
      rejected.push(file.name)
    }
  }

  if (accepted.length > 0) {
    selectedFiles.value = [...selectedFiles.value, ...accepted]
  }
  if (rejected.length > 0) {
    toast.warning(
      `Unsupported file(s) skipped: ${rejected.join(', ')}. Supported: PDF, CSV, TXT, MD, DOCX.`
    )
  }
}

const handleFileSelect = (e: Event) => {
  const target = e.target as HTMLInputElement
  if (target.files) {
    appendFiles(target.files)
    target.value = ''
  }
}

const handleDrop = (e: DragEvent) => {
  isDragOver.value = false
  if (e.dataTransfer?.files) {
    appendFiles(e.dataTransfer.files)
  }
}

const removeFile = (index: number) => {
  selectedFiles.value.splice(index, 1)
}

const handleUpload = () => {
  if (selectedFiles.value.length === 0) return
  emit('upload-files', [...selectedFiles.value])
  selectedFiles.value = []
}

const formatFileSize = (bytes: number) => {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}
</script>

<template>
  <div class="space-y-4">
    <!-- Drag & Drop Zone -->
    <div
      @dragover.prevent="isDragOver = true"
      @dragleave="isDragOver = false"
      @drop.prevent="handleDrop"
      @click="fileInput?.click()"
      class="group relative flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center transition-all duration-300 cursor-pointer focus-within:outline-none focus-within:ring-2 focus-within:ring-indigo-500"
      :class="[
        isDragOver
          ? 'border-indigo-500 bg-indigo-500/5 dark:bg-indigo-500/10'
          : 'border-slate-200 dark:border-slate-800 hover:border-indigo-500/50 hover:bg-slate-50/50 dark:hover:bg-slate-900/30'
      ]"
    >
      <div class="mb-4 flex h-12 w-12 items-center justify-center rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] text-indigo-500 shadow-sm transition-transform duration-300 group-hover:scale-105 group-hover:shadow-md dark:shadow-slate-900/50">
        <Upload class="h-6 w-6" />
      </div>

      <h3 class="text-sm font-bold text-slate-800 dark:text-slate-200">
        Drag &amp; drop files here
      </h3>
      <p class="mt-1 text-xs text-slate-500 dark:text-slate-400">
        PDF, CSV, TXT, MD, and DOCX files supported
      </p>
      <span class="mt-2 text-xs font-semibold text-indigo-600 dark:text-indigo-400 group-hover:underline">
        or click to browse
      </span>

      <input
        ref="fileInput"
        type="file"
        multiple
        accept=".pdf,.csv,.txt,.md,.docx"
        class="sr-only"
        @change="handleFileSelect"
      />
    </div>

    <!-- Selected Files List -->
    <div v-if="selectedFiles.length > 0" class="space-y-2">
      <h4 class="text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider">
        Selected Files ({{ selectedFiles.length }})
      </h4>
      <div class="grid gap-2 max-h-60 overflow-y-auto pr-1">
        <div
          v-for="(file, i) in selectedFiles"
          :key="i"
          class="flex items-center gap-3 rounded-lg border border-slate-100 dark:border-slate-800 bg-white dark:bg-[#151b29]/50 p-2.5 shadow-sm"
        >
          <div class="flex h-8 w-8 items-center justify-center rounded-md bg-indigo-500/10 dark:bg-indigo-500/15 text-indigo-600 dark:text-indigo-400 shrink-0">
            <FileText class="h-4.5 w-4.5" />
          </div>
          <div class="flex-1 min-w-0">
            <p class="text-xs font-semibold text-slate-700 dark:text-slate-300 truncate">
              {{ file.name }}
            </p>
            <p class="text-[10px] text-slate-400 dark:text-slate-500 mt-0.5">
              {{ formatFileSize(file.size) }}
            </p>
          </div>
          <Button
            type="button"
            variant="ghost"
            size="icon"
            class="h-7 w-7 text-slate-400 hover:text-red-500 hover:bg-red-50/50 dark:hover:bg-red-950/20 shrink-0"
            @click.stop="removeFile(i)"
          >
            <X class="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>

    <!-- Upload Button -->
    <Button
      class="w-full font-semibold transition-all duration-300 bg-gradient-to-r from-indigo-500 to-purple-600 hover:opacity-95 text-white shadow-md shadow-indigo-500/25 hover:shadow-lg hover:shadow-indigo-500/35"
      :disabled="selectedFiles.length === 0 || isUploading"
      @click="handleUpload"
    >
      <Loader2 v-if="isUploading" class="mr-2 h-4 w-4 animate-spin" />
      <Upload v-else class="mr-2 h-4 w-4" />
      {{ isUploading ? 'Uploading…' : `Upload ${selectedFiles.length > 0 ? `${selectedFiles.length} file(s)` : 'files'}` }}
    </Button>
  </div>
</template>
