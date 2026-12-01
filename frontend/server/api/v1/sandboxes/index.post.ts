import { defineEventHandler, readBody, setResponseStatus } from 'h3'
import { createSandbox, type SandboxCreatePayload } from '../../../utils/sandbox-store'

const delay = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

export default defineEventHandler(async (event) => {
  if (process.env.NODE_ENV !== 'test') {
    await delay(260)
  }

  const body = (await readBody<SandboxCreatePayload>(event).catch(() => ({}))) ?? {}
  const created = createSandbox(body)
  setResponseStatus(event, 201)
  return created
})
