<script setup lang="ts">
import { ref, watch } from 'vue'
import { User, Check, Loader2 } from 'lucide-vue-next'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Button } from '@/components/ui/button'
import SectionCard from '@/components/common/SectionCard.vue'

const props = defineProps<{
  name: string
  email: string
  isPending: boolean
  isLoading: boolean
}>()

const emit = defineEmits<{
  (e: 'save-changes', payload: { name: string; email: string }): void
}>()

const localName = ref(props.name)
const localEmail = ref(props.email)

watch(
  () => [props.name, props.email],
  () => {
    localName.value = props.name
    localEmail.value = props.email
  }
)

const handleSubmit = () => {
  emit('save-changes', { name: localName.value, email: localEmail.value })
}
</script>

<template>
  <SectionCard
    title="Account Information"
    subtitle="Update your profile details"
    :icon="User"
    tone="indigo"
    card-class="hover:border-slate-300 dark:hover:border-slate-700"
  >
    <div v-if="isLoading" class="flex items-center gap-2.5 py-6 text-slate-400 dark:text-slate-500">
      <Loader2 class="h-5 w-5 animate-spin text-indigo-500" />
      <p class="text-xs font-semibold uppercase tracking-wider">Loading profile information…</p>
    </div>

    <form v-else @submit.prevent="handleSubmit" class="space-y-4">
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div class="space-y-1.5">
          <Label for="full-name" class="text-xs font-bold text-slate-500 dark:text-slate-400">
            Full Name
          </Label>
          <Input
            id="full-name"
            v-model="localName"
            type="text"
            placeholder="Jane Doe"
            required
            class="bg-white dark:bg-[#151b29]/50 border-slate-200 dark:border-slate-800 focus-visible:ring-indigo-500 h-10"
          />
        </div>

        <div class="space-y-1.5">
          <Label for="email-address" class="text-xs font-bold text-slate-500 dark:text-slate-400">
            Email Address
          </Label>
          <Input
            id="email-address"
            v-model="localEmail"
            type="email"
            placeholder="jane@company.com"
            required
            class="bg-white dark:bg-[#151b29]/50 border-slate-200 dark:border-slate-800 focus-visible:ring-indigo-500 h-10"
          />
        </div>
      </div>

      <Button
        type="submit"
        class="font-semibold transition-all duration-300 bg-gradient-to-r from-indigo-500 to-purple-600 hover:opacity-95 text-white shadow-md shadow-indigo-500/25 hover:shadow-lg hover:shadow-indigo-500/35 h-9"
        :disabled="isPending || (localName === name && localEmail === email)"
      >
        <Loader2 v-if="isPending" class="mr-2 h-4 w-4 animate-spin" />
        <Check v-else class="mr-2 h-4 w-4" />
        {{ isPending ? 'Saving…' : 'Save Changes' }}
      </Button>
    </form>
  </SectionCard>
</template>
