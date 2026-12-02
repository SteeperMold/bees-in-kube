<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  fetchRancherHealth,
  fetchSandboxes,
  fetchSystemHealth,
  type SandboxCreateResponse,
  type SandboxItem,
  type SandboxSortField,
  type SandboxStatus,
  type SortOrder,
} from '@entities/sandbox'
import { DeleteSandboxModal } from '@features/delete-sandbox'
import { DEFAULT_PAGE_SIZE } from '@shared/config'
import { debounce } from '@shared/lib'
import { useToast } from '@shared/ui'
import { CreateSandboxModal } from '@widgets/create-sandbox-modal'
import { PortalHeader } from '@widgets/portal-header'
import { SandboxDetailsDrawer } from '@widgets/sandbox-details-drawer'
import { SandboxList } from '@widgets/sandbox-list'
import { SandboxToolbar } from '@widgets/sandbox-toolbar'

const { push } = useToast()

const items = ref<SandboxItem[]>([])
const totalFiltered = ref(0)
const hasMore = ref(false)
const countsByStatus = ref<Record<SandboxStatus, number>>({
  ready: 0,
  provisioning: 0,
  updating: 0,
  removing: 0,
  failed: 0,
})

const searchQuery = ref('')
const debouncedSearch = ref('')
const statusFilter = ref<SandboxStatus | 'all'>('all')
const sortValue = ref('createdAt:desc')

const isLoading = ref(true)
const isLoadingMore = ref(false)
const isRefreshing = ref(false)
const errorMessage = ref('')

const apiHealthy = ref<boolean | null>(null)
const rancherHealthy = ref<boolean | null>(null)

const isCreateOpen = ref(false)
const selectedSandbox = ref<SandboxItem | null>(null)
const deletingSandbox = ref<SandboxItem | null>(null)

let activeController: AbortController | null = null

const totalAll = computed(() =>
  Object.values(countsByStatus.value).reduce((acc, value) => acc + value, 0),
)

const hasActiveFilters = computed(
  () => debouncedSearch.value.trim().length > 0 || statusFilter.value !== 'all',
)

const parsedSort = computed(() => {
  const [field, order] = sortValue.value.split(':')
  return {
    sortBy: (field || 'createdAt') as SandboxSortField,
    sortOrder: (order || 'desc') as SortOrder,
  }
})

async function loadHealth() {
  try {
    const [system, rancher] = await Promise.all([fetchSystemHealth(), fetchRancherHealth()])
    apiHealthy.value = system.status === 'ok'
    rancherHealthy.value = rancher.status === 'connected'
  } catch {
    apiHealthy.value = false
    rancherHealthy.value = false
  }
}

async function loadSandboxes(mode: 'reset' | 'append' | 'refresh' = 'reset') {
  if (mode === 'append' && (isLoadingMore.value || !hasMore.value)) {
    return
  }

  activeController?.abort()
  const controller = new AbortController()
  activeController = controller

  if (mode === 'reset') {
    isLoading.value = true
    errorMessage.value = ''
  } else if (mode === 'append') {
    isLoadingMore.value = true
  } else {
    isRefreshing.value = true
    errorMessage.value = ''
  }

  const offset = mode === 'append' ? items.value.length : 0

  try {
    const response = await fetchSandboxes(
      {
        q: debouncedSearch.value.trim() || undefined,
        status: statusFilter.value,
        sortBy: parsedSort.value.sortBy,
        sortOrder: parsedSort.value.sortOrder,
        offset,
        limit: DEFAULT_PAGE_SIZE,
      },
      controller.signal,
    )

    if (mode === 'append') {
      const existingIds = new Set(items.value.map((item) => item.id))
      const freshItems = response.items.filter((item) => !existingIds.has(item.id))
      items.value = [...items.value, ...freshItems]
    } else {
      items.value = response.items
    }

    totalFiltered.value = response.total
    hasMore.value = response.hasMore
    countsByStatus.value = response.countsByStatus
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      return
    }
    const message = error instanceof Error ? error.message : 'Ошибка загрузки списка песочниц'
    errorMessage.value = message
    if (mode !== 'reset') {
      push(message, 'error')
    }
  } finally {
    if (activeController === controller) {
      isLoading.value = false
      isLoadingMore.value = false
      isRefreshing.value = false
    }
  }
}

const applySearch = debounce((value: string) => {
  debouncedSearch.value = value
}, 260)

watch(searchQuery, (next) => {
  applySearch(next)
})

watch([debouncedSearch, statusFilter, sortValue], () => {
  loadSandboxes('reset')
})

function handleRefresh() {
  loadHealth()
  loadSandboxes('refresh')
}

function handleResetFilters() {
  searchQuery.value = ''
  debouncedSearch.value = ''
  statusFilter.value = 'all'
}

function handleCreated(created: SandboxCreateResponse) {
  const { token: _token, kubeconfig: _kubeconfig, ...sandboxItem } = created
  countsByStatus.value = {
    ...countsByStatus.value,
    [sandboxItem.status]: (countsByStatus.value[sandboxItem.status] ?? 0) + 1,
  }
  loadSandboxes('refresh')
}

function handleUpdated(updated: SandboxItem) {
  const index = items.value.findIndex((item) => item.id === updated.id)
  if (index !== -1) {
    const previousStatus = items.value[index]!.status
    if (previousStatus !== updated.status) {
      countsByStatus.value = {
        ...countsByStatus.value,
        [previousStatus]: Math.max(0, (countsByStatus.value[previousStatus] ?? 1) - 1),
        [updated.status]: (countsByStatus.value[updated.status] ?? 0) + 1,
      }
    }
    items.value[index] = updated
  }
  if (selectedSandbox.value?.id === updated.id) {
    selectedSandbox.value = updated
  }
}

function handleDeleted(id: string) {
  const target = items.value.find((item) => item.id === id)
  if (target) {
    countsByStatus.value = {
      ...countsByStatus.value,
      [target.status]: Math.max(0, (countsByStatus.value[target.status] ?? 1) - 1),
    }
  }
  items.value = items.value.filter((item) => item.id !== id)
  totalFiltered.value = Math.max(0, totalFiltered.value - 1)
  if (selectedSandbox.value?.id === id) {
    selectedSandbox.value = null
  }
}

onMounted(() => {
  loadHealth()
  loadSandboxes('reset')
})

onBeforeUnmount(() => {
  activeController?.abort()
})
</script>

<template>
  <div class="pb-16">
    <PortalHeader
      :api-healthy="apiHealthy"
      :rancher-healthy="rancherHealthy"
      :is-refreshing="isRefreshing"
      @create="isCreateOpen = true"
      @refresh="handleRefresh"
    />

    <main class="mx-auto mt-7 max-w-5xl space-y-5 px-4 sm:px-6">
      <h1 class="text-2xl font-bold tracking-tight text-[var(--ios-text-primary)]">Песочницы</h1>

      <SandboxToolbar
        v-model:search="searchQuery"
        v-model:status="statusFilter"
        v-model:sort="sortValue"
        :counts="countsByStatus"
        :total-all="totalAll"
        :shown-count="items.length"
        :total-filtered="totalFiltered"
      />

      <SandboxList
        :items="items"
        :is-loading="isLoading"
        :is-loading-more="isLoadingMore"
        :has-more="hasMore"
        :error-message="errorMessage"
        :has-active-filters="hasActiveFilters"
        @select="selectedSandbox = $event"
        @delete="deletingSandbox = $event"
        @load-more="loadSandboxes('append')"
        @retry="loadSandboxes('reset')"
        @reset-filters="handleResetFilters"
        @create="isCreateOpen = true"
      />
    </main>

    <CreateSandboxModal
      :open="isCreateOpen"
      @close="isCreateOpen = false"
      @created="handleCreated"
    />

    <SandboxDetailsDrawer
      :sandbox="selectedSandbox"
      @close="selectedSandbox = null"
      @updated="handleUpdated"
      @delete="deletingSandbox = $event"
    />

    <DeleteSandboxModal
      :sandbox="deletingSandbox"
      @close="deletingSandbox = null"
      @deleted="handleDeleted"
    />
  </div>
</template>
