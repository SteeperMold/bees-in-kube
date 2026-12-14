import { computed, readonly, ref } from 'vue'
import { setAuthToken } from '@shared/api'
import type { AuthSession } from './types'

const STORAGE_KEY = 'bees-in-kube.session'

const session = ref<AuthSession | null>(null)
let loaded = false

function isBrowser(): boolean {
  return typeof window !== 'undefined'
}

function readStorage(): AuthSession | null {
  if (!isBrowser()) {
    return null
  }

  const raw = window.localStorage.getItem(STORAGE_KEY)
  if (!raw) {
    return null
  }

  try {
    const parsed = JSON.parse(raw) as AuthSession
    if (!parsed?.accessToken || !parsed?.user?.id) {
      return null
    }
    return parsed
  } catch {
    window.localStorage.removeItem(STORAGE_KEY)
    return null
  }
}

export function loadSession(): void {
  if (loaded) {
    return
  }
  loaded = true

  const stored = readStorage()
  session.value = stored
  setAuthToken(stored?.accessToken ?? null)
}

export function saveSession(next: AuthSession): void {
  loaded = true
  session.value = next
  setAuthToken(next.accessToken)
  if (isBrowser()) {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
  }
}

export function clearSession(): void {
  loaded = true
  session.value = null
  setAuthToken(null)
  if (isBrowser()) {
    window.localStorage.removeItem(STORAGE_KEY)
  }
}

export function useSession() {
  loadSession()

  const user = computed(() => session.value?.user ?? null)
  const isAuthenticated = computed(() => user.value !== null)

  return {
    session: readonly(session),
    user,
    isAuthenticated,
    saveSession,
    logout: clearSession,
  }
}
