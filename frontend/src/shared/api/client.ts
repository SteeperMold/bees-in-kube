export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

let configuredApiBase = '/api/v1'
let authToken: string | null = null

export function setApiBase(base: string): void {
  configuredApiBase = base.replace(/\/+$/, '') || '/api/v1'
}

export function getApiBase(): string {
  return configuredApiBase
}

export function setAuthToken(token: string | null): void {
  authToken = token
}

function extractErrorMessage(payload: unknown, fallback: string): string {
  if (!payload || typeof payload !== 'object') {
    return fallback
  }

  const data = payload as { detail?: unknown; statusMessage?: unknown; message?: unknown }

  if (typeof data.detail === 'string' && data.detail) {
    return data.detail
  }

  if (Array.isArray(data.detail)) {
    const messages = data.detail
      .map((item) => {
        if (item && typeof item === 'object' && 'msg' in item) {
          return String(item.msg)
        }
        return ''
      })
      .filter(Boolean)
    if (messages.length > 0) {
      return messages.join('; ')
    }
  }

  if (typeof data.statusMessage === 'string' && data.statusMessage) {
    return data.statusMessage
  }

  if (typeof data.message === 'string' && data.message) {
    return data.message
  }

  return fallback
}

export async function apiFetch<T>(
  path: string,
  options: {
    method?: 'GET' | 'POST' | 'DELETE'
    query?: Record<string, string | number | undefined>
    body?: unknown
    signal?: AbortSignal
  } = {},
): Promise<T> {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  const params = new URLSearchParams()

  if (options.query) {
    for (const [key, value] of Object.entries(options.query)) {
      if (value !== undefined && value !== '') {
        params.set(key, String(value))
      }
    }
  }

  const queryString = params.toString()
  const url = `${configuredApiBase}${normalizedPath}${queryString ? `?${queryString}` : ''}`

  const headers: Record<string, string> = {
    Accept: 'application/json',
  }

  if (authToken) {
    headers.Authorization = `Bearer ${authToken}`
  }

  let bodyPayload: string | undefined
  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    bodyPayload = JSON.stringify(options.body)
  }

  const response = await fetch(url, {
    method: options.method ?? 'GET',
    headers,
    body: bodyPayload,
    signal: options.signal,
  })

  if (!response.ok) {
    let errorMessage = `HTTP ${response.status}`
    try {
      errorMessage = extractErrorMessage(await response.json(), errorMessage)
    } catch {
      errorMessage = response.statusText || errorMessage
    }
    throw new ApiError(errorMessage, response.status)
  }

  if (response.status === 204) {
    return undefined as T
  }

  const text = await response.text()
  if (!text) {
    return undefined as T
  }

  return JSON.parse(text) as T
}
