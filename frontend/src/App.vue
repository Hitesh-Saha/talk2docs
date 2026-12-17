<template>
  <div class="min-h-screen max-h-screen flex bg-background relative">
    <router-view></router-view>
    <Toaster :theme="isDark ? 'dark' : 'light'" rich-colors position="top-right" />
  </div>
</template>

<script setup lang="ts">
import { Toaster } from 'vue-sonner'
import { useTheme } from '@/composables/useTheme'
import 'vue-sonner/style.css'

const { isDark } = useTheme()
</script>

<style>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.25s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
