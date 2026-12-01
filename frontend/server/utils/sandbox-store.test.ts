import { beforeEach, describe, expect, it } from 'vitest'
import {
  createSandbox,
  deleteSandbox,
  getSandboxById,
  getSandboxKubeconfig,
  listSandboxes,
  resetSandboxStore,
  updateSandbox,
} from './sandbox-store'

describe('sandbox-store', () => {
  beforeEach(() => {
    resetSandboxStore()
  })

  it('paginates, filters, searches, and counts statuses', () => {
    const firstPage = listSandboxes({ limit: 8, offset: 0 })
    expect(firstPage.total).toBe(24)
    expect(firstPage.items).toHaveLength(8)
    expect(firstPage.hasMore).toBe(true)

    const secondPage = listSandboxes({ limit: 8, offset: 8 })
    expect(secondPage.items).toHaveLength(8)
    expect(secondPage.hasMore).toBe(true)

    const failedOnly = listSandboxes({ status: 'failed' })
    expect(failedOnly.total).toBe(2)
    expect(failedOnly.items.every((item) => item.status === 'failed')).toBe(true)

    const searchResult = listSandboxes({ q: 'billing-webhook' })
    expect(searchResult.total).toBe(1)
    expect(searchResult.items[0]?.name).toBe('billing-webhook-preview')
  })

  it('creates, reads, updates, downloads kubeconfig, and deletes a sandbox', () => {
    const created = createSandbox({
      name: 'demo-cluster-test',
      owner: 'vladislav',
      description: 'Verification sandbox',
      labels: { team: 'platform' },
    })

    expect(created.id).toMatch(/^sbx-/)
    expect(created.token).toContain('kubeconfig-u-')
    expect(created.kubeconfig).toContain('apiVersion: v1')
    expect(created.labels.team).toBe('platform')

    const fetched = getSandboxById(created.id)
    expect(fetched).not.toBeNull()
    expect((fetched as unknown as Record<string, unknown>).token).toBeUndefined()
    expect((fetched as unknown as Record<string, unknown>).kubeconfig).toBeUndefined()

    const updated = updateSandbox(created.id, {
      name: 'demo-cluster-updated',
      status: 'updating',
      labels: { team: 'devops', tier: 'canary' },
    })
    expect(updated?.name).toBe('demo-cluster-updated')
    expect(updated?.status).toBe('updating')
    expect(updated?.transitioning).toBe('yes')
    expect(updated?.labels.tier).toBe('canary')

    const kubeconfig = getSandboxKubeconfig(created.id)
    expect(kubeconfig?.filename).toContain('.kubeconfig.yaml')
    expect(kubeconfig?.content).toContain(created.namespace)

    expect(deleteSandbox(created.id)).toBe(true)
    expect(getSandboxById(created.id)).toBeNull()
  })
})
