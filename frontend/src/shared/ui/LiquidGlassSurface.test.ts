import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import LiquidGlassSurface from './LiquidGlassSurface.vue'

describe('LiquidGlassSurface', () => {
  it('applies translucent glass bar material for floating navigation', () => {
    const wrapper = mount(LiquidGlassSurface, {
      props: {
        variant: 'bar',
        rounded: 'full',
      },
      slots: {
        default: '<span>Navigation</span>',
      },
    })

    expect(wrapper.text()).toContain('Navigation')
    expect(wrapper.classes()).toContain('ios-glass-bar')
    expect(wrapper.classes()).toContain('rounded-full')
  })

  it('applies clean grouped surface for primary content', () => {
    const wrapper = mount(LiquidGlassSurface, {
      props: {
        variant: 'grouped',
      },
      slots: {
        default: '<span>Content</span>',
      },
    })

    expect(wrapper.classes()).toContain('ios-grouped')
  })
})
