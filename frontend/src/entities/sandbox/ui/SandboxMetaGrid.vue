<script setup lang="ts">
import { Calendar, CalendarClock, Hash, User } from '@lucide/vue'
import { formatDateTime } from '@shared/lib'
import type { SandboxItem } from '../model/types'

defineProps<{
  sandbox: SandboxItem
}>()
</script>

<template>
  <dl class="ios-grouped divide-y divide-[var(--ios-hairline)] overflow-hidden rounded-2xl">
    <div class="flex items-center justify-between gap-4 px-4 py-2.5">
      <dt class="inline-flex items-center gap-2 text-xs text-[var(--ios-text-secondary)]">
        <Hash class="h-3.5 w-3.5 text-[var(--ios-text-tertiary)]" />
        ID
      </dt>
      <dd class="font-mono text-xs text-[var(--ios-text-primary)] tabular-nums">
        {{ sandbox.id }}
      </dd>
    </div>

    <div class="flex items-center justify-between gap-4 px-4 py-2.5">
      <dt class="inline-flex items-center gap-2 text-xs text-[var(--ios-text-secondary)]">
        <User class="h-3.5 w-3.5 text-[var(--ios-text-tertiary)]" />
        Владелец
      </dt>
      <dd class="text-xs font-medium text-[var(--ios-text-primary)]">{{ sandbox.owner }}</dd>
    </div>

    <div class="flex items-center justify-between gap-4 px-4 py-2.5">
      <dt class="inline-flex items-center gap-2 text-xs text-[var(--ios-text-secondary)]">
        <CalendarClock class="h-3.5 w-3.5 text-[var(--ios-text-tertiary)]" />
        Namespace
      </dt>
      <dd class="font-mono text-xs text-[var(--ios-text-primary)]">{{ sandbox.namespace }}</dd>
    </div>

    <div class="flex items-center justify-between gap-4 px-4 py-2.5">
      <dt class="inline-flex items-center gap-2 text-xs text-[var(--ios-text-secondary)]">
        <Calendar class="h-3.5 w-3.5 text-[var(--ios-text-tertiary)]" />
        Создана
      </dt>
      <dd class="text-xs text-[var(--ios-text-secondary)] tabular-nums">
        {{ formatDateTime(sandbox.created_at) }}
      </dd>
    </div>
  </dl>
</template>
