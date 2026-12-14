import { apiFetch } from '@shared/api'
import type {
  RancherHealthResponse,
  KubeconfigResponse,
  SandboxCreatePayload,
  SandboxCreateResponse,
  SandboxItem,
  SandboxListParams,
  SandboxListResponse,
  SystemHealthResponse,
} from '../model/types'

export function fetchSandboxes(
  params: SandboxListParams = {},
  signal?: AbortSignal,
): Promise<SandboxListResponse> {
  return apiFetch<SandboxListResponse>('/sandboxes', {
    query: {
      q: params.q,
      status: params.status,
      sort_by: params.sortBy,
      sort_order: params.sortOrder,
      offset: params.offset,
      limit: params.limit,
    },
    signal,
  })
}

export function fetchSandboxById(id: string, signal?: AbortSignal): Promise<SandboxItem> {
  return apiFetch<SandboxItem>(`/sandboxes/${encodeURIComponent(id)}`, { signal })
}

export function fetchSandboxKubeconfig(id: string): Promise<KubeconfigResponse> {
  return apiFetch<KubeconfigResponse>(`/sandboxes/${encodeURIComponent(id)}/kubeconfig`)
}

export function createSandboxRequest(
  payload: SandboxCreatePayload,
): Promise<SandboxCreateResponse> {
  return apiFetch<SandboxCreateResponse>('/sandboxes', {
    method: 'POST',
    body: payload,
  })
}

export function deleteSandboxRequest(id: string): Promise<undefined> {
  return apiFetch<undefined>(`/sandboxes/${encodeURIComponent(id)}`, {
    method: 'DELETE',
  })
}

export function fetchSystemHealth(): Promise<SystemHealthResponse> {
  return apiFetch<SystemHealthResponse>('/health')
}

export function fetchRancherHealth(): Promise<RancherHealthResponse> {
  return apiFetch<RancherHealthResponse>('/rancher/health')
}
