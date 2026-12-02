<script setup lang="ts">
import { computed } from 'vue'
import { Loader2 } from '@lucide/vue'

const props = withDefaults(
  defineProps<{
    variant?: 'primary' | 'secondary' | 'danger' | 'ghost'
    size?: 'sm' | 'md' | 'lg'
    type?: 'button' | 'submit' | 'reset'
    disabled?: boolean
    loading?: boolean
    pill?: boolean
  }>(),
  {
    variant: 'primary',
    size: 'md',
    type: 'button',
    disabled: false,
    loading: false,
    pill: true,
  },
)

const isInactive = computed(() => props.disabled || props.loading)

const buttonClasses = computed(() => {
  const variantClasses = {
    primary: 'bg-[var(--ios-tint)] text-white hover:bg-[var(--ios-tint-hover)] active:opacity-85',
    secondary:
      'ios-fill text-[var(--ios-text-primary)] hover:bg-[var(--ios-bg-fill-hover)] active:opacity-80',
    danger:
      'bg-rose-600/12 text-rose-600 dark:bg-rose-500/18 dark:text-rose-300 hover:bg-rose-600/20 dark:hover:bg-rose-500/28 active:opacity-80',
    ghost:
      'text-[var(--ios-text-secondary)] hover:bg-[var(--ios-bg-fill)] hover:text-[var(--ios-text-primary)] active:opacity-75',
  }
  const sizeClasses = {
    sm: 'h-8 px-3 text-xs gap-1.5',
    md: 'h-9 px-4 text-sm gap-1.5',
    lg: 'h-10.5 px-5 text-sm gap-2',
  }
  return [
    'inline-flex items-center justify-center font-medium tracking-[-0.01em] select-none transition-[background-color,opacity] duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ios-tint)]',
    props.pill ? 'rounded-full' : 'rounded-xl',
    variantClasses[props.variant],
    sizeClasses[props.size],
    isInactive.value ? 'opacity-45 cursor-not-allowed pointer-events-none' : 'cursor-pointer',
  ]
})
</script>

<template>
  <button :type="type" :disabled="isInactive" :class="buttonClasses">
    <Loader2 v-if="loading" class="h-3.5 w-3.5 animate-spin" />
    <slot />
  </button>
</template>
