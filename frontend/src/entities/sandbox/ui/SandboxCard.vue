<script setup lang="ts">
import { Box, ChevronRight, Clock, Cpu, HardDrive, User } from '@lucide/vue'
import { formatRelativeTime } from '@shared/lib'
import type { SandboxItem } from '../model/types'
import SandboxStatusPill from './SandboxStatusPill.vue'

defineProps<{
  sandbox: SandboxItem
}>()

const emit = defineEmits<{
  select: [sandbox: SandboxItem]
}>()
</script>

<template>
  <div
    class="flex cursor-pointer items-center justify-between gap-3 px-4 py-3 transition-colors duration-150 hover:bg-[var(--ios-bg-fill)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[var(--ios-tint)] sm:px-5"
    role="button"
    tabindex="0"
    @click="emit('select', sandbox)"
    @keydown.enter.prevent="emit('select', sandbox)"
    @keydown.space.prevent="emit('select', sandbox)"
  >
    <div class="flex min-w-0 flex-1 items-center gap-3">
      <SandboxStatusPill :status="sandbox.status" />

      <div class="min-w-0 flex-1">
        <div class="truncate text-sm font-medium text-[var(--ios-text-primary)]">
          {{ sandbox.name }}
        </div>
        <div class="mt-0.5 flex items-center gap-2.5 text-xs text-[var(--ios-text-secondary)]">
          <span class="truncate font-mono text-[var(--ios-tint)]">{{ sandbox.namespace }}</span>
          <span class="inline-flex items-center gap-1 truncate text-[var(--ios-text-tertiary)]">
            <User class="h-3 w-3 shrink-0" aria-hidden="true" />
            <span class="truncate">{{ sandbox.owner }}</span>
          </span>
        </div>
      </div>
    </div>

    <div class="flex shrink-0 items-center gap-3">
      <div
        class="hidden items-center gap-3 font-mono text-xs text-[var(--ios-text-tertiary)] tabular-nums md:flex"
      >
        <span class="inline-flex items-center gap-1" title="CPU">
          <Cpu class="h-3.5 w-3.5" aria-hidden="true" />
          {{ sandbox.resources.cpuLimit }}
        </span>
        <span class="inline-flex items-center gap-1" title="RAM">
          <HardDrive class="h-3.5 w-3.5" aria-hidden="true" />
          {{ sandbox.resources.memoryLimit }}
        </span>
        <span class="inline-flex items-center gap-1" title="Pods">
          <Box class="h-3.5 w-3.5" aria-hidden="true" />
          {{ sandbox.resources.podsCount }}
        </span>
        <span class="inline-flex items-center gap-1 font-sans" title="Обновлена">
          <Clock class="h-3.5 w-3.5" aria-hidden="true" />
          {{ formatRelativeTime(sandbox.updatedAt) }}
        </span>
      </div>

      <div class="flex items-center gap-0.5" @click.stop>
        <slot name="actions" />
      </div>

      <ChevronRight class="h-4 w-4 text-[var(--ios-text-tertiary)]" aria-hidden="true" />
    </div>
  </div>
</template>
