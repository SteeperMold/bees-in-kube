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

interface StoredSandbox extends SandboxItem {
  kubeconfig: string
}

const DEFAULT_ENDPOINT = 'https://localhost:8443/k8s/clusters/local'

function buildKubeconfig(id: string, namespace: string, username: string, token: string): string {
  return [
    'apiVersion: v1',
    'kind: Config',
    'clusters:',
    '- name: local',
    '  cluster:',
    `    server: ${DEFAULT_ENDPOINT}`,
    '    insecure-skip-tls-verify: true',
    'contexts:',
    `- name: ${namespace}`,
    '  context:',
    '    cluster: local',
    `    user: ${username}`,
    `    namespace: ${namespace}`,
    `current-context: ${namespace}`,
    'users:',
    `- name: ${username}`,
    '  user:',
    `    token: ${token}`,
    '',
  ].join('\n')
}

function generateId(seedIndex?: number): string {
  if (typeof seedIndex === 'number') {
    const hex = (0xa100 + seedIndex * 73).toString(16).slice(0, 6)
    return `sbx-${hex}`
  }
  const randomPart = Math.random().toString(16).slice(2, 8)
  return `sbx-${randomPart}`
}

function generateToken(id: string): string {
  const randomSuffix = Math.random().toString(36).slice(2, 14)
  return `kubeconfig-u-${id.replace('sbx-', '')}:${randomSuffix}`
}

function buildSeedSandboxes(): StoredSandbox[] {
  const specs: Array<{
    name: string
    owner: string
    status: SandboxStatus
    description: string
    env: string
    cpu: string
    mem: string
    pods: number
    deployments: number
    hoursAgo: number
  }> = [
    {
      name: 'billing-webhook-preview',
      owner: 'alex.morozov',
      status: 'ready',
      description: 'Изолированное окружение для проверки webhook-интеграций платёжного шлюза.',
      env: 'staging',
      cpu: '2000m',
      mem: '4Gi',
      pods: 5,
      deployments: 2,
      hoursAgo: 1,
    },
    {
      name: 'ingress-tls-lab',
      owner: 'elena.kuznetsova',
      status: 'ready',
      description: 'Тестирование cert-manager и маршрутизации трафика через ingress-nginx.',
      env: 'qa',
      cpu: '1500m',
      mem: '2Gi',
      pods: 3,
      deployments: 1,
      hoursAgo: 2,
    },
    {
      name: 'ml-inference-canary',
      owner: 'dmitry.volkov',
      status: 'provisioning',
      description: 'Канареечная выкладка сервиса инференса с ограничением RBAC по namespace.',
      env: 'experiment',
      cpu: '4000m',
      mem: '8Gi',
      pods: 1,
      deployments: 1,
      hoursAgo: 3,
    },
    {
      name: 'auth-oidc-sandbox',
      owner: 'marina.sokolova',
      status: 'ready',
      description: 'Песочница для отладки OIDC-провайдера и политики сетевого доступа.',
      env: 'dev',
      cpu: '1000m',
      mem: '2Gi',
      pods: 4,
      deployments: 2,
      hoursAgo: 5,
    },
    {
      name: 'kafka-consumer-debug',
      owner: 'igor.stepanov',
      status: 'updating',
      description: 'Проверка ребалансировки консьюмеров при обновлении конфигурации deployment.',
      env: 'dev',
      cpu: '2000m',
      mem: '4Gi',
      pods: 6,
      deployments: 3,
      hoursAgo: 7,
    },
    {
      name: 'redis-sentinel-smoke',
      owner: 'olga.nikitina',
      status: 'ready',
      description: 'Smoke-проверка отказоустойчивого кэша перед релизом v2.4.',
      env: 'qa',
      cpu: '1000m',
      mem: '1Gi',
      pods: 3,
      deployments: 1,
      hoursAgo: 9,
    },
    {
      name: 'grpc-gateway-load',
      owner: 'sergey.ivanov',
      status: 'failed',
      description: 'Нагрузочный стенд для gRPC-шлюза; зафиксирован сбой при инициализации квот.',
      env: 'perf',
      cpu: '2000m',
      mem: '4Gi',
      pods: 0,
      deployments: 0,
      hoursAgo: 12,
    },
    {
      name: 'otel-collector-poc',
      owner: 'anna.lebedeva',
      status: 'ready',
      description: 'Сбор трассировок и метрик OpenTelemetry в изолированном проекте Rancher.',
      env: 'observability',
      cpu: '1500m',
      mem: '3Gi',
      pods: 4,
      deployments: 2,
      hoursAgo: 15,
    },
    {
      name: 'legacy-cronjob-audit',
      owner: 'pavel.orlov',
      status: 'removing',
      description: 'Временный стенд аудита фоновых CronJob, поставлен в очередь на удаление.',
      env: 'qa',
      cpu: '500m',
      mem: '1Gi',
      pods: 1,
      deployments: 0,
      hoursAgo: 18,
    },
    {
      name: 'search-index-rebalance',
      owner: 'victor.pavlov',
      status: 'ready',
      description: 'Экспериментальная шардированная конфигурация поискового индекса.',
      env: 'staging',
      cpu: '4000m',
      mem: '8Gi',
      pods: 7,
      deployments: 3,
      hoursAgo: 21,
    },
    {
      name: 'checkout-e2e-runner',
      owner: 'alex.morozov',
      status: 'ready',
      description: 'Стенд для автоматических e2e-сценариев корзины и расчёта доставки.',
      env: 'ci',
      cpu: '2000m',
      mem: '4Gi',
      pods: 5,
      deployments: 2,
      hoursAgo: 25,
    },
    {
      name: 'rbac-policy-verify',
      owner: 'elena.kuznetsova',
      status: 'ready',
      description: 'Верификация роли project-member и изоляции ресурсов кластера local.',
      env: 'security',
      cpu: '500m',
      mem: '512Mi',
      pods: 2,
      deployments: 1,
      hoursAgo: 28,
    },
    {
      name: 'helm-chart-review-412',
      owner: 'dmitry.volkov',
      status: 'ready',
      description: 'Ревью Helm-чарта микросервиса уведомлений из PR #412.',
      env: 'ci',
      cpu: '1000m',
      mem: '2Gi',
      pods: 3,
      deployments: 1,
      hoursAgo: 32,
    },
    {
      name: 'websocket-fanout-test',
      owner: 'marina.sokolova',
      status: 'provisioning',
      description: 'Проверка горизонтального масштабирования WebSocket-воркеров.',
      env: 'perf',
      cpu: '3000m',
      mem: '6Gi',
      pods: 2,
      deployments: 1,
      hoursAgo: 36,
    },
    {
      name: 'postgres-migration-dryrun',
      owner: 'igor.stepanov',
      status: 'ready',
      description: 'Пробный прогон миграций схемы БД перед выкаткой в production.',
      env: 'staging',
      cpu: '2000m',
      mem: '4Gi',
      pods: 2,
      deployments: 1,
      hoursAgo: 40,
    },
    {
      name: 'frontend-ssr-edge',
      owner: 'olga.nikitina',
      status: 'ready',
      description: 'Тестирование Nitro SSR-рендеринга за reverse proxy nginx.',
      env: 'dev',
      cpu: '1000m',
      mem: '2Gi',
      pods: 2,
      deployments: 1,
      hoursAgo: 45,
    },
    {
      name: 'envoy-ratelimit-check',
      owner: 'sergey.ivanov',
      status: 'updating',
      description: 'Тюнинг лимитов запросов и circuit breaker в Envoy.',
      env: 'qa',
      cpu: '1500m',
      mem: '2Gi',
      pods: 3,
      deployments: 2,
      hoursAgo: 50,
    },
    {
      name: 'prometheus-alert-sim',
      owner: 'anna.lebedeva',
      status: 'ready',
      description: 'Симуляция алертов и маршрутизации Alertmanager в Slack.',
      env: 'observability',
      cpu: '1000m',
      mem: '2Gi',
      pods: 4,
      deployments: 2,
      hoursAgo: 56,
    },
    {
      name: 'vault-agent-sidecar',
      owner: 'pavel.orlov',
      status: 'failed',
      description: 'Отладка инъекции секретов через sidecar-контейнер.',
      env: 'security',
      cpu: '1000m',
      mem: '1Gi',
      pods: 0,
      deployments: 1,
      hoursAgo: 62,
    },
    {
      name: 'catalog-graphql-federation',
      owner: 'victor.pavlov',
      status: 'ready',
      description: 'Проверка федерации подграфов каталога и инвентаря.',
      env: 'dev',
      cpu: '2000m',
      mem: '4Gi',
      pods: 5,
      deployments: 3,
      hoursAgo: 68,
    },
    {
      name: 'pdf-renderer-worker',
      owner: 'alex.morozov',
      status: 'ready',
      description: 'Изолированный воркер генерации отчётов с ограничением памяти.',
      env: 'qa',
      cpu: '1000m',
      mem: '2Gi',
      pods: 2,
      deployments: 1,
      hoursAgo: 74,
    },
    {
      name: 'canary-rollback-drill',
      owner: 'elena.kuznetsova',
      status: 'ready',
      description: 'Учебный прогон отката релиза при деградации latency p99.',
      env: 'staging',
      cpu: '2000m',
      mem: '4Gi',
      pods: 4,
      deployments: 2,
      hoursAgo: 80,
    },
    {
      name: 'minio-object-lifecycle',
      owner: 'dmitry.volkov',
      status: 'removing',
      description: 'Проверка правил TTL объектов в тестовом S3-совместимом хранилище.',
      env: 'dev',
      cpu: '1000m',
      mem: '2Gi',
      pods: 1,
      deployments: 1,
      hoursAgo: 88,
    },
    {
      name: 'kube-dns-latency-probe',
      owner: 'marina.sokolova',
      status: 'ready',
      description: 'Замеры времени разрешения имён CoreDNS внутри namespace.',
      env: 'perf',
      cpu: '500m',
      mem: '1Gi',
      pods: 2,
      deployments: 1,
      hoursAgo: 96,
    },
  ]

  const baseTimestamp = new Date('2026-12-01T15:00:00.000Z').getTime()

  return specs.map((spec, index) => {
    const id = generateId(index + 1)
    const namespace = `sandbox-${id.replace('sbx-', '')}`
    const username = namespace
    const createdDate = new Date(baseTimestamp - spec.hoursAgo * 3600 * 1000).toISOString()
    const updatedDate = new Date(
      baseTimestamp - Math.max(0, spec.hoursAgo - 0.5) * 3600 * 1000,
    ).toISOString()
    const transitioning: TransitioningState =
      spec.status === 'failed'
        ? 'error'
        : spec.status === 'provisioning' || spec.status === 'updating' || spec.status === 'removing'
          ? 'yes'
          : 'no'

    const token = generateToken(id)

    return {
      id,
      name: spec.name,
      namespace,
      projectId: `local:p-${id.replace('sbx-', '')}`,
      clusterId: 'local',
      username,
      role: 'project-member',
      status: spec.status,
      transitioning,
      endpoint: DEFAULT_ENDPOINT,
      owner: spec.owner,
      description: spec.description,
      labels: {
        'bees-in-kube/sandbox-id': id,
        'bees-in-kube/created-at': createdDate,
        'bees-in-kube/owner': spec.owner,
        env: spec.env,
      },
      resources: {
        cpuLimit: spec.cpu,
        memoryLimit: spec.mem,
        podsCount: spec.pods,
        deploymentsCount: spec.deployments,
      },
      createdAt: createdDate,
      updatedAt: updatedDate,
      kubeconfig: buildKubeconfig(id, namespace, username, token),
    }
  })
}

let store: StoredSandbox[] = buildSeedSandboxes()

function toPublicSandbox(item: StoredSandbox): SandboxItem {
  const { kubeconfig: _kubeconfig, ...publicFields } = item
  return {
    ...publicFields,
    labels: { ...publicFields.labels },
    resources: { ...publicFields.resources },
  }
}

export function resetSandboxStore(): void {
  store = buildSeedSandboxes()
}

export function listSandboxes(params: SandboxListParams = {}): SandboxListResponse {
  const query = (params.q ?? '').trim().toLowerCase()
  const statusFilter = params.status ?? 'all'
  const sortBy = params.sortBy ?? 'createdAt'
  const sortOrder = params.sortOrder ?? 'desc'
  const offset = Math.max(0, Number(params.offset ?? 0) || 0)
  const limit = Math.min(50, Math.max(1, Number(params.limit ?? 9) || 9))

  const countsByStatus: Record<SandboxStatus, number> = {
    ready: 0,
    provisioning: 0,
    updating: 0,
    removing: 0,
    failed: 0,
  }

  for (const item of store) {
    countsByStatus[item.status] += 1
  }

  let filtered = store.filter((item) => {
    if (statusFilter !== 'all' && item.status !== statusFilter) {
      return false
    }
    if (!query) {
      return true
    }
    const labelText = Object.entries(item.labels)
      .map(([k, v]) => `${k}=${v}`)
      .join(' ')
      .toLowerCase()
    return (
      item.id.toLowerCase().includes(query) ||
      item.name.toLowerCase().includes(query) ||
      item.namespace.toLowerCase().includes(query) ||
      item.owner.toLowerCase().includes(query) ||
      item.description.toLowerCase().includes(query) ||
      labelText.includes(query)
    )
  })

  filtered = [...filtered].sort((a, b) => {
    let comparison: number
    if (sortBy === 'name') {
      comparison = a.name.localeCompare(b.name)
    } else if (sortBy === 'status') {
      comparison = a.status.localeCompare(b.status)
    } else {
      comparison = new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime()
    }
    return sortOrder === 'asc' ? comparison : -comparison
  })

  const total = filtered.length
  const sliced = filtered.slice(offset, offset + limit).map(toPublicSandbox)

  return {
    items: sliced,
    total,
    offset,
    limit,
    hasMore: offset + sliced.length < total,
    countsByStatus,
  }
}

export function getSandboxById(id: string): SandboxItem | null {
  const found = store.find((item) => item.id === id)
  return found ? toPublicSandbox(found) : null
}

export function createSandbox(payload: SandboxCreatePayload = {}): SandboxCreateResponse {
  const id = generateId()
  const suffix = id.replace('sbx-', '')
  const namespace = `sandbox-${suffix}`
  const username = namespace
  const now = new Date().toISOString()
  const owner = payload.owner?.trim() || 'portal-user'
  const name = payload.name?.trim() || `sandbox-${suffix}`
  const description =
    payload.description?.trim() ||
    'Изолированная Kubernetes-песочница в кластере local с ролью project-member.'
  const token = generateToken(id)
  const kubeconfig = buildKubeconfig(id, namespace, username, token)

  const created: StoredSandbox = {
    id,
    name,
    namespace,
    projectId: `local:p-${suffix}`,
    clusterId: 'local',
    username,
    role: 'project-member',
    status: 'ready',
    transitioning: 'no',
    endpoint: DEFAULT_ENDPOINT,
    owner,
    description,
    labels: {
      ...(payload.labels ?? {}),
      'bees-in-kube/sandbox-id': id,
      'bees-in-kube/created-at': now,
      'bees-in-kube/owner': owner,
    },
    resources: {
      cpuLimit: '2000m',
      memoryLimit: '4Gi',
      podsCount: 0,
      deploymentsCount: 0,
    },
    createdAt: now,
    updatedAt: now,
    kubeconfig,
  }

  store = [created, ...store]

  return {
    ...toPublicSandbox(created),
    token,
    kubeconfig,
  }
}

export function updateSandbox(id: string, payload: SandboxUpdatePayload): SandboxItem | null {
  const index = store.findIndex((item) => item.id === id)
  if (index === -1) {
    return null
  }

  const current = store[index]!
  const nextOwner =
    payload.owner !== undefined ? payload.owner.trim() || current.owner : current.owner
  const nextName = payload.name !== undefined ? payload.name.trim() || current.name : current.name
  const nextDescription =
    payload.description !== undefined ? payload.description.trim() : current.description
  const nextStatus = payload.status ?? current.status
  const nextTransitioning: TransitioningState =
    nextStatus === 'failed'
      ? 'error'
      : nextStatus === 'provisioning' || nextStatus === 'updating' || nextStatus === 'removing'
        ? 'yes'
        : 'no'

  const mergedLabels =
    payload.labels !== undefined
      ? {
          ...payload.labels,
          'bees-in-kube/sandbox-id': current.id,
          'bees-in-kube/created-at': current.createdAt,
          'bees-in-kube/owner': nextOwner,
        }
      : {
          ...current.labels,
          'bees-in-kube/owner': nextOwner,
        }

  const updated: StoredSandbox = {
    ...current,
    name: nextName,
    owner: nextOwner,
    description: nextDescription,
    status: nextStatus,
    transitioning: nextTransitioning,
    labels: mergedLabels,
    updatedAt: new Date().toISOString(),
  }

  store[index] = updated
  return toPublicSandbox(updated)
}

export function deleteSandbox(id: string): boolean {
  const initialLength = store.length
  store = store.filter((item) => item.id !== id)
  return store.length < initialLength
}

export function getSandboxKubeconfig(id: string): { filename: string; content: string } | null {
  const found = store.find((item) => item.id === id)
  if (!found) {
    return null
  }
  return {
    filename: `${found.namespace}.kubeconfig.yaml`,
    content: found.kubeconfig,
  }
}
