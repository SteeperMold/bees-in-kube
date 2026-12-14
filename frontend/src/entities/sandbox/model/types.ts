export type SandboxStatus = 'ready' | 'provisioning' | 'removing' | 'failed'
export type SandboxSortField = 'created_at' | 'name' | 'status'
export type SortOrder = 'asc' | 'desc'

export interface SandboxItem {
  id: string
  name: string
  owner: string
  description: string | null
  status: SandboxStatus
  namespace: string
  endpoint: string
  created_at: string
}

export interface SandboxCreateResponse extends SandboxItem {
  kubeconfig: string
}

export interface KubeconfigResponse {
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
  has_more: boolean
  counts_by_status: Record<SandboxStatus, number>
}

export interface SandboxCreatePayload {
  name: string
  owner?: string
  description?: string
}

export interface SystemHealthResponse {
  status: string
}

export interface RancherHealthResponse {
  status: string
  rancher: string
}
