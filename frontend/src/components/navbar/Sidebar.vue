<template>
  <aside
    class="flex flex-col h-screen p-3 border-r bg-white dark:bg-[#151b29] border-slate-200 dark:border-slate-800 transition-all duration-300 ease-in-out relative z-30 select-none"
    :class="collapsed ? 'w-16' : 'w-60'"
  >
    <!-- Logo (acts as sidebar collapse/expand toggle) -->
    <button
      type="button"
      @click="emit('toggle-collapse')"
      :aria-expanded="!collapsed"
      :aria-label="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
      :title="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
      class="flex items-center rounded-lg overflow-hidden mb-2 transition-colors hover:bg-slate-100 dark:hover:bg-slate-800/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 cursor-pointer"
      :class="collapsed ? 'justify-center h-10 w-10 mx-auto p-0' : 'w-full p-2 justify-start'"
    >
      <BrandLogo :show-text="!collapsed" glow />
    </button>

    <Separator class="mb-4 bg-slate-200 dark:bg-slate-800" />

    <!-- Nav -->
    <nav class="flex flex-col gap-1.5 flex-1">
      <TooltipProvider :delay-duration="0">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          custom
          v-slot="{ href, navigate, isActive }"
        >
          <Tooltip :disabled="!collapsed">
            <TooltipTrigger as-child>
              <Button
                as="a"
                :href="href"
                @click="handleNavClick(item.to, navigate, $event)"
                variant="ghost"
                :class="[
                  'w-full transition-all duration-200 relative',
                  collapsed ? 'justify-center p-0 h-10 w-10 mx-auto' : 'justify-start gap-3 px-3 h-10',
                  isActive
                    ? 'bg-indigo-500/10 text-indigo-600 dark:bg-indigo-500/15 dark:text-indigo-400 border border-indigo-500/20'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-100 dark:hover:bg-slate-800/50'
                ]"
              >
                <component
                  :is="item.icon"
                  class="w-4 h-4 shrink-0"
                />
                <span v-if="!collapsed" class="text-sm font-medium">{{ item.label }}</span>
                <!-- Active indicator dot -->
                <div v-if="isActive && !collapsed" class="absolute right-3 w-1.5 h-1.5 rounded-full bg-indigo-500 dark:bg-indigo-400" />
              </Button>
            </TooltipTrigger>
            <TooltipContent side="right" class="bg-popover text-popover-foreground border border-border p-2 rounded shadow-md text-xs">
              {{ item.label }}
            </TooltipContent>
          </Tooltip>
        </router-link>
      </TooltipProvider>
    </nav>

    <Separator class="mb-2 bg-slate-200 dark:bg-slate-800" />
    <!-- Bottom Actions / User Section -->
    <div class="flex flex-col gap-2">

      <!-- User Area -->
      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <button
            :class="[
              'flex items-center gap-3 w-full p-2 rounded-lg text-left transition-all duration-200 outline-none hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300',
              collapsed ? 'justify-center p-0 h-10 w-10 mx-auto' : ''
            ]"
          >
            <div class="avatar w-8 h-8 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-xs font-bold text-white shrink-0 shadow-md">
              {{ userInitials }}
            </div>
            <div v-if="!collapsed" class="flex-1 min-w-0">
              <p class="text-xs font-semibold truncate text-slate-800 dark:text-slate-100">{{ userName }}</p>
              <p class="text-[10px] text-slate-500 dark:text-slate-400 truncate">Free Plan</p>
            </div>
          </button>
        </DropdownMenuTrigger>
        <DropdownMenuContent
          :side="collapsed ? 'right' : 'top'"
          align="end"
          class="w-56 p-1 border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#151b29] text-slate-700 dark:text-slate-300 rounded-lg shadow-lg"
        >
          <!-- Theme toggle -->
          <DropdownMenuItem @click="toggleTheme" class="flex items-center justify-between px-2 py-1.5 text-sm rounded cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 focus:bg-slate-100 dark:focus:bg-slate-800 outline-none select-none">
            <div class="flex items-center gap-2">
              <component :is="isDark ? Moon : Sun" class="w-4 h-4 shrink-0 text-slate-500" />
              <span class="text-slate-500">{{ isDark ? 'Dark' : 'Light' }} Mode</span>
            </div>
            <!-- Mini toggle switch -->
            <div class="w-8 h-5 rounded-full bg-indigo-600 dark:bg-indigo-500 relative transition-colors duration-200" :class="{ 'bg-slate-300 dark:bg-slate-700': !isDark }">
              <div class="w-3.5 h-3.5 rounded-full bg-white absolute top-0.5 left-0.5 transition-transform duration-200 shadow-sm" :class="{ 'translate-x-3': isDark }" />
            </div>
          </DropdownMenuItem>

          <!-- Help & Docs -->
          <DropdownMenuItem as-child>
            <a href="https://docs.example.com" target="_blank" class="flex items-center gap-2 px-2 py-1.5 text-sm rounded cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 focus:bg-slate-100 dark:focus:bg-slate-800 outline-none select-none">
              <HelpCircle class="w-4 h-4 shrink-0 text-slate-500" />
              <span class="flex-1 text-slate-500">Help &amp; Docs</span>
              <ExternalLink class="w-3 h-3 opacity-50 shrink-0 text-slate-500" />
            </a>
          </DropdownMenuItem>

          <DropdownMenuSeparator class="h-px bg-slate-200 dark:bg-slate-800 my-1" />

          <!-- Logout -->
          <DropdownMenuItem @click="logout" class="flex items-center gap-2 px-2 py-1.5 text-sm rounded cursor-pointer text-rose-600 dark:text-rose-400 hover:bg-rose-950/50 dark:hover:bg-rose-950/30 outline-none select-none">
            <LogOut class="w-4 h-4 shrink-0" />
            <span>Log out</span>
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Database, Settings, MessageSquare, Upload, Gauge,
  LogOut, Moon, Sun,
  HelpCircle, ExternalLink,
} from 'lucide-vue-next'
import BrandLogo from '@/components/common/BrandLogo.vue'
import { useGetUser, useLogout } from '@/api/auth'
import { useTheme } from '@/composables/useTheme'

// shadcn UI imports
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'

const route = useRoute()
const router = useRouter()
const { data: userData } = useGetUser()
const { isDark, toggleTheme } = useTheme()
const logoutMutation = useLogout()

defineProps<{
  collapsed: boolean
}>()

const emit = defineEmits<{
  (e: 'toggle-collapse'): void
}>()

const navItems = [
  { to: '/secure/dashboard',  icon: Gauge,         label: 'Dashboard' },
  { to: '/secure/chat',       icon: MessageSquare, label: 'Chat' },
  { to: '/secure/ingest',     icon: Upload,        label: 'Ingest' },
  { to: '/secure/embeddings', icon: Database,      label: 'Embeddings' },
  { to: '/secure/settings',   icon: Settings,      label: 'Settings' },
]

const handleNavClick = (
  to: string,
  navigate: (e?: MouseEvent) => void,
  event: MouseEvent
) => {
  if (to === '/secure/chat' && route.path === '/secure/chat') {
    event.preventDefault()
    router.push({ path: '/secure/chat', query: { new: '1' } })
    return
  }
  navigate(event)
}

const userName     = computed(() => userData.value?.name || 'User')
const userInitials = computed(() =>
  userName.value.split(' ').map((n: string) => n[0]).slice(0, 2).join('').toUpperCase()
)

const logout = async () => {
  try {
    await logoutMutation.mutateAsync()
  } catch (e) {
    router.push('/login')
  }
}
</script>