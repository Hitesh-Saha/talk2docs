<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { Loader2 } from 'lucide-vue-next'
import { toast } from 'vue-sonner'
import { useLogin } from '@/api/auth'
import { getApiErrorMessage } from '@/lib/utils'
import AuthCard from '@/components/auth/AuthCard.vue'
import PasswordInput from '@/components/common/PasswordInput.vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Checkbox } from '@/components/ui/checkbox'

const emit = defineEmits<{
  (e: 'toggle-mode'): void
  (e: 'user-not-found', email: string): void
}>()

const router = useRouter()
const email = ref('')
const password = ref('')
const rememberMe = ref(false)

const loginMutation = useLogin()

const handleLogin = async () => {
  if (!email.value || !password.value) {
    toast.error('Please fill in all fields')
    return
  }

  try {
    await loginMutation.mutateAsync({
      email: email.value,
      password: password.value,
    })
    toast.success('Login successful!')
    router.push('/secure/dashboard')
  } catch (error: unknown) {
    const status = (error as { response?: { status?: number } })?.response?.status
    if (status === 404) {
      toast.error(getApiErrorMessage(error, 'No account found with this email. Please sign up.'))
      emit('user-not-found', email.value.trim())
      return
    }
    toast.error(getApiErrorMessage(error, 'Login failed'))
  }
}
</script>

<template>
  <AuthCard
    title="Welcome back"
    description="Sign in to your workspace to access your documents"
    footer-prompt="Don't have an account?"
    footer-action-label="Sign up"
    @toggle-mode="emit('toggle-mode')"
  >
    <form @submit.prevent="handleLogin" class="grid gap-4">
      <div class="grid gap-2">
        <Label for="login-email" class="text-slate-600 dark:text-slate-400">Email</Label>
        <Input
          id="login-email"
          type="email"
          placeholder="jane@company.com"
          v-model="email"
          required
          autocomplete="email"
          class="bg-slate-50 dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-100 focus-visible:ring-indigo-500"
        />
      </div>

      <div class="grid gap-2">
        <Label for="login-password" class="text-slate-600 dark:text-slate-400">Password</Label>
        <PasswordInput
          id="login-password"
          v-model="password"
          required
          autocomplete="current-password"
          input-class="bg-slate-50 dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-100 focus-visible:ring-indigo-500"
        />
      </div>

      <div class="flex items-center space-x-2">
        <Checkbox
          id="remember"
          :checked="rememberMe"
          @update:checked="rememberMe = $event"
          class="border-slate-300 dark:border-slate-700 data-[state=checked]:bg-indigo-600 dark:data-[state=checked]:bg-indigo-500"
        />
        <label
          for="remember"
          class="text-xs font-medium leading-none text-slate-500 dark:text-slate-400 cursor-pointer select-none"
        >
          Remember me
        </label>
      </div>

      <Button
        type="submit"
        :disabled="loginMutation.isPending.value"
        class="w-full bg-gradient-to-r from-indigo-500 to-purple-600 hover:from-indigo-600 hover:to-purple-700 text-white font-semibold transition-all duration-200 shadow-md py-2.5"
      >
        <Loader2 v-if="loginMutation.isPending.value" class="mr-2 h-4 w-4 animate-spin" />
        {{ loginMutation.isPending.value ? 'Signing in…' : 'Sign In' }}
      </Button>
    </form>
  </AuthCard>
</template>
