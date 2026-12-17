<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Eye, EyeOff, Github, Globe, KeyRound, Loader2, Lock } from 'lucide-vue-next'
import SelectField from '@/components/common/SelectField.vue'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'

defineProps<{
  isUploading: boolean
}>()

export type GitHubRepoVisibility = 'public' | 'private'

const emit = defineEmits<{
  (
    e: 'ingest-github',
    payload: {
      url: string
      branch: string
      includeDocs: boolean
      visibility: GitHubRepoVisibility
      accessToken: string
    }
  ): void
}>()

const githubUrl = ref('')
const githubBranch = ref('main')
const visibility = ref<GitHubRepoVisibility>('public')
const accessToken = ref('')
const showToken = ref(false)
const includeDocs = ref(true)

const visibilityOptions = [
  { value: 'public', label: 'Public Repository' },
  { value: 'private', label: 'Private Repository' },
]

watch(visibility, (next) => {
  if (next === 'public') {
    accessToken.value = ''
    showToken.value = false
  }
})

const canSubmit = computed(() => {
  if (!githubUrl.value.trim()) return false
  if (visibility.value === 'private' && !accessToken.value.trim()) return false
  return true
})

const handleSubmit = () => {
  if (!canSubmit.value) return
  emit('ingest-github', {
    url: githubUrl.value.trim(),
    branch: githubBranch.value.trim() || 'main',
    includeDocs: includeDocs.value,
    visibility: visibility.value,
    accessToken: visibility.value === 'private' ? accessToken.value.trim() : '',
  })
  githubUrl.value = ''
  githubBranch.value = 'main'
  visibility.value = 'public'
  accessToken.value = ''
  showToken.value = false
  includeDocs.value = true
}
</script>

<template>
  <form @submit.prevent="handleSubmit" class="space-y-4">
    <!-- Repo URL -->
    <div class="space-y-1.5">
      <Label for="github-url" class="text-xs font-bold text-slate-500 dark:text-slate-400">
        GitHub Repository URL
      </Label>
      <Input
        id="github-url"
        v-model="githubUrl"
        type="url"
        placeholder="https://github.com/username/repo"
        required
        class="bg-white dark:bg-[#151b29]/50 border-slate-200 dark:border-slate-800 focus-visible:ring-indigo-500 h-10"
      />
    </div>

    <!-- Visibility & Branch -->
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
      <SelectField
        id="github-visibility"
        v-model="visibility"
        label="Repository Access"
        :options="visibilityOptions"
      />

      <div class="space-y-1.5">
        <Label for="github-branch" class="text-xs font-bold text-slate-500 dark:text-slate-400">
          Branch (optional)
        </Label>
        <Input
          id="github-branch"
          v-model="githubBranch"
          type="text"
          placeholder="main"
          class="bg-white dark:bg-[#151b29]/50 border-slate-200 dark:border-slate-800 focus-visible:ring-indigo-500 h-10"
        />
      </div>
    </div>

    <!-- Visibility Indicator / Private Token Input -->
    <div
      v-if="visibility === 'private'"
      class="space-y-2 rounded-xl border border-indigo-500/25 bg-indigo-500/[0.04] dark:bg-indigo-500/[0.06] p-3.5"
    >
      <div class="flex items-center justify-between gap-2">
        <Label
          for="github-pat"
          class="text-xs font-bold text-slate-700 dark:text-slate-200 flex items-center gap-1.5"
        >
          <KeyRound class="w-3.5 h-3.5 text-indigo-500" />
          GitHub Personal Access Token
        </Label>
        <span class="inline-flex items-center gap-1 text-[10px] font-semibold text-indigo-600 dark:text-indigo-400">
          <Lock class="w-3 h-3" />
          Required for private
        </span>
      </div>

      <div class="relative">
        <Input
          id="github-pat"
          v-model="accessToken"
          :type="showToken ? 'text' : 'password'"
          placeholder="ghp_... or github_pat_..."
          autocomplete="off"
          required
          class="bg-white dark:bg-[#151b29]/80 border-slate-200 dark:border-slate-800 focus-visible:ring-indigo-500 h-9 pr-10 font-mono text-xs"
        />
        <Button
          type="button"
          variant="ghost"
          size="icon"
          :aria-label="showToken ? 'Hide token' : 'Show token'"
          @click="showToken = !showToken"
          class="absolute right-1 top-1/2 -translate-y-1/2 h-7 w-7 text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
        >
          <Eye v-if="showToken" class="h-4 w-4" />
          <EyeOff v-else class="h-4 w-4" />
        </Button>
      </div>

      <p class="text-[11px] text-slate-500 dark:text-slate-400 leading-relaxed">
        Needs read-only repository contents permission. Used only for this fetch and not stored.
      </p>
    </div>

    <div
      v-else
      class="flex items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400"
    >
      <Globe class="w-3.5 h-3.5 text-emerald-500 shrink-0" />
      <span>Public repositories are fetched directly without a personal access token.</span>
    </div>

    <!-- Checkbox row -->
    <div class="flex items-center space-x-2 py-1 select-none">
      <Checkbox
        id="include-docs"
        :checked="includeDocs"
        @update:checked="includeDocs = $event"
        class="border-slate-300 dark:border-slate-700 data-[state=checked]:bg-indigo-600 dark:data-[state=checked]:bg-indigo-500"
      />
      <label
        for="include-docs"
        class="text-xs font-semibold leading-none text-slate-600 dark:text-slate-300 cursor-pointer"
      >
        Include documentation files (README, docs/)
      </label>
    </div>

    <!-- Submit Button -->
    <Button
      type="submit"
      class="w-full font-semibold transition-all duration-300 bg-gradient-to-r from-indigo-500 to-purple-600 hover:opacity-95 text-white shadow-md shadow-indigo-500/25 hover:shadow-lg hover:shadow-indigo-500/35"
      :disabled="!canSubmit || isUploading"
    >
      <Loader2 v-if="isUploading" class="mr-2 h-4 w-4 animate-spin" />
      <Github v-else class="mr-2 h-4 w-4" />
      {{ isUploading ? 'Cloning…' : 'Clone Repository' }}
    </Button>
  </form>
</template>
