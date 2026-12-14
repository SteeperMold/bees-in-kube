import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import KubeconfigDownloadButton from './KubeconfigDownloadButton.vue'

const { downloadTextFile } = vi.hoisted(() => ({ downloadTextFile: vi.fn() }))

vi.mock('@shared/lib', () => ({
  downloadTextFile,
}))

describe('KubeconfigDownloadButton', () => {
  afterEach(() => {
    vi.restoreAllMocks()
    downloadTextFile.mockReset()
  })

  it('downloads a newly requested kubeconfig for an authenticated user', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ kubeconfig: 'apiVersion: v1\nkind: Config\n' }), {
        status: 200,
      }),
    )
    const wrapper = mount(KubeconfigDownloadButton, {
      props: {
        sandboxId: 'sb-1',
        namespace: 'sandbox-1',
        canDownload: true,
      },
    })

    await wrapper.get('button').trigger('click')
    await flushPromises()

    expect(String(fetchSpy.mock.calls[0]?.[0])).toContain('/api/v1/sandboxes/sb-1/kubeconfig')
    expect(downloadTextFile).toHaveBeenCalledWith(
      'sandbox-1.kubeconfig.yaml',
      'apiVersion: v1\nkind: Config\n',
    )
  })

  it('does not render for an anonymous user', () => {
    const wrapper = mount(KubeconfigDownloadButton, {
      props: {
        sandboxId: 'sb-1',
        namespace: 'sandbox-1',
        canDownload: false,
      },
    })

    expect(wrapper.find('button').exists()).toBe(false)
  })
})
