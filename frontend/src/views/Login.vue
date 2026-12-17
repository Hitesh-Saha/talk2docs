<template>
  <div class="flex min-h-screen w-screen bg-slate-950 text-slate-100 overflow-hidden relative items-center justify-center lg:justify-between">
    <!-- Left Panel: Forms -->
    <div class="flex flex-col items-center justify-center w-full lg:w-1/2 p-6 md:p-12 z-10 min-h-screen">
      <transition name="auth" mode="out-in">
        <LoginForm
          v-if="!isSignUp"
          @toggle-mode="goToSignUp"
          @user-not-found="goToSignUp"
        />
        <RegisterForm
          v-else
          :initial-email="prefillEmail"
          @toggle-mode="goToLogin"
        />
      </transition>
    </div>

    <!-- Right Panel: Hero Banner -->
    <HeroPanel />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import LoginForm from '@/components/auth/LoginForm.vue'
import RegisterForm from '@/components/auth/RegisterForm.vue'
import HeroPanel from '@/components/auth/HeroPanel.vue'

const route = useRoute()
const router = useRouter()

const isSignUp = computed(() => Boolean(route.meta.isSignUp))
const prefillEmail = computed(() =>
  typeof route.query.email === 'string' ? route.query.email : ''
)

const goToSignUp = (email?: string) => {
  router.push({
    name: 'Signup',
    query: email ? { email } : undefined,
  })
}

const goToLogin = () => {
  router.push({ name: 'Login' })
}
</script>

<style scoped>
/* Swapping form transitions */
.auth-enter-active,
.auth-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}
.auth-enter-from {
  opacity: 0;
  transform: translateY(8px);
}
.auth-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}
</style>
