<script setup lang="ts">
import { AlertCircle, CheckCircle2, CircleDashed, Layers, RefreshCw, Trash2 } from '@lucide/vue'
import { Motion } from 'motion-v'
import type { SandboxStatus } from '@entities/sandbox'
import { SANDBOX_STATUS_OPTIONS } from '@shared/config'

const props = defineProps<{
  modelValue: SandboxStatus | 'all'
  counts: Record<SandboxStatus, number>
  totalAll: number
}>()

const emit = defineEmits<{
  'update:modelValue': [value: SandboxStatus | 'all']
}>()

const iconMap = {
  all: Layers,
  ready: CheckCircle2,
  provisioning: CircleDashed,
  updating: RefreshCw,
  removing: Trash2,
  failed: AlertCircle,
} as const

const iconToneMap = {
  all: 'text-[var(--ios-text-secondary)]',
  ready: 'text-emerald-500',
  provisioning: 'text-sky-500',
  updating: 'text-amber-500',
  removing: 'text-slate-400',
  failed: 'text-rose-500',
} as const

function getCount(value: SandboxStatus | 'all'): number {
  if (value === 'all') {
    return props.totalAll
  }
  return props.counts[value] ?? 0
}
</script>

<template>
  <div
    class="ios-fill inline-flex max-w-full flex-wrap items-center gap-0.5 rounded-xl p-1"
    role="group"
    aria-label="Фильтр по статусу"
  >
    <button
      v-for="option in SANDBOX_STATUS_OPTIONS"
      :key="option.value"
      type="button"
      :title="option.label"
      :aria-label="`${option.label}: ${getCount(option.value)}`"
      :aria-pressed="modelValue === option.value"
      :class="[
        'relative inline-flex cursor-pointer items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-medium transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ios-tint)]',
        modelValue === option.value
          ? 'text-[var(--ios-text-primary)]'
          : 'text-[var(--ios-text-secondary)] hover:text-[var(--ios-text-primary)]',
      ]"
      @click="emit('update:modelValue', option.value)"
    >
      <Motion
        v-if="modelValue === option.value"
        as="span"
        layout-id="sandbox-status-segment"
        :transition="{ duration: 0.22, ease: [0.32, 0.72, 0, 1] }"
        class="absolute inset-0 rounded-lg bg-[var(--ios-bg-grouped)] shadow-xs"
      />
      <component
        :is="iconMap[option.value]"
        :class="['relative z-10 h-3.5 w-3.5', iconToneMap[option.value]]"
      />
      <span class="relative z-10 font-mono text-[11px] tabular-nums">
        {{ getCount(option.value) }}
      </span>
    </button>
  </div>
</template>
