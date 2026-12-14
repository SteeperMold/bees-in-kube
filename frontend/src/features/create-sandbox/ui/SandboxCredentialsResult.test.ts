import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import type { SandboxCreateResponse } from '@entities/sandbox'
import SandboxCredentialsResult from './SandboxCredentialsResult.vue'

const sampleCreated: SandboxCreateResponse = {
  id: 'sbx-a1b2c3',
  name: 'demo-sandbox',
  owner: 'vladislav',
  description: 'Test sandbox',
  status: 'ready',
  namespace: 'sandbox-a1b2c3',
  endpoint: 'https://localhost:8443/k8s/clusters/local',
  created_at: '2026-12-01T15:00:00.000Z',
  kubeconfig: 'apiVersion: v1\nkind: Config\n',
}

describe('SandboxCredentialsResult', () => {
  it('shows connection details and offers kubeconfig download', () => {
    const wrapper = mount(SandboxCredentialsResult, {
      props: { sandbox: sampleCreated },
    })

    expect(wrapper.text()).toContain(sampleCreated.namespace)
    expect(wrapper.text()).toContain(sampleCreated.endpoint)
    expect(wrapper.text()).toContain('Скачать kubeconfig')
    expect(wrapper.text()).toContain('kubectl -n sandbox-a1b2c3 create deployment')
  })
})
