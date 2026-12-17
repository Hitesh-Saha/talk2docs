<script setup lang="ts">
import { useId } from 'vue'

withDefaults(
  defineProps<{
    showText?: boolean
    size?: 'sm' | 'md' | 'lg'
    glow?: boolean
  }>(),
  {
    showText: true,
    size: 'md',
    glow: false,
  }
)

const uid = useId()
const bgGradientId = `t2d-bg-${uid}`
const pageGradientId = `t2d-page-${uid}`
</script>

<template>
  <div class="flex items-center gap-2.5 min-w-0 select-none">
    <div
      class="rounded-xl flex items-center justify-center shrink-0 transition-shadow duration-200"
      :class="[
        size === 'sm' ? 'w-7 h-7' : size === 'lg' ? 'w-12 h-12 rounded-2xl' : 'w-8 h-8',
        glow ? 'shadow-[0_0_18px_rgba(99,102,241,0.45)]' : 'shadow-md',
      ]"
    >
      <svg
        viewBox="0 0 36 36"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        class="w-full h-full"
        aria-hidden="true"
      >
        <defs>
          <linearGradient :id="bgGradientId" x1="2" y1="2" x2="34" y2="34" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#6366f1" />
            <stop offset="55%" stop-color="#7c3aed" />
            <stop offset="100%" stop-color="#9333ea" />
          </linearGradient>
          <linearGradient :id="pageGradientId" x1="9" y1="7" x2="26" y2="28" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#ffffff" />
            <stop offset="100%" stop-color="#e0e7ff" />
          </linearGradient>
        </defs>
        <rect width="36" height="36" rx="9" :fill="`url(#${bgGradientId})`" />
        <rect
          x="0.75"
          y="0.75"
          width="34.5"
          height="34.5"
          rx="8.25"
          stroke="white"
          stroke-opacity="0.18"
          stroke-width="1.5"
        />
        <!-- Document + dialogue tail silhouette -->
        <path
          d="M11.5 8.5H20.2L25.5 13.8V23.2C25.5 24.75 24.25 26 22.7 26H17.3L13.1 29.3C12.5 29.77 11.65 29.34 11.65 28.58V26H11.5C9.95 26 8.7 24.75 8.7 23.2V11.3C8.7 9.75 9.95 8.5 11.5 8.5Z"
          :fill="`url(#${pageGradientId})`"
        />
        <!-- Folded page corner -->
        <path
          d="M20.2 8.5V12.5C20.2 13.22 20.78 13.8 21.5 13.8H25.5L20.2 8.5Z"
          fill="#a5b4fc"
        />
        <!-- Dialogue lines inside document -->
        <rect x="12.2" y="15.8" width="9.4" height="2" rx="1" fill="#6366f1" />
        <rect x="12.2" y="19.6" width="6.2" height="2" rx="1" fill="#7c3aed" fill-opacity="0.85" />
        <!-- AI spark accent -->
        <path
          d="M27.6 5.6L28.25 7.45L30.1 8.1L28.25 8.75L27.6 10.6L26.95 8.75L25.1 8.1L26.95 7.45L27.6 5.6Z"
          fill="#ffffff"
        />
      </svg>
    </div>

    <span
      v-if="showText"
      class="font-bold tracking-tight text-slate-800 dark:text-slate-100 whitespace-nowrap overflow-hidden"
      :class="size === 'sm' ? 'text-base' : 'text-lg'"
    >
      Talk<span class="bg-gradient-to-r from-indigo-500 to-purple-500 bg-clip-text text-transparent">2</span>Docs
    </span>
  </div>
</template>
