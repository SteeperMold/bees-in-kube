<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { SandboxDetailsPage } from '@pages/sandbox-details'

const route = useRoute()
const sandboxId = computed(() => String(route.params.id ?? ''))
</script>

<template>
  <SandboxDetailsPage :sandbox-id="sandboxId" />
</template>
