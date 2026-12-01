import { defineEventHandler } from 'h3'

export default defineEventHandler(() => {
  return {
    status: 'ok',
    mode: 'mock',
    timestamp: new Date().toISOString(),
  }
})
