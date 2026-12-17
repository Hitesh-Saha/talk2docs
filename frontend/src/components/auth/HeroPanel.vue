<script setup lang="ts">
import { Search, Zap, Shield } from 'lucide-vue-next'

const features = [
  { icon: Search, label: 'Semantic document search' },
  { icon: Zap,    label: 'Instant AI-powered answers' },
  { icon: Shield, label: 'Source-cited responses' },
]
</script>

<template>
  <div class="relative hidden lg:flex flex-col justify-between w-1/2 min-h-screen bg-slate-950 p-12 overflow-hidden select-none border-l border-slate-200 dark:border-slate-800">
    <!-- Mesh grid backdrop -->
    <div class="absolute inset-0 bg-[linear-gradient(to_right,#1e293b_1px,transparent_1px),linear-gradient(to_bottom,#1e293b_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_0%,#000_70%,transparent_100%)] opacity-30 z-0" />
    
    <!-- Ambient colors -->
    <div class="absolute -top-40 -left-40 w-96 h-96 rounded-full bg-indigo-500/10 blur-3xl z-0" />
    <div class="absolute bottom-10 right-10 w-96 h-96 rounded-full bg-purple-500/10 blur-3xl z-0" />

    <div class="z-10 flex flex-col gap-6 max-w-lg my-auto">
      <div class="inline-flex self-start items-center rounded-full border border-indigo-500/20 bg-indigo-500/10 px-3 py-1 text-xs font-semibold text-indigo-600 dark:text-indigo-400">
        Enterprise AI
      </div>
      <h2 class="text-4xl font-extrabold tracking-tight text-slate-900 dark:text-white sm:text-5xl leading-tight">
        Find answers <br/>
        <span class="bg-gradient-to-r from-indigo-500 to-purple-600 bg-clip-text text-transparent">
          in your docs.
        </span>
      </h2>
      <p class="text-base text-slate-500 dark:text-slate-400 leading-relaxed">
        Ingest PDFs, websites, and GitHub repos. Get instant, cited answers powered by AI — no hallucinations.
      </p>

      <div class="grid gap-4 mt-4">
        <div
          v-for="f in features"
          :key="f.label"
          class="flex items-center gap-3 p-3 rounded-lg border border-slate-200/50 dark:border-slate-800/50 bg-white/50 dark:bg-slate-900/50 backdrop-blur-sm shadow-sm transition-all duration-300 hover:translate-x-1"
        >
          <div class="w-8 h-8 rounded-lg bg-indigo-500/10 dark:bg-indigo-500/15 flex items-center justify-center text-indigo-600 dark:text-indigo-400">
            <component :is="f.icon" class="w-4 h-4 shrink-0" />
          </div>
          <span class="text-sm font-semibold text-slate-800 dark:text-slate-300">{{ f.label }}</span>
        </div>
      </div>
    </div>

    <!-- Bottom watermark -->
    <div class="z-10 text-[10px] text-slate-400 dark:text-slate-600 font-medium tracking-wider uppercase">
      Developed by Hitesh Saha · © {{ new Date().getFullYear() }} Talk2Docs.
    </div>
  </div>
</template>
