<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    variant?: 'bar' | 'sheet' | 'grouped'
    rounded?: 'xl' | '2xl' | '3xl' | 'full'
  }>(),
  {
    variant: 'bar',
    rounded: '2xl',
  },
)

const surfaceClasses = computed(() => {
  const variantMap = {
    bar: 'ios-glass-bar',
    sheet: 'ios-glass-sheet',
    grouped: 'ios-grouped',
  }
  const radiusMap = {
    xl: 'rounded-xl',
    '2xl': 'rounded-2xl',
    '3xl': 'rounded-3xl',
    full: 'rounded-full',
  }
  return [variantMap[props.variant], radiusMap[props.rounded]]
})
</script>

<template>
  <div :class="surfaceClasses">
    <slot />
  </div>
</template>
