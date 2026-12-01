<script setup lang="ts">
import { computed } from 'vue'
import { AlertCircle, CheckCircle2, CircleDashed, RefreshCw, Trash2 } from '@lucide/vue'
import { SANDBOX_STATUS_META } from '../model/status'
import type { SandboxStatus } from '../model/types'

const props = withDefaults(
  defineProps<{
    status: SandboxStatus
    showLabel?: boolean
  }>(),
  {
    showLabel: false,
  },
)

const meta = computed(() => SANDBOX_STATUS_META[props.status])

const colorClasses = computed(() => {
  const map = {
    emerald: 'text-emerald-600 dark:text-emerald-400',
    blue: 'text-sky-600 dark:text-sky-400',
    amber: 'text-amber-600 dark:text-amber-400',
    rose: 'text-rose-600 dark:text-rose-400',
    slate: 'text-[var(--ios-text-secondary)]',
  }
  return map[meta.value.tone]
})

const iconComponent = computed(() => {
  const map = {
    ready: CheckCircle2,
    provisioning: CircleDashed,
    updating: RefreshCw,
    removing: Trash2,
    failed: AlertCircle,
  }
  return map[props.status]
})
</script>

<template>
  <span
    :class="['inline-flex items-center gap-1.5 text-xs font-medium', colorClasses]"
    :title="meta.label"
    :aria-label="meta.label"
  >
    <component :is="iconComponent" class="h-4 w-4 shrink-0" aria-hidden="true" />
    <span v-if="showLabel">{{ meta.label }}</span>
  </span>
</template>
