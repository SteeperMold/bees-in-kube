export type UserRole = 'user' | 'admin'

export interface SessionUser {
  id: string
  email: string
  name: string
  role: UserRole
}

export interface AuthSession {
  user: SessionUser
  accessToken: string
  refreshToken: string
}
