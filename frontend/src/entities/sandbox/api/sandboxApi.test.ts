import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '@shared/api'
import {
  createSandboxRequest,
  deleteSandboxRequest,
  fetchSandboxes,
  updateSandboxRequest,
} from './sandboxApi'

describe('sandboxApi', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('builds query string for list endpoint', async () => {
    const mockResponse = {
      items: [],
      total: 0,
      offset: 9,
      limit: 9,
      hasMore: false,
      countsByStatus: { ready: 0, provisioning: 0, updating: 0, removing: 0, failed: 0 },
    }
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify(mockResponse), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    const result = await fetchSandboxes({ q: 'billing', status: 'ready', offset: 9, limit: 9 })
    expect(result.total).toBe(0)
    expect(fetchSpy).toHaveBeenCalledTimes(1)
    const calledUrl = String(fetchSpy.mock.calls[0]?.[0])
    expect(calledUrl).toContain('/api/v1/sandboxes?')
    expect(calledUrl).toContain('q=billing')
    expect(calledUrl).toContain('status=ready')
    expect(calledUrl).toContain('offset=9')
  })

  it('sends POST, PATCH, DELETE requests and throws ApiError on failure', async () => {
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ id: 'sbx-1', token: 'tok', kubeconfig: 'yaml' }), {
          status: 201,
        }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ id: 'sbx-1', name: 'next' }), { status: 200 }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ deleted: true, id: 'sbx-1' }), { status: 200 }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ statusMessage: 'Sandbox not found' }), { status: 404 }),
      )

    const created = await createSandboxRequest({ name: 'test' })
    expect(created.id).toBe('sbx-1')

    const updated = await updateSandboxRequest('sbx-1', { name: 'next' })
    expect(updated.name).toBe('next')

    const deleted = await deleteSandboxRequest('sbx-1')
    expect(deleted.deleted).toBe(true)

    await expect(fetchSandboxes()).rejects.toMatchObject({
      name: 'ApiError',
      status: 404,
      message: 'Sandbox not found',
    })
    expect(fetchSpy).toHaveBeenCalledTimes(4)
    expect(ApiError).toBeDefined()
  })
})
