<script setup lang="ts">
import { ref } from 'vue'
import { Eye, EyeOff } from 'lucide-vue-next'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

const model = defineModel<string>({ default: '' })

withDefaults(
  defineProps<{
    id?: string
    placeholder?: string
    required?: boolean
    autocomplete?: string
    disabled?: boolean
    inputClass?: string
  }>(),
  {
    placeholder: '••••••••',
    required: false,
    disabled: false,
  }
)

const isVisible = ref(false)
</script>

<template>
  <div class="relative">
    <Input
      :id="id"
      v-model="model"
      :type="isVisible ? 'text' : 'password'"
      :placeholder="placeholder"
      :required="required"
      :autocomplete="autocomplete"
      :disabled="disabled"
      :class="cn('pr-10', inputClass)"
    />
    <Button
      type="button"
      variant="ghost"
      size="icon"
      :aria-pressed="isVisible"
      :aria-label="isVisible ? 'Hide password' : 'Show password'"
      @click="isVisible = !isVisible"
      class="absolute right-1 top-1/2 -translate-y-1/2 h-8 w-8 text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800"
    >
      <Eye v-if="isVisible" class="h-4 w-4" />
      <EyeOff v-else class="h-4 w-4" />
    </Button>
  </div>
</template>
