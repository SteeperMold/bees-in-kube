<script setup lang="ts">
import { ref } from 'vue'
import { Trash2 } from '@lucide/vue'
import { deleteSandboxRequest, type SandboxItem } from '@entities/sandbox'
import { GlassButton, GlassModal, useToast } from '@shared/ui'

const props = defineProps<{
  sandbox: SandboxItem | null
}>()

const emit = defineEmits<{
  close: []
  deleted: [id: string]
}>()

const { push } = useToast()
const isDeleting = ref(false)

async function confirmDelete() {
  if (!props.sandbox || isDeleting.value) {
    return
  }
  const target = props.sandbox
  isDeleting.value = true
  try {
    await deleteSandboxRequest(target.id)
    push(`Песочница ${target.name} удалена`, 'success')
    emit('deleted', target.id)
    emit('close')
  } catch (error) {
    const message = error instanceof Error ? error.message : 'Не удалось удалить песочницу'
    push(message, 'error')
  } finally {
    isDeleting.value = false
  }
}
</script>

<template>
  <GlassModal
    :open="Boolean(sandbox)"
    title="Удалить песочницу?"
    max-width="max-w-sm"
    @close="emit('close')"
  >
    <div v-if="sandbox" class="space-y-4">
      <div class="ios-grouped rounded-2xl px-4 py-3 text-xs">
        <div class="font-medium text-[var(--ios-text-primary)]">{{ sandbox.name }}</div>
        <div class="mt-0.5 font-mono text-[var(--ios-text-secondary)]">
          {{ sandbox.namespace }}
        </div>
      </div>

      <div class="flex items-center justify-end gap-2">
        <GlassButton variant="ghost" @click="emit('close')"> Отмена </GlassButton>
        <GlassButton variant="danger" :loading="isDeleting" @click="confirmDelete">
          <Trash2 class="h-3.5 w-3.5" />
          Удалить
        </GlassButton>
      </div>
    </div>
  </GlassModal>
</template>
