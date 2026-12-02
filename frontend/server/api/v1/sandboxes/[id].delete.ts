import { createError, defineEventHandler, getRouterParam } from 'h3'
import { deleteSandbox } from '../../../utils/sandbox-store'

const delay = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

export default defineEventHandler(async (event) => {
  if (process.env.NODE_ENV !== 'test') {
    await delay(180)
  }

  const id = getRouterParam(event, 'id')
  if (!id) {
    throw createError({ statusCode: 400, statusMessage: 'Sandbox ID is required' })
  }

  const deleted = deleteSandbox(id)
  if (!deleted) {
    throw createError({ statusCode: 404, statusMessage: 'Sandbox not found' })
  }

  return { deleted: true, id }
})
