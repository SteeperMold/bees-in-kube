import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import type { SandboxCreateResponse } from '@entities/sandbox'
import SandboxCredentialsResult from './SandboxCredentialsResult.vue'

const sampleCreated: SandboxCreateResponse = {
  id: 'sbx-a1b2c3',
  name: 'demo-sandbox',
  namespace: 'sandbox-a1b2c3',
  projectId: 'local:p-a1b2c3',
  clusterId: 'local',
  username: 'sandbox-a1b2c3',
  role: 'project-member',
  status: 'ready',
  transitioning: 'no',
  endpoint: 'https://localhost:8443/k8s/clusters/local',
  owner: 'vladislav',
  description: 'Test sandbox',
  labels: { 'bees-in-kube/sandbox-id': 'sbx-a1b2c3' },
  resources: { cpuLimit: '2000m', memoryLimit: '4Gi', podsCount: 0, deploymentsCount: 0 },
  createdAt: '2026-12-01T15:00:00.000Z',
  updatedAt: '2026-12-01T15:00:00.000Z',
  token: 'kubeconfig-u-a1b2c3:secret123',
  kubeconfig: 'apiVersion: v1\nkind: Config\n',
}

describe('SandboxCredentialsResult', () => {
  it('masks one-time token initially and reveals it on toggle', async () => {
    const wrapper = mount(SandboxCredentialsResult, {
      props: { sandbox: sampleCreated },
    })

    expect(wrapper.text()).toContain(sampleCreated.namespace)
    expect(wrapper.text()).toContain(sampleCreated.endpoint)
    expect(wrapper.text()).not.toContain(sampleCreated.token)

    const toggleButton = wrapper.findAll('button').find((btn) => btn.text().includes('Показать'))
    expect(toggleButton).toBeDefined()
    await toggleButton!.trigger('click')

    expect(wrapper.text()).toContain(sampleCreated.token)
    expect(wrapper.text()).toContain('kubectl -n sandbox-a1b2c3 create deployment')
  })
})
