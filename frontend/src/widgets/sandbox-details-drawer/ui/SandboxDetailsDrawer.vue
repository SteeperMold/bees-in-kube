<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Check, Copy, ExternalLink, Terminal, Trash2 } from '@lucide/vue'
import { SandboxMetaGrid, SandboxStatusPill, type SandboxItem } from '@entities/sandbox'
import { KubeconfigDownloadButton } from '@features/download-kubeconfig'
import { copyToClipboard } from '@shared/lib'
import { GlassDrawer, useToast } from '@shared/ui'

const props = defineProps<{
  sandbox: SandboxItem | null
  canDelete: boolean
  canDownloadKubeconfig: boolean
}>()

const emit = defineEmits<{
  close: []
  delete: [sandbox: SandboxItem]
}>()

const { push } = useToast()
const copiedEndpoint = ref(false)

watch(
  () => props.sandbox?.id,
  () => {
    copiedEndpoint.value = false
  },
)

const kubectlExample = computed(() => {
  if (!props.sandbox) {
    return ''
  }
  return [
    `export KUBECONFIG=$PWD/${props.sandbox.namespace}.kubeconfig.yaml`,
    `kubectl -n ${props.sandbox.namespace} get pods`,
    `kubectl -n ${props.sandbox.namespace} create deployment web --image=nginx`,
  ].join('\n')
})

async function copyEndpoint() {
  if (!props.sandbox) {
    return
  }
  const ok = await copyToClipboard(props.sandbox.endpoint)
  if (ok) {
    copiedEndpoint.value = true
    push('Endpoint скопирован', 'success')
    window.setTimeout(() => {
      copiedEndpoint.value = false
    }, 1800)
  }
}
</script>

<template>
  <GlassDrawer
    :open="Boolean(sandbox)"
    :title="sandbox ? sandbox.name : ''"
    :subtitle="sandbox ? sandbox.namespace : ''"
    @close="emit('close')"
  >
    <div v-if="sandbox" class="space-y-4 pb-4">
      <div class="flex items-center justify-between gap-3">
        <SandboxStatusPill :status="sandbox.status" show-label />

        <div class="flex flex-wrap items-center justify-end gap-1.5">
          <KubeconfigDownloadButton
            :sandbox-id="sandbox.id"
            :namespace="sandbox.namespace"
            :can-download="canDownloadKubeconfig"
          />
          <NuxtLink
            :to="`/sandboxes/${sandbox.id}`"
            class="ios-fill inline-flex h-8 w-8 items-center justify-center rounded-full text-[var(--ios-text-secondary)] transition-colors hover:bg-[var(--ios-bg-fill-hover)] hover:text-[var(--ios-text-primary)]"
            title="Открыть страницу"
            aria-label="Открыть страницу"
            @click="emit('close')"
          >
            <ExternalLink class="h-3.5 w-3.5" />
          </NuxtLink>
          <button
            v-if="canDelete"
            type="button"
            class="ios-fill inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-rose-500 transition-colors hover:bg-rose-500/15"
            title="Удалить"
            aria-label="Удалить"
            @click="emit('delete', sandbox)"
          >
            <Trash2 class="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      <p
        v-if="sandbox.description"
        class="text-sm leading-relaxed text-[var(--ios-text-secondary)]"
      >
        {{ sandbox.description }}
      </p>

      <SandboxMetaGrid :sandbox="sandbox" />

      <div class="ios-grouped space-y-2.5 rounded-2xl p-4">
        <div class="flex items-center justify-between gap-2">
          <span class="text-xs font-medium text-[var(--ios-text-secondary)]">Endpoint</span>
          <button
            type="button"
            class="ios-fill inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded-full text-[var(--ios-text-secondary)] hover:text-[var(--ios-text-primary)]"
            title="Копировать endpoint"
            aria-label="Копировать endpoint"
            @click="copyEndpoint"
          >
            <Check v-if="copiedEndpoint" class="h-3.5 w-3.5 text-emerald-500" />
            <Copy v-else class="h-3.5 w-3.5" />
          </button>
        </div>
        <div
          class="ios-code overflow-x-auto rounded-xl px-3 py-2 font-mono text-xs text-[var(--ios-text-primary)]"
        >
          {{ sandbox.endpoint }}
        </div>
      </div>

      <div class="ios-grouped space-y-2 rounded-2xl p-4">
        <div class="flex items-center gap-1.5 text-xs font-medium text-[var(--ios-text-secondary)]">
          <Terminal class="h-3.5 w-3.5 text-[var(--ios-tint)]" />
          kubectl
        </div>
        <pre
          class="ios-code overflow-x-auto rounded-xl p-3 font-mono text-xs leading-relaxed text-[var(--ios-text-primary)]"
        ><code>{{ kubectlExample }}</code></pre>
      </div>
    </div>
  </GlassDrawer>
</template>
