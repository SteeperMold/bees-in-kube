<script setup lang="ts">
import { computed, ref } from 'vue'
import { Check, Copy, Download, Eye, EyeOff, KeyRound, ShieldAlert, Terminal } from '@lucide/vue'
import type { SandboxCreateResponse } from '@entities/sandbox'
import { copyToClipboard, downloadTextFile } from '@shared/lib'
import { GlassButton, useToast } from '@shared/ui'

const props = defineProps<{
  sandbox: SandboxCreateResponse
}>()

const emit = defineEmits<{
  done: []
}>()

const { push } = useToast()
const tokenVisible = ref(false)
const copiedField = ref<string | null>(null)

const kubectlSnippet = computed(() =>
  [
    `export KUBECONFIG=$PWD/${props.sandbox.namespace}.kubeconfig.yaml`,
    `kubectl -n ${props.sandbox.namespace} create deployment web --image=nginx`,
    `kubectl -n ${props.sandbox.namespace} get pods`,
    'kubectl get namespaces',
  ].join('\n'),
)

async function copyValue(key: string, value: string, label: string) {
  const ok = await copyToClipboard(value)
  if (ok) {
    copiedField.value = key
    push(`${label} скопирован`, 'success')
    window.setTimeout(() => {
      if (copiedField.value === key) {
        copiedField.value = null
      }
    }, 1800)
  } else {
    push('Не удалось скопировать в буфер обмена', 'error')
  }
}

function downloadKubeconfig() {
  const filename = `${props.sandbox.namespace}.kubeconfig.yaml`
  downloadTextFile(filename, props.sandbox.kubeconfig)
  push(`Файл ${filename} скачан`, 'success')
}
</script>

<template>
  <div class="space-y-4">
    <div
      class="flex items-start gap-2.5 rounded-2xl bg-amber-500/12 px-3.5 py-3 text-xs text-amber-800 dark:text-amber-200"
    >
      <ShieldAlert class="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
      <p class="leading-relaxed">
        Токен пользователя <span class="font-mono">{{ sandbox.username }}</span> показывается
        <strong>только один раз</strong>. Скачайте kubeconfig до закрытия окна.
      </p>
    </div>

    <dl class="ios-grouped divide-y divide-[var(--ios-hairline)] overflow-hidden rounded-2xl">
      <div class="flex items-center justify-between gap-4 px-4 py-3">
        <dt class="text-xs text-[var(--ios-text-secondary)]">Namespace</dt>
        <dd class="font-mono text-xs text-[var(--ios-text-primary)]">{{ sandbox.namespace }}</dd>
      </div>
      <div class="flex items-center justify-between gap-3 px-4 py-3">
        <dt class="text-xs text-[var(--ios-text-secondary)]">Endpoint</dt>
        <dd class="flex min-w-0 items-center gap-2">
          <span class="truncate font-mono text-xs text-[var(--ios-text-primary)]">
            {{ sandbox.endpoint }}
          </span>
          <button
            type="button"
            class="ios-fill flex h-6 w-6 shrink-0 cursor-pointer items-center justify-center rounded-md text-[var(--ios-text-secondary)] hover:text-[var(--ios-text-primary)]"
            aria-label="Скопировать endpoint"
            @click="copyValue('endpoint', sandbox.endpoint, 'Endpoint')"
          >
            <Check v-if="copiedField === 'endpoint'" class="h-3 w-3 text-emerald-500" />
            <Copy v-else class="h-3 w-3" />
          </button>
        </dd>
      </div>
    </dl>

    <div class="ios-grouped space-y-2 rounded-2xl p-4">
      <div class="flex items-center justify-between gap-2">
        <span
          class="inline-flex items-center gap-1.5 text-xs font-medium text-[var(--ios-text-secondary)]"
        >
          <KeyRound class="h-3.5 w-3.5 text-[var(--ios-tint)]" />
          Одноразовый токен
        </span>
        <div class="flex items-center gap-1.5">
          <button
            type="button"
            class="ios-fill flex h-6.5 cursor-pointer items-center gap-1 rounded-full px-2.5 text-xs text-[var(--ios-text-primary)]"
            @click="tokenVisible = !tokenVisible"
          >
            <EyeOff v-if="tokenVisible" class="h-3 w-3" />
            <Eye v-else class="h-3 w-3" />
            {{ tokenVisible ? 'Скрыть' : 'Показать' }}
          </button>
          <button
            type="button"
            class="ios-fill flex h-6.5 cursor-pointer items-center gap-1 rounded-full px-2.5 text-xs text-[var(--ios-text-primary)]"
            @click="copyValue('token', sandbox.token, 'Токен')"
          >
            <Check v-if="copiedField === 'token'" class="h-3 w-3 text-emerald-500" />
            <Copy v-else class="h-3 w-3" />
            Копировать
          </button>
        </div>
      </div>
      <div
        class="ios-code overflow-x-auto rounded-xl px-3 py-2 font-mono text-xs text-[var(--ios-text-primary)]"
      >
        {{ tokenVisible ? sandbox.token : '••••••••••••••••••••••••••••••••••••••••' }}
      </div>
    </div>

    <div class="ios-grouped space-y-2 rounded-2xl p-4">
      <div class="flex items-center justify-between gap-2">
        <span
          class="inline-flex items-center gap-1.5 text-xs font-medium text-[var(--ios-text-secondary)]"
        >
          <Terminal class="h-3.5 w-3.5 text-[var(--ios-tint)]" />
          Проверка в kubectl
        </span>
        <button
          type="button"
          class="ios-fill flex h-6.5 cursor-pointer items-center gap-1 rounded-full px-2.5 text-xs text-[var(--ios-text-primary)]"
          @click="copyValue('kubectl', kubectlSnippet, 'Команды kubectl')"
        >
          <Check v-if="copiedField === 'kubectl'" class="h-3 w-3 text-emerald-500" />
          <Copy v-else class="h-3 w-3" />
          Копировать
        </button>
      </div>
      <pre
        class="ios-code overflow-x-auto rounded-xl p-3 font-mono text-xs leading-relaxed text-[var(--ios-text-primary)]"
      ><code>{{ kubectlSnippet }}</code></pre>
    </div>

    <div class="flex flex-wrap items-center justify-between gap-2 pt-2">
      <GlassButton
        variant="secondary"
        @click="copyValue('kubeconfig', sandbox.kubeconfig, 'Kubeconfig')"
      >
        <Copy class="h-4 w-4" />
        Копировать YAML
      </GlassButton>
      <div class="flex items-center gap-2">
        <GlassButton variant="primary" @click="downloadKubeconfig">
          <Download class="h-4 w-4" />
          Скачать kubeconfig
        </GlassButton>
        <GlassButton variant="ghost" @click="emit('done')"> Готово </GlassButton>
      </div>
    </div>
  </div>
</template>
