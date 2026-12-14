import { loadSession } from '@shared/session'

export default defineNuxtPlugin(() => {
  if (typeof window !== 'undefined') {
    loadSession()
  }
})
