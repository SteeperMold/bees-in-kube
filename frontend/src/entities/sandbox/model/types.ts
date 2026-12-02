export type SandboxStatus = 'ready' | 'provisioning' | 'updating' | 'removing' | 'failed'
export type TransitioningState = 'yes' | 'no' | 'error'
export type SandboxSortField = 'createdAt' | 'name' | 'status'
export type SortOrder = 'asc' | 'desc'

export interface SandboxResources {
  cpuLimit: string
  memoryLimit: string
  podsCount: number
  deploymentsCount: number
}

export interface SandboxItem {
  id: string
  name: string
  namespace: string
  projectId: string
  clusterId: string
  username: string
  role: string
  status: SandboxStatus
  transitioning: TransitioningState
  endpoint: string
  owner: string
  description: string
  labels: Record<string, string>
  resources: SandboxResources
  createdAt: string
  updatedAt: string
}

export interface SandboxCreateResponse extends SandboxItem {
  token: string
  kubeconfig: string
}

export interface SandboxListParams {
  q?: string
  status?: SandboxStatus | 'all'
  sortBy?: SandboxSortField
  sortOrder?: SortOrder
  offset?: number
  limit?: number
}

export interface SandboxListResponse {
  items: SandboxItem[]
  total: number
  offset: number
  limit: number
  hasMore: boolean
  countsByStatus: Record<SandboxStatus, number>
}

export interface SandboxCreatePayload {
  name?: string
  owner?: string
  description?: string
  labels?: Record<string, string>
}

export interface SandboxUpdatePayload {
  name?: string
  owner?: string
  description?: string
  labels?: Record<string, string>
  status?: SandboxStatus
}

export interface SandboxKubeconfigPayload {
  filename: string
  content: string
}

export interface SystemHealthResponse {
  status: string
  mode?: string
  timestamp?: string
}

export interface RancherHealthResponse {
  status: string
  rancher: string
  cluster?: string
}
