import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { clearSession } from '@shared/session'
import AuthModal from './AuthModal.vue'

describe('AuthModal', () => {
  afterEach(() => {
    clearSession()
    vi.restoreAllMocks()
  })

  it('logs in and stores the returned session', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          user: {
            id: 'user-1',
            email: 'alice@example.com',
            name: 'Alice',
            role: 'user',
          },
          accessToken: 'access-token',
          refreshToken: 'refresh-token',
        }),
        { status: 200 },
      ),
    )

    const wrapper = mount(AuthModal, {
      props: { open: true },
      global: {
        stubs: {
          Teleport: true,
        },
      },
    })

    await wrapper.find('input[type="email"]').setValue('alice@example.com')
    await wrapper.find('input[type="password"]').setValue('StrongPassword123')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(fetchSpy).toHaveBeenCalledTimes(1)
    expect(String(fetchSpy.mock.calls[0]?.[0])).toContain('/api/v1/auth/login')
    expect(wrapper.emitted('close')).toHaveLength(1)
    expect(window.localStorage.getItem('bees-in-kube.session')).toContain('access-token')
  })
})
