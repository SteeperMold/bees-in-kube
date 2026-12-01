<script setup lang="ts">
import { Download } from '@lucide/vue'
import { GlassButton } from '@shared/ui'
import { useDownloadKubeconfig } from '../model/useDownloadKubeconfig'

const props = withDefaults(
  defineProps<{
    sandboxId: string
    compact?: boolean
    variant?: 'primary' | 'secondary' | 'ghost'
  }>(),
  {
    compact: false,
    variant: 'secondary',
  },
)

const { isDownloading, downloadById } = useDownloadKubeconfig()
</script>

<template>
  <GlassButton
    :variant="variant"
    :size="compact ? 'sm' : 'md'"
    :loading="isDownloading"
    :title="'Скачать kubeconfig'"
    @click="downloadById(props.sandboxId)"
  >
    <Download class="h-3.5 w-3.5" />
    <span v-if="!compact">Скачать kubeconfig</span>
  </GlassButton>
</template>
