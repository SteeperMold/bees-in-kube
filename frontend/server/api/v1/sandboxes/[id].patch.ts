import { createError, defineEventHandler, getRouterParam, readBody } from 'h3'
import { updateSandbox, type SandboxUpdatePayload } from '../../../utils/sandbox-store'

const delay = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

export default defineEventHandler(async (event) => {
  if (process.env.NODE_ENV !== 'test') {
    await delay(180)
  }

  const id = getRouterParam(event, 'id')
  if (!id) {
    throw createError({ statusCode: 400, statusMessage: 'Sandbox ID is required' })
  }

  const body = await readBody<SandboxUpdatePayload>(event).catch(() => null)
  if (!body) {
    throw createError({ statusCode: 400, statusMessage: 'Invalid request body' })
  }

  const updated = updateSandbox(id, body)
  if (!updated) {
    throw createError({ statusCode: 404, statusMessage: 'Sandbox not found' })
  }

  return updated
})
