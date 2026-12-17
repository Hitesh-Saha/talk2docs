<template>
  <div class="relative flex w-screen h-screen overflow-hidden bg-background">
    <!-- Sidebar -->
    <Sidebar :collapsed="collapsed" @toggle-collapse="collapsed = !collapsed" />

    <!-- Main Content Area -->
    <main class="main-content">
      <router-view v-slot="{ Component }">
        <transition name="page" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import Sidebar from '@/components/navbar/Sidebar.vue'

const collapsed = ref(false)
</script>

<style scoped>
.main-content {
  flex: 1;
  min-width: 0;
  overflow-y: auto;
  height: 100vh;
  background: hsl(var(--background));
  transition: background-color 0.3s ease;
}

/* Page transition */
.page-enter-active,
.page-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}
.page-enter-from {
  opacity: 0;
  transform: translateY(8px);
}
.page-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}
</style>