<script setup lang="ts">
import { ref, watch } from 'vue'
import type { SandboxCreateResponse } from '@entities/sandbox'
import { CreateSandboxForm, SandboxCredentialsResult } from '@features/create-sandbox'
import { GlassModal } from '@shared/ui'

const props = defineProps<{
  open: boolean
}>()

const emit = defineEmits<{
  close: []
  created: [sandbox: SandboxCreateResponse]
}>()

const createdSandbox = ref<SandboxCreateResponse | null>(null)

watch(
  () => props.open,
  (isOpen) => {
    if (!isOpen) {
      createdSandbox.value = null
    }
  },
)

function handleCreated(sandbox: SandboxCreateResponse) {
  createdSandbox.value = sandbox
  emit('created', sandbox)
}

function handleClose() {
  createdSandbox.value = null
  emit('close')
}
</script>

<template>
  <GlassModal
    :open="open"
    :title="createdSandbox ? createdSandbox.name : 'Новая песочница'"
    max-width="max-w-lg"
    @close="handleClose"
  >
    <SandboxCredentialsResult v-if="createdSandbox" :sandbox="createdSandbox" @done="handleClose" />
    <CreateSandboxForm v-else @created="handleCreated" @cancel="handleClose" />
  </GlassModal>
</template>
