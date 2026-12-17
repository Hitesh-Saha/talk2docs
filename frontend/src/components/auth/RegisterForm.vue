<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Loader2 } from 'lucide-vue-next'
import { toast } from 'vue-sonner'
import { useRegister } from '@/api/auth'
import { getApiErrorMessage } from '@/lib/utils'
import AuthCard from '@/components/auth/AuthCard.vue'
import PasswordInput from '@/components/common/PasswordInput.vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

const props = defineProps<{
  initialEmail?: string
}>()

const emit = defineEmits<{
  (e: 'toggle-mode'): void
}>()

const router = useRouter()
const name = ref('')
const email = ref(props.initialEmail || '')
const password = ref('')
const confirmPassword = ref('')

watch(
  () => props.initialEmail,
  (val) => {
    if (val && !email.value) {
      email.value = val
    }
  }
)

const passwordsMismatch = computed(
  () => Boolean(confirmPassword.value) && password.value !== confirmPassword.value
)

const registerMutation = useRegister()

const handleRegister = async () => {
  if (!name.value.trim() || !email.value.trim() || !password.value || !confirmPassword.value) {
    toast.error('Please fill in all fields')
    return
  }

  if (password.value !== confirmPassword.value) {
    toast.error('Passwords do not match')
    return
  }

  try {
    await registerMutation.mutateAsync({
      name: name.value.trim(),
      email: email.value.trim(),
      password: password.value,
    })
    toast.success('Registration successful!')
    router.push('/secure/dashboard')
  } catch (error: unknown) {
    toast.error(getApiErrorMessage(error, 'Registration failed'))
  }
}
</script>

<template>
  <AuthCard
    title="Create an account"
    description="Enter your details to create your Talk2Docs workspace"
    footer-prompt="Already have an account?"
    footer-action-label="Sign in"
    @toggle-mode="emit('toggle-mode')"
  >
    <form @submit.prevent="handleRegister" class="grid gap-4">
      <div class="grid gap-2">
        <Label for="register-name" class="text-slate-600 dark:text-slate-400">Full Name</Label>
        <Input
          id="register-name"
          type="text"
          placeholder="Jane Doe"
          v-model="name"
          required
          autocomplete="name"
          class="bg-slate-50 dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-100 focus-visible:ring-indigo-500"
        />
      </div>

      <div class="grid gap-2">
        <Label for="register-email" class="text-slate-600 dark:text-slate-400">Email</Label>
        <Input
          id="register-email"
          type="email"
          placeholder="jane@company.com"
          v-model="email"
          required
          autocomplete="email"
          class="bg-slate-50 dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-100 focus-visible:ring-indigo-500"
        />
      </div>

      <div class="grid gap-2">
        <Label for="register-password" class="text-slate-600 dark:text-slate-400">Password</Label>
        <PasswordInput
          id="register-password"
          v-model="password"
          required
          autocomplete="new-password"
          input-class="bg-slate-50 dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-100 focus-visible:ring-indigo-500"
        />
      </div>

      <div class="grid gap-2">
        <Label for="register-confirm-password" class="text-slate-600 dark:text-slate-400">
          Confirm Password
        </Label>
        <PasswordInput
          id="register-confirm-password"
          v-model="confirmPassword"
          required
          autocomplete="new-password"
          :input-class="`bg-slate-50 dark:bg-slate-900 text-slate-800 dark:text-slate-100 focus-visible:ring-indigo-500 ${
            passwordsMismatch
              ? 'border-rose-500 dark:border-rose-500'
              : 'border-slate-200 dark:border-slate-800'
          }`"
        />
        <p v-if="passwordsMismatch" class="text-[11px] font-medium text-rose-500">
          Passwords do not match
        </p>
      </div>

      <Button
        type="submit"
        :disabled="registerMutation.isPending.value || passwordsMismatch"
        class="w-full bg-gradient-to-r from-indigo-500 to-purple-600 hover:from-indigo-600 hover:to-purple-700 text-white font-semibold transition-all duration-200 shadow-md py-2.5 mt-2"
      >
        <Loader2 v-if="registerMutation.isPending.value" class="mr-2 h-4 w-4 animate-spin" />
        {{ registerMutation.isPending.value ? 'Creating account…' : 'Create Account' }}
      </Button>
    </form>
  </AuthCard>
</template>
