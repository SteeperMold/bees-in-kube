<script setup lang="ts">
import { GlassToastHost, LiquidGlassCanvas } from '@shared/ui'
</script>

<template>
  <LiquidGlassCanvas>
    <slot />
    <GlassToastHost />
  </LiquidGlassCanvas>
</template>
