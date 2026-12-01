<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Check, Copy, ExternalLink, Pencil, Terminal, Trash2 } from '@lucide/vue'
import { SandboxMetaGrid, SandboxStatusPill, type SandboxItem } from '@entities/sandbox'
import { DownloadKubeconfigButton, useDownloadKubeconfig } from '@features/download-kubeconfig'
import { EditSandboxForm } from '@features/edit-sandbox'
import { copyToClipboard } from '@shared/lib'
import { GlassButton, GlassDrawer, useToast } from '@shared/ui'

const props = defineProps<{
  sandbox: SandboxItem | null
}>()

const emit = defineEmits<{
  close: []
  updated: [sandbox: SandboxItem]
  delete: [sandbox: SandboxItem]
}>()

const { push } = useToast()
const { copyKubeconfigById, isDownloading } = useDownloadKubeconfig()
const isEditing = ref(false)
const copiedEndpoint = ref(false)

watch(
  () => props.sandbox?.id,
  () => {
    isEditing.value = false
  },
)

const labelEntries = computed(() => (props.sandbox ? Object.entries(props.sandbox.labels) : []))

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

function handleUpdated(updated: SandboxItem) {
  isEditing.value = false
  emit('updated', updated)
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

        <div class="flex items-center gap-1.5">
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
            type="button"
            class="ios-fill inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-[var(--ios-text-secondary)] transition-colors hover:bg-[var(--ios-bg-fill-hover)] hover:text-[var(--ios-text-primary)]"
            :title="isEditing ? 'Просмотр' : 'Изменить'"
            :aria-label="isEditing ? 'Просмотр' : 'Изменить'"
            @click="isEditing = !isEditing"
          >
            <Pencil class="h-3.5 w-3.5" />
          </button>
          <button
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

      <EditSandboxForm
        v-if="isEditing"
        :sandbox="sandbox"
        @updated="handleUpdated"
        @cancel="isEditing = false"
      />

      <template v-else>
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
          <div class="flex flex-wrap items-center gap-2 pt-1">
            <DownloadKubeconfigButton :sandbox-id="sandbox.id" variant="primary" />
            <GlassButton
              variant="secondary"
              size="md"
              :loading="isDownloading"
              title="Копировать kubeconfig"
              aria-label="Копировать kubeconfig"
              @click="copyKubeconfigById(sandbox.id)"
            >
              <Copy class="h-3.5 w-3.5" />
              YAML
            </GlassButton>
          </div>
        </div>

        <div class="ios-grouped space-y-2 rounded-2xl p-4">
          <div
            class="flex items-center gap-1.5 text-xs font-medium text-[var(--ios-text-secondary)]"
          >
            <Terminal class="h-3.5 w-3.5 text-[var(--ios-tint)]" />
            kubectl
          </div>
          <pre
            class="ios-code overflow-x-auto rounded-xl p-3 font-mono text-xs leading-relaxed text-[var(--ios-text-primary)]"
          ><code>{{ kubectlExample }}</code></pre>
        </div>

        <div class="ios-grouped space-y-2 rounded-2xl p-4">
          <div class="text-xs font-medium text-[var(--ios-text-secondary)]">
            Labels ({{ labelEntries.length }})
          </div>
          <div class="flex flex-wrap gap-1.5">
            <span
              v-for="[key, value] in labelEntries"
              :key="key"
              class="ios-fill rounded-lg px-2 py-1 font-mono text-xs text-[var(--ios-text-primary)]"
            >
              {{ key }}={{ value }}
            </span>
          </div>
        </div>
      </template>
    </div>
  </GlassDrawer>
</template>
