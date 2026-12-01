<script setup lang="ts">
import type { SandboxStatus } from '@entities/sandbox'
import { SandboxSortSelect, SandboxStatusFilter } from '@features/filter-sandboxes'
import { SandboxSearchInput } from '@features/search-sandboxes'

defineProps<{
  search: string
  status: SandboxStatus | 'all'
  sort: string
  counts: Record<SandboxStatus, number>
  totalAll: number
  shownCount: number
  totalFiltered: number
}>()

const emit = defineEmits<{
  'update:search': [value: string]
  'update:status': [value: SandboxStatus | 'all']
  'update:sort': [value: string]
}>()
</script>

<template>
  <div class="space-y-3">
    <div class="flex flex-col gap-2.5 sm:flex-row sm:items-center">
      <div class="flex-1">
        <SandboxSearchInput
          :model-value="search"
          @update:model-value="emit('update:search', $event)"
        />
      </div>
      <div class="w-full sm:w-44">
        <SandboxSortSelect
          :model-value="sort"
          aria-label="Сортировка"
          @update:model-value="emit('update:sort', $event)"
        />
      </div>
    </div>

    <div class="flex flex-wrap items-center justify-between gap-3">
      <SandboxStatusFilter
        :model-value="status"
        :counts="counts"
        :total-all="totalAll"
        @update:model-value="emit('update:status', $event)"
      />
      <span class="font-mono text-xs text-[var(--ios-text-tertiary)] tabular-nums">
        {{ shownCount }} / {{ totalFiltered }}
      </span>
    </div>
  </div>
</template>
