import { describe, expect, it, vi } from 'vitest'
import { debounce } from './debounce'
import { formatDateTime, formatRelativeTime } from './format'

describe('shared/lib', () => {
  it('debounces rapid calls and runs only the last one', () => {
    vi.useFakeTimers()
    const spy = vi.fn()
    const fn = debounce(spy, 200)

    fn('a')
    fn('ab')
    fn('abc')
    expect(spy).not.toHaveBeenCalled()

    vi.advanceTimersByTime(200)
    expect(spy).toHaveBeenCalledTimes(1)
    expect(spy).toHaveBeenCalledWith('abc')
    vi.useRealTimers()
  })

  it('formats valid ISO dates and falls back gracefully on invalid strings', () => {
    expect(formatDateTime('invalid-date')).toBe('invalid-date')
    expect(formatDateTime('2026-12-01T12:00:00.000Z').length).toBeGreaterThan(6)
    expect(formatRelativeTime(new Date(Date.now() - 3600_000).toISOString())).toContain('ч')
  })
})
