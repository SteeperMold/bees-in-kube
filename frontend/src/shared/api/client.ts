export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

let configuredApiBase = '/api/v1'

export function setApiBase(base: string): void {
  configuredApiBase = base.replace(/\/+$/, '') || '/api/v1'
}

export function getApiBase(): string {
  return configuredApiBase
}

export async function apiFetch<T>(
  path: string,
  options: {
    method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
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
      const data = (await response.json()) as { statusMessage?: string; message?: string }
      errorMessage = data.statusMessage || data.message || errorMessage
    } catch {
      errorMessage = response.statusText || errorMessage
    }
    throw new ApiError(errorMessage, response.status)
  }

  return (await response.json()) as T
}
