<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    tone?: 'blue' | 'emerald' | 'amber' | 'rose' | 'slate'
  }>(),
  {
    tone: 'blue',
  },
)

const textClasses = computed(() => {
  const map = {
    blue: 'text-sky-600 dark:text-sky-400',
    emerald: 'text-emerald-600 dark:text-emerald-400',
    amber: 'text-amber-600 dark:text-amber-400',
    rose: 'text-rose-600 dark:text-rose-400',
    slate: 'text-[var(--ios-text-secondary)]',
  }
  return map[props.tone]
})

const dotClasses = computed(() => {
  const map = {
    blue: 'bg-sky-500',
    emerald: 'bg-emerald-500',
    amber: 'bg-amber-500',
    rose: 'bg-rose-500',
    slate: 'bg-slate-400',
  }
  return map[props.tone]
})
</script>

<template>
  <span :class="['inline-flex items-center gap-1.5 text-xs font-medium', textClasses]">
    <span :class="['inline-flex h-2 w-2 rounded-full', dotClasses]" />
    <slot />
  </span>
</template>
