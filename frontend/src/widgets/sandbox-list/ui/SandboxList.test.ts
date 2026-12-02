import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import type { SandboxItem } from '@entities/sandbox'
import SandboxList from './SandboxList.vue'

const sampleSandbox: SandboxItem = {
  id: 'sbx-1001',
  name: 'billing-preview',
  namespace: 'sandbox-1001',
  projectId: 'local:p-1001',
  clusterId: 'local',
  username: 'sandbox-1001',
  role: 'project-member',
  status: 'ready',
  transitioning: 'no',
  endpoint: 'https://localhost:8443/k8s/clusters/local',
  owner: 'alex.morozov',
  description: 'Sandbox description',
  labels: { env: 'staging' },
  resources: { cpuLimit: '2000m', memoryLimit: '4Gi', podsCount: 3, deploymentsCount: 1 },
  createdAt: '2026-12-01T14:00:00.000Z',
  updatedAt: '2026-12-01T14:00:00.000Z',
}

describe('SandboxList', () => {
  it('renders sandboxes and emits loadMore when hasMore is true', async () => {
    const wrapper = mount(SandboxList, {
      props: {
        items: [sampleSandbox],
        isLoading: false,
        isLoadingMore: false,
        hasMore: true,
        errorMessage: '',
        hasActiveFilters: false,
      },
    })

    expect(wrapper.text()).toContain('billing-preview')
    expect(wrapper.text()).toContain('sandbox-1001')

    const loadMoreBtn = wrapper
      .findAll('button')
      .find((btn) => btn.text().includes('Загрузить ещё'))
    expect(loadMoreBtn).toBeDefined()
    await loadMoreBtn!.trigger('click')
    expect(wrapper.emitted('loadMore')).toHaveLength(1)
  })

  it('renders empty state with resetFilters action when filters are active', async () => {
    const wrapper = mount(SandboxList, {
      props: {
        items: [],
        isLoading: false,
        isLoadingMore: false,
        hasMore: false,
        errorMessage: '',
        hasActiveFilters: true,
      },
    })

    expect(wrapper.text()).toContain('Ничего не найдено')
    const resetBtn = wrapper.findAll('button').find((btn) => btn.text().includes('Сбросить'))
    expect(resetBtn).toBeDefined()
    await resetBtn!.trigger('click')
    expect(wrapper.emitted('resetFilters')).toHaveLength(1)
  })
})
