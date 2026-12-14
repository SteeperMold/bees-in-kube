import { apiFetch } from '@shared/api'
import type { AuthSession } from '@shared/session'

export interface LoginPayload {
  email: string
  password: string
}

export interface SignupPayload extends LoginPayload {
  name: string
}

export function loginRequest(payload: LoginPayload): Promise<AuthSession> {
  return apiFetch<AuthSession>('/auth/login', {
    method: 'POST',
    body: payload,
  })
}

export function signupRequest(payload: SignupPayload): Promise<AuthSession> {
  return apiFetch<AuthSession>('/auth/signup', {
    method: 'POST',
    body: payload,
  })
}
