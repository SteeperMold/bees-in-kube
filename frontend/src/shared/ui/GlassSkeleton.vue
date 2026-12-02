<script setup lang="ts">
withDefaults(
  defineProps<{
    heightClass?: string
    roundedClass?: string
  }>(),
  {
    heightClass: 'h-14',
    roundedClass: 'rounded-2xl',
  },
)
</script>

<template>
  <div :class="['ios-grouped overflow-hidden opacity-60', heightClass, roundedClass]">
    <div class="flex h-full items-center justify-between px-5 py-3">
      <div class="space-y-1.5">
        <div class="h-3.5 w-36 rounded bg-black/8 dark:bg-white/10" />
        <div class="h-2.5 w-24 rounded bg-black/5 dark:bg-white/6" />
      </div>
      <div class="h-3.5 w-20 rounded bg-black/6 dark:bg-white/8" />
    </div>
  </div>
</template>
