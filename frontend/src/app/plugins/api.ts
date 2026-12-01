import { setApiBase } from '@shared/api'

export default defineNuxtPlugin(() => {
  const config = useRuntimeConfig()
  if (typeof config.public.apiBase === 'string' && config.public.apiBase) {
    setApiBase(config.public.apiBase)
  }
})
