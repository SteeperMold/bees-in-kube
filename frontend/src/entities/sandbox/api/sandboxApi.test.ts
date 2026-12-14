import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, setAuthToken } from '@shared/api'
import {
  createSandboxRequest,
  deleteSandboxRequest,
  fetchSandboxes,
  fetchSandboxById,
  fetchSandboxKubeconfig,
} from './sandboxApi'

describe('sandboxApi', () => {
  afterEach(() => {
    setAuthToken(null)
    vi.restoreAllMocks()
  })

  it('builds query string for list endpoint', async () => {
    const mockResponse = {
      items: [],
      total: 0,
      offset: 9,
      limit: 9,
      has_more: false,
      counts_by_status: { ready: 0, provisioning: 0, removing: 0, failed: 0 },
    }
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify(mockResponse), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    const result = await fetchSandboxes({
      q: 'billing',
      status: 'ready',
      sortBy: 'name',
      sortOrder: 'asc',
      offset: 9,
      limit: 9,
    })
    expect(result.total).toBe(0)
    expect(fetchSpy).toHaveBeenCalledTimes(1)
    const calledUrl = String(fetchSpy.mock.calls[0]?.[0])
    expect(calledUrl).toContain('/api/v1/sandboxes?')
    expect(calledUrl).toContain('q=billing')
    expect(calledUrl).toContain('status=ready')
    expect(calledUrl).toContain('sort_by=name')
    expect(calledUrl).toContain('sort_order=asc')
    expect(calledUrl).toContain('offset=9')
  })

  it('sends auth header, create, kubeconfig and delete requests and maps API errors', async () => {
    setAuthToken('access-token')

    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            id: 'sb-1',
            name: 'test',
            owner: 'Alice',
            description: null,
            status: 'ready',
            namespace: 'sandbox-1',
            endpoint: 'https://localhost:8443/k8s/clusters/local',
            created_at: '2026-12-01T14:00:00.000Z',
            kubeconfig: 'yaml',
          }),
          { status: 201 },
        ),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ kubeconfig: 'apiVersion: v1\nkind: Config\n' }), {
          status: 200,
        }),
      )
      .mockResolvedValueOnce(new Response(null, { status: 204 }))
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ detail: 'Песочница не найдена' }), { status: 404 }),
      )

    const created = await createSandboxRequest({ name: 'test' })
    expect(created.id).toBe('sb-1')

    const kubeconfig = await fetchSandboxKubeconfig('sb-1')
    expect(kubeconfig.kubeconfig).toContain('apiVersion: v1')

    const deleted = await deleteSandboxRequest('sb-1')
    expect(deleted).toBeUndefined()

    await expect(fetchSandboxById('sb-1')).rejects.toMatchObject({
      name: 'ApiError',
      status: 404,
      message: 'Песочница не найдена',
    })
    expect(fetchSpy).toHaveBeenCalledTimes(4)

    const headers = (fetchSpy.mock.calls[0]?.[1]?.headers ?? {}) as Record<string, string>
    expect(headers.Authorization).toBe('Bearer access-token')
    expect(ApiError).toBeDefined()
  })
})
