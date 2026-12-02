import { defineEventHandler, getQuery } from 'h3'
import {
  listSandboxes,
  type SandboxSortField,
  type SandboxStatus,
  type SortOrder,
} from '../../../utils/sandbox-store'

const delay = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

export default defineEventHandler(async (event) => {
  if (process.env.NODE_ENV !== 'test') {
    await delay(180)
  }

  const query = getQuery(event)
  return listSandboxes({
    q: typeof query.q === 'string' ? query.q : undefined,
    status: typeof query.status === 'string' ? (query.status as SandboxStatus | 'all') : 'all',
    sortBy: typeof query.sortBy === 'string' ? (query.sortBy as SandboxSortField) : 'createdAt',
    sortOrder: typeof query.sortOrder === 'string' ? (query.sortOrder as SortOrder) : 'desc',
    offset: query.offset ? Number(query.offset) : 0,
    limit: query.limit ? Number(query.limit) : 9,
  })
})
