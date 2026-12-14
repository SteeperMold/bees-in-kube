import { proxyRequest } from 'h3'

export default defineEventHandler((event) => {
  const config = useRuntimeConfig(event)
  const backendBaseUrl = String(config.backendBaseUrl || 'http://127.0.0.1:8000').replace(
    /\/+$/,
    '',
  )

  return proxyRequest(event, `${backendBaseUrl}${event.path}`)
})
