import { ref, watch } from 'vue'

// Read saved preference immediately (before mount) so no flash of wrong theme
const savedTheme = typeof window !== 'undefined' ? localStorage.getItem('theme') : null
const isDark = ref(savedTheme ? savedTheme === 'dark' : true)

// Apply immediately on module load
const applyTheme = (dark: boolean) => {
  const html = document.documentElement
  if (dark) {
    html.classList.add('dark')
    html.classList.remove('light')
  } else {
    html.classList.add('light')
    html.classList.remove('dark')
  }
}

// Apply on first load
if (typeof window !== 'undefined') {
  applyTheme(isDark.value)
}

// Keep in sync whenever the ref changes
watch(isDark, (val) => {
  applyTheme(val)
  localStorage.setItem('theme', val ? 'dark' : 'light')
})

export const useTheme = () => {
  const toggleTheme = () => {
    isDark.value = !isDark.value
  }
  return { isDark, toggleTheme }
}
