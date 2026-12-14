<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, Check, Copy, RotateCcw, Terminal, Trash2 } from '@lucide/vue'
import {
  fetchRancherHealth,
  fetchSandboxById,
  fetchSystemHealth,
  SandboxMetaGrid,
  SandboxStatusPill,
  type SandboxItem,
} from '@entities/sandbox'
import { DeleteSandboxModal } from '@features/delete-sandbox'
import { KubeconfigDownloadButton } from '@features/download-kubeconfig'
import { copyToClipboard } from '@shared/lib'
import { useSession } from '@shared/session'
import { GlassButton, GlassSkeleton, LiquidGlassSurface, useToast } from '@shared/ui'
import { PortalHeader } from '@widgets/portal-header'

const props = defineProps<{
  sandboxId: string
}>()

const router = useRouter()
const { push } = useToast()
const { isAuthenticated } = useSession()

const sandbox = ref<SandboxItem | null>(null)
const isLoading = ref(true)
const errorMessage = ref('')
const isDeleteOpen = ref(false)
const copiedEndpoint = ref(false)
const apiHealthy = ref<boolean | null>(null)
const rancherHealthy = ref<boolean | null>(null)

const canDelete = computed(() => isAuthenticated.value)
const canDownloadKubeconfig = computed(() => isAuthenticated.value)

const kubectlCommands = computed(() => {
  if (!sandbox.value) {
    return ''
  }
  return [
    `export KUBECONFIG=$PWD/${sandbox.value.namespace}.kubeconfig.yaml`,
    `kubectl -n ${sandbox.value.namespace} create deployment web --image=nginx`,
    `kubectl -n ${sandbox.value.namespace} get pods`,
    'kubectl get namespaces',
  ].join('\n')
})

async function loadPage() {
  isLoading.value = true
  errorMessage.value = ''
  try {
    const [details, system, rancher] = await Promise.all([
      fetchSandboxById(props.sandboxId),
      fetchSystemHealth().catch(() => ({ status: 'error' })),
      fetchRancherHealth().catch(() => ({ status: 'error', rancher: 'unavailable' })),
    ])
    sandbox.value = details
    apiHealthy.value = system.status === 'ok'
    rancherHealthy.value = rancher.status === 'connected'
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'Песочница не найдена'
  } finally {
    isLoading.value = false
  }
}

async function copyEndpoint() {
  if (!sandbox.value) {
    return
  }
  const ok = await copyToClipboard(sandbox.value.endpoint)
  if (ok) {
    copiedEndpoint.value = true
    push('Endpoint скопирован', 'success')
    window.setTimeout(() => {
      copiedEndpoint.value = false
    }, 1800)
  }
}

function handleDeleted() {
  router.push('/')
}

onMounted(() => {
  loadPage()
})
</script>

<template>
  <div class="pb-16">
    <PortalHeader
      :api-healthy="apiHealthy"
      :rancher-healthy="rancherHealthy"
      :is-refreshing="isLoading"
      @create="router.push('/')"
      @refresh="loadPage"
    />

    <main class="mx-auto mt-7 max-w-3xl space-y-5 px-4 sm:px-6">
      <div>
        <NuxtLink
          to="/"
          class="inline-flex items-center gap-1.5 text-sm font-medium text-[var(--ios-tint)] transition-opacity hover:opacity-80"
        >
          <ArrowLeft class="h-4 w-4" />
          Песочницы
        </NuxtLink>
      </div>

      <GlassSkeleton v-if="isLoading" height-class="h-64" />

      <LiquidGlassSurface v-else-if="errorMessage || !sandbox" variant="grouped" rounded="2xl">
        <div class="flex flex-col items-center justify-center gap-3 p-12 text-center">
          <h1 class="text-base font-semibold text-[var(--ios-text-primary)]">
            Песочница недоступна
          </h1>
          <p class="text-xs text-[var(--ios-text-secondary)]">{{ errorMessage }}</p>
          <GlassButton variant="secondary" size="sm" @click="loadPage">
            <RotateCcw class="h-3.5 w-3.5" />
            Повторить
          </GlassButton>
        </div>
      </LiquidGlassSurface>

      <div v-else class="space-y-5">
        <div class="flex flex-wrap items-start justify-between gap-4">
          <div class="space-y-1">
            <div class="flex flex-wrap items-center gap-2.5">
              <h1 class="text-2xl font-bold tracking-tight text-[var(--ios-text-primary)]">
                {{ sandbox.name }}
              </h1>
              <SandboxStatusPill :status="sandbox.status" show-label />
            </div>
            <p class="font-mono text-xs text-[var(--ios-tint)]">{{ sandbox.namespace }}</p>
          </div>

          <div class="flex flex-wrap items-center justify-end gap-1.5">
            <KubeconfigDownloadButton
              :sandbox-id="sandbox.id"
              :namespace="sandbox.namespace"
              :can-download="canDownloadKubeconfig"
            />
            <GlassButton
              v-if="canDelete"
              variant="danger"
              size="sm"
              title="Удалить"
              aria-label="Удалить"
              @click="isDeleteOpen = true"
            >
              <Trash2 class="h-3.5 w-3.5" />
            </GlassButton>
          </div>
        </div>

        <p
          v-if="sandbox.description"
          class="text-sm leading-relaxed text-[var(--ios-text-secondary)]"
        >
          {{ sandbox.description }}
        </p>

        <SandboxMetaGrid :sandbox="sandbox" />

        <LiquidGlassSurface variant="grouped" rounded="2xl" class="space-y-3 p-4">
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
        </LiquidGlassSurface>

        <LiquidGlassSurface variant="grouped" rounded="2xl" class="space-y-2 p-4">
          <div
            class="flex items-center gap-1.5 text-xs font-medium text-[var(--ios-text-secondary)]"
          >
            <Terminal class="h-3.5 w-3.5 text-[var(--ios-tint)]" />
            kubectl
          </div>
          <pre
            class="ios-code overflow-x-auto rounded-xl p-3 font-mono text-xs leading-relaxed text-[var(--ios-text-primary)]"
          ><code>{{ kubectlCommands }}</code></pre>
        </LiquidGlassSurface>
      </div>
    </main>

    <DeleteSandboxModal
      :sandbox="isDeleteOpen ? sandbox : null"
      @close="isDeleteOpen = false"
      @deleted="handleDeleted"
    />
  </div>
</template>
