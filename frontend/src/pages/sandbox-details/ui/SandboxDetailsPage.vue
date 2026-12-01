<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, Check, Copy, Pencil, RotateCcw, Terminal, Trash2 } from '@lucide/vue'
import {
  fetchRancherHealth,
  fetchSandboxById,
  fetchSystemHealth,
  SandboxMetaGrid,
  SandboxStatusPill,
  type SandboxItem,
} from '@entities/sandbox'
import { DeleteSandboxModal } from '@features/delete-sandbox'
import { DownloadKubeconfigButton, useDownloadKubeconfig } from '@features/download-kubeconfig'
import { EditSandboxForm } from '@features/edit-sandbox'
import { copyToClipboard } from '@shared/lib'
import { GlassButton, GlassSkeleton, LiquidGlassSurface, useToast } from '@shared/ui'
import { PortalHeader } from '@widgets/portal-header'

const props = defineProps<{
  sandboxId: string
}>()

const router = useRouter()
const { push } = useToast()
const { copyKubeconfigById, isDownloading } = useDownloadKubeconfig()

const sandbox = ref<SandboxItem | null>(null)
const isLoading = ref(true)
const errorMessage = ref('')
const isEditing = ref(false)
const isDeleteOpen = ref(false)
const copiedEndpoint = ref(false)
const apiHealthy = ref<boolean | null>(null)
const rancherHealthy = ref<boolean | null>(null)

const labelEntries = computed(() => (sandbox.value ? Object.entries(sandbox.value.labels) : []))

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

function handleUpdated(updated: SandboxItem) {
  sandbox.value = updated
  isEditing.value = false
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

          <div class="flex items-center gap-1.5">
            <GlassButton variant="secondary" size="sm" @click="isEditing = !isEditing">
              <Pencil class="h-3.5 w-3.5" />
              {{ isEditing ? 'Отмена' : 'Изменить' }}
            </GlassButton>
            <GlassButton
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

        <LiquidGlassSurface v-if="isEditing" variant="grouped" rounded="2xl" class="p-5">
          <EditSandboxForm
            :sandbox="sandbox"
            @updated="handleUpdated"
            @cancel="isEditing = false"
          />
        </LiquidGlassSurface>

        <template v-else>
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
            <div class="flex flex-wrap items-center gap-2 pt-1">
              <DownloadKubeconfigButton :sandbox-id="sandbox.id" variant="primary" />
              <GlassButton
                variant="secondary"
                :loading="isDownloading"
                @click="copyKubeconfigById(sandbox.id)"
              >
                <Copy class="h-3.5 w-3.5" />
                YAML
              </GlassButton>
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

          <LiquidGlassSurface variant="grouped" rounded="2xl" class="space-y-2 p-4">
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
          </LiquidGlassSurface>
        </template>
      </div>
    </main>

    <DeleteSandboxModal
      :sandbox="isDeleteOpen ? sandbox : null"
      @close="isDeleteOpen = false"
      @deleted="handleDeleted"
    />
  </div>
</template>
