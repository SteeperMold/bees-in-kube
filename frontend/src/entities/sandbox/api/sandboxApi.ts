import { apiFetch } from '@shared/api'
import type {
  RancherHealthResponse,
  SandboxCreatePayload,
  SandboxCreateResponse,
  SandboxItem,
  SandboxKubeconfigPayload,
  SandboxListParams,
  SandboxListResponse,
  SandboxUpdatePayload,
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
      sortBy: params.sortBy,
      sortOrder: params.sortOrder,
      offset: params.offset,
      limit: params.limit,
    },
    signal,
  })
}

export function fetchSandboxById(id: string, signal?: AbortSignal): Promise<SandboxItem> {
  return apiFetch<SandboxItem>(`/sandboxes/${encodeURIComponent(id)}`, { signal })
}

export function createSandboxRequest(
  payload: SandboxCreatePayload,
): Promise<SandboxCreateResponse> {
  return apiFetch<SandboxCreateResponse>('/sandboxes', {
    method: 'POST',
    body: payload,
  })
}

export function updateSandboxRequest(
  id: string,
  payload: SandboxUpdatePayload,
): Promise<SandboxItem> {
  return apiFetch<SandboxItem>(`/sandboxes/${encodeURIComponent(id)}`, {
    method: 'PATCH',
    body: payload,
  })
}

export function deleteSandboxRequest(id: string): Promise<{ deleted: boolean; id: string }> {
  return apiFetch<{ deleted: boolean; id: string }>(`/sandboxes/${encodeURIComponent(id)}`, {
    method: 'DELETE',
  })
}

export function fetchSandboxKubeconfig(id: string): Promise<SandboxKubeconfigPayload> {
  return apiFetch<SandboxKubeconfigPayload>(`/sandboxes/${encodeURIComponent(id)}/kubeconfig`, {
    query: { format: 'json' },
  })
}

export function fetchSystemHealth(): Promise<SystemHealthResponse> {
  return apiFetch<SystemHealthResponse>('/health')
}

export function fetchRancherHealth(): Promise<RancherHealthResponse> {
  return apiFetch<RancherHealthResponse>('/rancher/health')
}
