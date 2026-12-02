import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { SandboxesPage } from '@pages/sandboxes'

const mockSandbox = {
  id: 'sbx-test1',
  name: 'checkout-preview',
  namespace: 'sandbox-test1',
  projectId: 'local:p-test1',
  clusterId: 'local',
  username: 'sandbox-test1',
  role: 'project-member',
  status: 'ready',
  transitioning: 'no',
  endpoint: 'https://localhost:8443/k8s/clusters/local',
  owner: 'alex.morozov',
  description: 'Checkout preview environment',
  labels: { env: 'staging' },
  resources: { cpuLimit: '2000m', memoryLimit: '4Gi', podsCount: 4, deploymentsCount: 2 },
  createdAt: '2026-12-01T14:00:00.000Z',
  updatedAt: '2026-12-01T14:00:00.000Z',
}

describe('SandboxesPage', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('loads health status and sandbox list on mount', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation((input) => {
      const url = String(input)
      if (url.endsWith('/api/v1/health')) {
        return Promise.resolve(new Response(JSON.stringify({ status: 'ok' }), { status: 200 }))
      }
      if (url.endsWith('/api/v1/rancher/health')) {
        return Promise.resolve(
          new Response(JSON.stringify({ status: 'connected', rancher: 'available' }), {
            status: 200,
          }),
        )
      }
      return Promise.resolve(
        new Response(
          JSON.stringify({
            items: [mockSandbox],
            total: 1,
            offset: 0,
            limit: 9,
            hasMore: false,
            countsByStatus: {
              ready: 1,
              provisioning: 0,
              updating: 0,
              removing: 0,
              failed: 0,
            },
          }),
          { status: 200 },
        ),
      )
    })

    const wrapper = mount(SandboxesPage, {
      global: {
        stubs: {
          NuxtLink: {
            template: '<a><slot /></a>',
          },
          Teleport: true,
        },
      },
    })

    await flushPromises()

    expect(wrapper.text()).toContain('Bees in Kube')
    expect(wrapper.text()).toContain('checkout-preview')
    expect(wrapper.find('[aria-label="API online"]').exists()).toBe(true)
    expect(wrapper.find('[aria-label="Rancher connected"]').exists()).toBe(true)
  })
})
