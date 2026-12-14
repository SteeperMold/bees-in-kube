<script setup lang="ts">
import { ref } from 'vue'
import { Download } from '@lucide/vue'
import { fetchSandboxKubeconfig } from '@entities/sandbox'
import { downloadTextFile } from '@shared/lib'
import { GlassButton, useToast } from '@shared/ui'

const props = defineProps<{
  sandboxId: string
  namespace: string
  canDownload: boolean
}>()

const { push } = useToast()
const isDownloading = ref(false)

async function downloadKubeconfig() {
  if (!props.canDownload || isDownloading.value) {
    return
  }

  isDownloading.value = true
  try {
    const { kubeconfig } = await fetchSandboxKubeconfig(props.sandboxId)
    const filename = `${props.namespace}.kubeconfig.yaml`
    downloadTextFile(filename, kubeconfig)
    push(`Файл ${filename} скачан`, 'success')
  } catch (error) {
    const message = error instanceof Error ? error.message : 'Не удалось получить kubeconfig'
    push(message, 'error')
  } finally {
    isDownloading.value = false
  }
}
</script>

<template>
  <GlassButton
    v-if="canDownload"
    variant="secondary"
    size="sm"
    :loading="isDownloading"
    @click="downloadKubeconfig"
  >
    <Download class="h-3.5 w-3.5" />
    Скачать kubeconfig
  </GlassButton>
</template>
