import { createError, defineEventHandler, getQuery, getRouterParam, setResponseHeader } from 'h3'
import { getSandboxKubeconfig } from '../../../../utils/sandbox-store'

export default defineEventHandler((event) => {
  const id = getRouterParam(event, 'id')
  if (!id) {
    throw createError({ statusCode: 400, statusMessage: 'Sandbox ID is required' })
  }

  const result = getSandboxKubeconfig(id)
  if (!result) {
    throw createError({ statusCode: 404, statusMessage: 'Sandbox not found' })
  }

  const query = getQuery(event)
  if (query.format === 'json') {
    return result
  }

  setResponseHeader(event, 'Content-Type', 'application/yaml; charset=utf-8')
  setResponseHeader(event, 'Content-Disposition', `attachment; filename="${result.filename}"`)
  return result.content
})
