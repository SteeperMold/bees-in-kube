import { defineEventHandler } from 'h3'

export default defineEventHandler(() => {
  return {
    status: 'connected',
    rancher: 'available',
    cluster: 'local',
  }
})
