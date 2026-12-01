import { onMounted, ref } from 'vue'

export type ColorMode = 'light' | 'dark'

const theme = ref<ColorMode>('light')
const initialized = ref(false)

function applyTheme(mode: ColorMode) {
  if (typeof document === 'undefined') {
    return
  }
  const root = document.documentElement
  if (mode === 'dark') {
    root.classList.add('dark')
  } else {
    root.classList.remove('dark')
  }
}

export function useTheme() {
  onMounted(() => {
    if (initialized.value) {
      return
    }
    initialized.value = true
    const saved = typeof localStorage !== 'undefined' ? localStorage.getItem('bees-theme') : null
    if (saved === 'dark' || saved === 'light') {
      theme.value = saved
    } else if (
      typeof window !== 'undefined' &&
      window.matchMedia?.('(prefers-color-scheme: dark)').matches
    ) {
      theme.value = 'dark'
    }
    applyTheme(theme.value)
  })

  function toggleTheme() {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
    applyTheme(theme.value)
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem('bees-theme', theme.value)
    }
  }

  return {
    theme,
    toggleTheme,
  }
}
