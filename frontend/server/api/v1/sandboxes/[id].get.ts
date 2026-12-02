import { createError, defineEventHandler, getRouterParam } from 'h3'
import { getSandboxById } from '../../../utils/sandbox-store'

export default defineEventHandler((event) => {
  const id = getRouterParam(event, 'id')
  if (!id) {
    throw createError({ statusCode: 400, statusMessage: 'Sandbox ID is required' })
  }

  const sandbox = getSandboxById(id)
  if (!sandbox) {
    throw createError({ statusCode: 404, statusMessage: 'Sandbox not found' })
  }

  return sandbox
})
